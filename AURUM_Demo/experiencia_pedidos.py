"""Catálogo e importes ficticios de la experiencia local, separados del procesador de pago."""
import clientes

# Menú de lanzamiento V4 (noviembre 2026): 6 bebidas. Cada combinación que se cobra tiene su propia clave.
# PRECIOS: de muestra mientras el propietario los define (el V4 dice «precios por definir»).
# ALÉRGENOS: deducidos de las recetas de prueba; falta confirmarlos con las etiquetas de Torani,
# TAZO y Monin. Por eso alergenos_verificados=False y la página lo indica.
MILK = 'Leche'
_SPEC = [
    # clave, producto, nombre, tamaño, precio, foto, descripción, ingredientes, alérgenos
    ('mont', 'mont', 'Mont Blanc', '12 oz', 550, 'assets/foto-mont-blanc.jpg', 'Espresso · chocolate oscuro · crema Santevani',
     'Espresso, chocolate oscuro, leche 2 %, crema Santevani (crema, leche y vainilla), hielo. Nibs de cacao opcionales.', MILK),
    ('saffron', 'saffron', 'Saffron Latte', '12 oz', 650, 'assets/foto-saffron-latte.jpg', 'Espresso · azafrán natural · miel de azahar · leche',
     'Espresso, infusión de azafrán natural, miel de azahar, leche 2 %, hielo.', MILK),
    ('einsp', 'einsp', 'Einspanner', '12 oz', 550, 'assets/foto-einspanner.jpg', 'Espresso · café frío · crema Santevani',
     'Espresso, agua fría, hielo, crema Santevani (crema, leche y vainilla).', MILK),
    ('chai-mex-12', 'chai', 'Masala Chai Mexican', '12 oz', 500, 'assets/foto-masala-chai.jpg', 'Canela · toque de cacao',
     'Concentrado de chai especiado, leche 2 %, chocolate, canela, hielo.', MILK),
    ('chai-mex-16', 'chai', 'Masala Chai Mexican', '16 oz', 575, 'assets/foto-masala-chai.jpg', 'Canela · toque de cacao',
     'Concentrado de chai especiado, leche 2 %, chocolate, canela, hielo.', MILK),
    ('chai-coco-12', 'chai', 'Masala Chai Coconut', '12 oz', 500, 'assets/foto-masala-chai.jpg', 'Coco · especias',
     'Concentrado de chai especiado, leche de coco sin azúcar, leche 2 %, hielo.', 'Leche, coco'),
    ('chai-coco-16', 'chai', 'Masala Chai Coconut', '16 oz', 575, 'assets/foto-masala-chai.jpg', 'Coco · especias',
     'Concentrado de chai especiado, leche de coco sin azúcar, leche 2 %, hielo.', 'Leche, coco'),
    ('latte-12', 'latte', 'Iced Latte', '12 oz', 475, 'assets/foto-iced-latte.jpg', 'Espresso · leche',
     'Espresso, leche 2 %, hielo.', MILK),
    ('latte-16', 'latte', 'Iced Latte', '16 oz', 550, 'assets/foto-iced-latte.jpg', 'Espresso · leche',
     'Espresso, leche 2 %, hielo.', MILK),
    ('americano', 'americano', 'Americano', '12 oz', 375, 'assets/foto-americano.jpg', 'Espresso · agua',
     'Espresso y agua.', 'Ninguno en la receta'),
]
CATALOG = {key: dict(producto=product, nombre=name, tamano=size, precio=price, foto=photo, descripcion=flavor,
                     ingredientes=ingredients, alergenos=allergens, alergenos_verificados=False)
           for key, product, name, size, price, photo, flavor, ingredients, allergens in _SPEC}
MAX_LINES = 10


def items_for_request(data, buyer):
    lines = data.get('items')
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES:
        raise ValueError('Elige al menos una bebida de la carta.')
    items, seen = [], set()
    for line in lines:
        if not isinstance(line, dict):
            raise ValueError('Revisa las bebidas de tu bolsa.')
        key, quantity = line.get('id'), line.get('cantidad')
        if not isinstance(key, str) or key not in CATALOG or key in seen:
            raise ValueError('Revisa las bebidas de tu bolsa.')
        if type(quantity) is not int or not 1 <= quantity <= 8:
            raise ValueError('Elige entre 1 y 8 unidades de cada bebida.')
        seen.add(key)
        items.append(dict(id=key, cantidad=quantity, para=clientes.recipients(line, quantity, buyer),
                          **CATALOG[key]))
    return items
