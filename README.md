# Checkout AS-IS / TO-BE review

Página pública, autocontenida y de solo lectura para contrastar el AS-IS observado con el TO-BE del rediseño de Checkout.

**Página:** https://checkout-as-is-to-be-review.crruizp.chatgpt.site/

## Contenido

- 18 familias de reglas con evidencia, intención, brecha y dependencias.
- 112 fichas curadas de `asis.json`, publicadas sin URLs privadas.
- 38 dudas del registro original, sin enlaces directos a herramientas privadas.
- Un ejemplo concreto por duda para facilitar refinamiento y cierre.
- Roadmap sugerido de IA con cinco fases, entregables y compuertas humanas.
- Vista agregada de equipos y capacidades que bloquean decisiones o contratos.

Las reglas pendientes no son acuerdos y la página no acredita configuración runtime, tráfico, binarios publicados ni aprobación humana.

## Reconstruir

```bash
python3 build_site.py
```

El script requiere el paquete de trabajo local no publicado: lee el CSV desde `../source/checkout-dudas-estimacion.csv` y las fichas desde `../checkout-discovery-rag/knowledge/asis.json`; después genera `index.html` y `404.html`.
