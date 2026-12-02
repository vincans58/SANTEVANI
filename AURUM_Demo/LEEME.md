# Santevani Specialty Coffee V10.10 · Demo local

Versión del 6 de noviembre de 2026. SANTEVANI CLUB se presenta como comunidad y lista de interés, sin niveles ni numeración. Coffee Cart muestra una cubierta opaca y permite probar una consulta de evento o la lista de apertura. El mostrador incluye los registros en «Club y eventos».

## Abrir la experiencia actual

En macOS, Windows o Linux con Python 3. Primero instala la dependencia una vez:

```bash
python3 -m pip install -r requirements.txt
```

Después:

```sh
./iniciar-experiencia.sh
```

- Página: http://127.0.0.1:8773/
- Club: http://127.0.0.1:8773/#club
- Coffee Cart: http://127.0.0.1:8773/#encuentros
- Mostrador: http://127.0.0.1:8773/panel.html

Si el puerto está ocupado: `./iniciar-experiencia.sh 8780` y usa ese puerto. Detén el servidor con Control+C. El arranque crea la base local y compila el generador/lector de QR. Solo escucha en este equipo. El ZIP se entrega sin pedidos ni contactos guardados.

## Qué se puede probar

Explora bebidas, añade a la bolsa, revisa y confirma el pedido simulado. Tras la respuesta del servidor aparece el sello y después el comprobante con QR. Marca Listo en el mostrador y lee el QR para entregar. Los reintentos conservan el pedido y sus horas.

Prueba el interés del Club y las dos opciones de Coffee Cart con datos ficticios. Encontrarás los registros en el mostrador. Cambia entre ES y EN desde la cabecera.

## Estado

Esta experiencia no cobra, no recibe pedidos reales, no envía correos ni confirma reservas. La bolsa completa está pendiente de conectar a Stripe; los archivos del piloto previo se conservan como referencia. Wallet y los niveles del Club están en pausa. Las fotos de bebidas y escenas, tamaños, ingredientes y alérgenos están pendientes.

El diseño del Coffee Cart no se carga detrás de la cubierta. Mantén la cubierta hasta decidir expresamente su revelación. No guardes fotografías confidenciales en la carpeta pública `assets/`.

Consulta `GUIA_DEMO.md` para detalles. El paquete para Claude incluye `LEER_PRIMERO_CLAUDE.md` con las decisiones actuales y capturas. Cualquier conexión o publicación externa requiere autorización.
