"""Limpieza conservadora de CSS. Uso: limpiar.py DIRECTORIO_PROYECTO SALIDA archivo.css [...]"""
import re, sys
from pathlib import Path
import tinycss2

root, out, files = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
out.mkdir(parents=True, exist_ok=True)
corpus = '\n'.join(p.read_text(errors='ignore') for p in root.rglob('*')
                   if p.suffix in ('.html', '.js', '.py') and 'vista-previa' not in p.parts and 'pruebas' not in p.parts)
known = {}
def alive(name):
    if name not in known:
        known[name] = re.search(r'(?<![\w-])' + re.escape(name) + r'(?![\w-])', corpus) is not None
    return known[name]
RISKY = ('dvh', 'svh', 'lvh', 'dvw', 'svw', 'env(', 'clamp(', 'min(', 'max(', 'color-mix', 'var(', '-webkit-', '-moz-', 'fit-content', 'has(')
dead_tokens, stats = set(), {'selectores': 0, 'reglas': 0, 'declaraciones': 0}

def strip_functional(sel):
    # El contenido de :not() :is() :where() :has() no se juzga (quitarlo cambiaría el significado).
    out, depth, i = [], 0, 0
    while i < len(sel):
        m = re.match(r':(not|is|where|has|nth-child|nth-of-type)\(', sel[i:])
        if m and depth == 0:
            depth, i = 1, i + len(m.group(0)); continue
        if depth:
            depth += sel[i] == '('; depth -= sel[i] == ')'; i += 1; continue
        out.append(sel[i]); i += 1
    return ''.join(out)

def split_selectors(prelude):
    parts, depth, cur = [], 0, ''
    for ch in prelude:
        if ch in '([': depth += 1
        if ch in ')]': depth -= 1
        if ch == ',' and depth == 0: parts.append(cur); cur = ''
        else: cur += ch
    parts.append(cur)
    return parts

def selector_dead(sel):
    plain = re.sub(r'\[[^\]]*\]', '', strip_functional(sel))
    for kind, name in re.findall(r'([.#])(-?[_a-zA-Z][\w-]*)', plain):
        if not alive(name):
            dead_tokens.add(kind + name); return True
    return False

def norm(text): return ' '.join(text.split())

def process(nodes, context):
    """Devuelve texto limpio de una lista de reglas."""
    items = []  # (node, prelude_text, decl_list or None)
    for node in nodes:
        if node.type == 'qualified-rule':
            prelude = tinycss2.serialize(node.prelude)
            selectors = split_selectors(prelude)
            keep = [s for s in selectors if not selector_dead(s)]
            stats['selectores'] += len(selectors) - len(keep)
            if not keep:
                stats['reglas'] += 1; continue
            prelude = ','.join(keep) if len(keep) != len(selectors) else prelude
            decls = tinycss2.parse_blockless_rule_list if False else tinycss2.parse_declaration_list(node.content, skip_comments=False, skip_whitespace=False)
            items.append([node, prelude, decls])
        elif node.type == 'at-rule' and node.lower_at_keyword in ('media', 'supports') and node.content is not None:
            inner = tinycss2.parse_rule_list(node.content, skip_comments=False, skip_whitespace=False)
            text = process(inner, context + (norm(tinycss2.serialize(node.prelude)),))
            if text.strip():
                items.append([None, '@' + node.at_keyword + tinycss2.serialize(node.prelude) + '{' + text + '}', None])
            else:
                stats['reglas'] += 1
        else:
            items.append([None, node.serialize(), None])
    # Declaraciones pisadas por una regla posterior con el mismo selector exacto (mismo contexto).
    last = {}
    for index in range(len(items) - 1, -1, -1):
        node, prelude, decls = items[index]
        if decls is None: continue
        key = norm(prelude)
        seen_here = {}
        for d_index in range(len(decls) - 1, -1, -1):
            d = decls[d_index]
            if d.type != 'declaration': continue
            value = norm(tinycss2.serialize(d.value)); prop = d.lower_name
            later = last.get((key, prop))
            inner_dup = seen_here.get(prop)
            if inner_dup is not None and inner_dup == (value, d.important):
                decls[d_index] = None; stats['declaraciones'] += 1; continue     # duplicado exacto en la misma regla
            if later is not None and inner_dup is None:
                later_value, later_important = later
                safe = not any(r in later_value for r in RISKY) and not prop.startswith('-') and not any(r in value for r in ('-webkit-', '-moz-'))
                if safe and (later_important or not d.important):
                    decls[d_index] = None; stats['declaraciones'] += 1; continue
            seen_here.setdefault(prop, (value, d.important))
        for prop, pair in seen_here.items():
            last.setdefault((key, prop), pair)
    text = []
    for node, prelude, decls in items:
        if decls is None: text.append(prelude); continue
        # Declaration.serialize() no incluye el «;» separador: hay que ponerlo.
        body = ''.join(d.serialize() + ';' if d.type == 'declaration' else d.serialize() for d in decls if d is not None)
        body = re.sub(r';\s*;', ';', body)
        if not re.search(r'[^\s;]', re.sub(r'/\*.*?\*/', '', body, flags=re.S)):
            stats['reglas'] += 1; continue
        text.append(prelude + '{' + body + '}')
    return ''.join(text)

for name in files:
    source = (root / name).read_text()
    rules = tinycss2.parse_stylesheet(source, skip_comments=False, skip_whitespace=False)
    cleaned = process(rules, ())
    (out / name).write_text(cleaned)
    print(f'{name}: {len(source)} → {len(cleaned)} bytes')
print(stats)
print('clases/ids sin uso:', ' '.join(sorted(dead_tokens)))
