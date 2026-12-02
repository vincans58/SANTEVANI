import sys
from pathlib import Path
from PIL import Image, ImageChops
a, b = Path(sys.argv[1]), Path(sys.argv[2])
total_bad = 0
for f in sorted(a.glob('*.png')):
    g = b / f.name
    if not g.exists(): print('FALTA', f.name); total_bad += 1; continue
    x, y = Image.open(f).convert('RGB'), Image.open(g).convert('RGB')
    if x.size != y.size:
        print(f'{f.name}: tamaño distinto {x.size} vs {y.size}'); total_bad += 1; continue
    diff = ImageChops.difference(x, y)
    box = diff.getbbox()
    if box:
        px = sum(1 for p in diff.get_flattened_data() if max(p) > 24)
        print(f'{f.name}: {px} píxeles distintos en {box}')
        if px: total_bad += 1
        diff.point(lambda v: 255 if v > 24 else 0).save(b / f'DIFF_{f.name}')
print('idénticas' if not total_bad else f'{total_bad} con diferencias')
