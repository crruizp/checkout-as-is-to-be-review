# Checkout AS-IS / TO-BE review

Página pública, autocontenida y de solo lectura para contrastar el AS-IS observado con el TO-BE del rediseño de Checkout.

## Contenido

- 18 familias de reglas con evidencia, intención, brecha y dependencias.
- 112 fichas curadas de `asis.json`, publicadas sin URLs privadas.
- 38 dudas del registro original, sin enlaces directos a herramientas privadas.
- Vista agregada de equipos y capacidades que bloquean decisiones o contratos.

Las reglas pendientes no son acuerdos y la página no acredita configuración runtime, tráfico, binarios publicados ni aprobación humana.

## Reconstruir

```bash
python3 build_site.py
```

El script lee el CSV original desde `../source/checkout-dudas-estimacion.csv` y genera `index.html` y `404.html`.
