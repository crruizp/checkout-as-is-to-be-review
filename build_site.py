#!/usr/bin/env python3
"""Build the public, read-only Checkout AS-IS/TO-BE review page."""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
QUESTIONS_CSV = ROOT.parent / "source" / "checkout-dudas-estimacion.csv"
RAG_ASIS = ROOT.parent / "checkout-discovery-rag" / "knowledge" / "asis.json"
RAG_TAGGEO = ROOT.parent / "checkout-discovery-rag" / "knowledge" / "asis-taggeo.json"


QUESTION_EXAMPLES = {
    "D01": "Ejemplo: el piloto podría incluir Liverpool iOS con Login y entrega a domicilio, mientras Android, Guest, Suburbia, WAP y Click & Collect quedan como fases posteriores.",
    "D02": "Ejemplo: Checkout construye las pantallas, pero Logística entrega el contrato EDD y Analytics publica GTM; esas dos entregas se registran como dependencias, no como esfuerzo del equipo Checkout.",
    "D03": "Ejemplo: si CHEC-3914 y CHEC-3915 describen el mismo cambio Web con criterios distintos, uno debe quedar como historia canónica y el otro como duplicado o referencia, sin sumar ambos al estimado.",
    "D04": "Ejemplo: una HU titulada Web que menciona callbacks nativos de Pocket no debe darse por multicanal; debe separarse qué aplica a Web, iOS, Android y quién certifica WAP.",
    "D05": "Ejemplo: el usuario selecciona dos artículos, entra a Checkout, vuelve a Bolsa y reintenta; se debe confirmar si conserva el mismo cartId, las mismas líneas y la intención de compra.",
    "D06": "Ejemplo: Comprar desde Mi Bolsa podría abrir el flujo de tres pasos, mientras Comprar ahora desde PDP conserva un flujo exprés de un solo SKU; Wishlist y Mesa necesitan destino explícito.",
    "D07": "Ejemplo: Wishlist puede quedar fuera de construcción, pero conservarse como origen que manda el artículo a Bolsa; eso exige navegación y QA, no rediseñar Wishlist.",
    "D08": "Ejemplo: un Guest selecciona dos piezas del SKU A, pulsa Comprar ahora, inicia sesión y regresa con el mismo SKU, cantidad y CP; si cancela Login debe volver a PDP sin crear un carrito duplicado.",
    "D09": "Ejemplo: seleccionar el domicilio B para esta compra actualiza Cart, pero no necesariamente lo vuelve predeterminado en Profile; cancelar debería restaurar la selección anterior acordada.",
    "D10": "Ejemplo: Header entrega {postalCode, addressId, storeId, source}; PDP consume CP y tienda, mientras Checkout requiere addressId y reglas claras de precedencia.",
    "D11": "Ejemplo: un Guest selecciona tienda y luego inicia sesión; si su cuenta ya tiene domicilio pero no tienda favorita, debe definirse cuál dato conserva el Header y qué mensaje se muestra.",
    "D12": "Ejemplo: con permiso de ubicación se muestran tiendas cercanas con stock del SKU; sin permiso se solicita CP o búsqueda manual y se evita prometer disponibilidad no validada.",
    "D13": "Ejemplo: con CP 03330 PDP puede mostrar una ventana estimada, pero Checkout solicita calle, número y colonia antes de confirmar la entrega.",
    "D14": "Ejemplo: domicilio reutiliza GET /delivery-options, pero C&C necesita respuesta por storeId y SKU; cada contrato debe tener owner, fixture, ambiente y fecha de disponibilidad.",
    "D15": "Ejemplo: una promesa disponible al entrar a Entrega vence antes de pagar; la UI debe decidir si recalcula, bloquea Continuar o permite elegir otra opción sin perder el carrito.",
    "D16": "Ejemplo: un carrito con refrigerador Big Ticket, libro NextDay y certificado no elegible para C&C puede separarse en grupos, en lugar de imponer un único calendario imposible.",
    "D17": "Ejemplo: C&C exige dos piezas, $500 mínimos y stock suficiente; si el usuario baja la cantidad a una, debe definirse qué validación aparece primero y cuándo se recalcula.",
    "D18": "Ejemplo: cambiar una chamarra de talla M a G conserva cantidad 1, pero vuelve a consultar inventario, precio y promociones antes de reemplazar el lineItem.",
    "D19": "Ejemplo: un producto con 12 tallas usa modal; al elegir una talla agotada debe mantener abierta la selección, explicar el agotado y no actualizar el carrito parcialmente.",
    "D20": "Ejemplo: al cambiar color se lanza una consulta conjunta; si promociones tarda pero inventario y precio responden, debe acordarse si se espera, se muestra estado parcial o se revierte.",
    "D21": "Ejemplo: con cero promociones queda Pago único; con una opción podría autoseleccionarse; con varias se pide elección. Falta acordar si esa regla es idéntica en tres pasos y One Page.",
    "D22": "Ejemplo: aplicar un cupón reduce el precio por debajo del mínimo de una promoción a 12 meses; el motor la invalida y el cliente debe quitarla, recalcular total y avisar al usuario.",
    "D23": "Ejemplo real: para el SKU 1189515169 Checkout ofrece “Empieza a pagar en marzo (N mensualidades)”, pero PDP solo muestra Pago único porque su regla no reconoce el texto con mensualidades; falta alinear contrato y presentación.",
    "D24": "Ejemplo: hay $300 de Monedero aplicado y el usuario activa Puntos BBVA; debe definirse si se retira Monedero automáticamente, cómo cambia el saldo y qué mensaje confirma la acción.",
    "D25": "Ejemplo: un SKU con garantía, Wallet en cero y límite de efectivo excedido podría ocultar Wallet y efectivo, pero conservar tarjeta; debe existir una precedencia única de restricciones.",
    "D26": "Ejemplo: el usuario sale a PayPal y cancela; Checkout debe recuperar el carrito sin duplicar orden. Para SPEI pendiente debe mostrar referencia y estado sin tratarlo como pago confirmado.",
    "D27": "Ejemplo: para un evento de tercero Checkout recibe eventId, ownerId, destinationAddressId y dedicatoria; se debe acordar cuál sistema es fuente de verdad y quién entrega cada campo.",
    "D28": "Ejemplo: el evento envía a Monterrey, pero el usuario tiene domicilio seleccionado en CDMX; debe definirse si se bloquea el cambio, se desvincula el evento o prevalece el destino del evento.",
    "D29": "Ejemplo: sin dedicatoria se muestra estado vacío; con 300 caracteres y límite de 200 se debe impedir continuar o truncar de forma consistente, nunca cortar silenciosamente distinto por canal.",
    "D30": "Ejemplo: en una selección de tres artículos, uno queda agotado antes de continuar; la alerta debe identificarlo y permitir retirarlo o volver a Bolsa sin perder los otros dos.",
    "D31": "Ejemplo: un reacondicionado Marketplace dentro de un evento podría no admitir domicilio del evento; se necesita mensaje y regla por actor, no una exclusión genérica sin explicación.",
    "D32": "Ejemplo: un producto cross-border promete 20 de diciembre y después pierde la fecha; se debe definir fuente, fallback visual y owner temporal de la bandera hasta P360.",
    "D33": "Ejemplo: alcohol requiere mayoría de edad y horario; motocicleta puede requerir datos adicionales. Debe aclararse qué validación ya existe y cuál cambia para el rediseño.",
    "D34": "Ejemplo: Finalizar compra responde timeout después de autorizar el pago; el reintento debe consultar el estado antes de crear otra orden y mostrar Compra en proceso si no hay certeza.",
    "D35": "Ejemplo: QA necesita una cuenta con tarjeta interna, un SKU con C&C y otro con promoción paymentFrom, además de mocks de 3DS, timeout y pago pendiente por canal.",
    "D36": "Ejemplo: begin_checkout debe observarse una sola vez en control y variante, con los mismos parámetros mínimos en Web, iOS y Android; abrir un modal interno no debe volver a dispararlo.",
    "D37": "Ejemplo: después de publicar GTM se ejecuta un recorrido controlado y se conserva evidencia correlacionada de DataLayer, tag, request GA4 y fila en BigQuery para envío y pago.",
    "D38": "Ejemplo: si Checkout no recibe rating del producto, el contrato debe decidir entre omitirlo o enviar un sentinela acordado; no inventarlo ni mezclarlo con la guía de cupones.",
}


def source_label(url: str) -> str:
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/")
    if "atlassian.net" in parsed.netloc:
        return path.rsplit("/", 1)[-1] if "/browse/" in path else "Tablero Jira"
    if "figma.com" in parsed.netloc:
        return "Figma"
    if "docs.google.com" in parsed.netloc:
        return "BRD" if "/spreadsheets/" in path else "Documento de trabajo"
    return parsed.netloc or "Fuente"


def load_questions() -> list[dict]:
    with QUESTIONS_CSV.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = []
    for row in rows:
        sources = []
        for url in (row.get("Fuentes") or "").split(" | "):
            if url.strip():
                label = source_label(url)
                if label not in sources:
                    sources.append(label)
        result.append({
            "id": row["ID"],
            "mission": row["Misión"],
            "priority": row["Prioridad"],
            "kind": row["Tipo"],
            "question": row["Duda"],
            "team": row["Equipo sugerido"],
            "done": row["Qué pedir para cerrar"],
            "impact": row["Por qué cambia la estimación"],
            "example": QUESTION_EXAMPLES.get(row["ID"], "Ejemplo pendiente de documentar con un recorrido y datos concretos."),
            "status": row.get("Estado") or "Abierta",
            "sources": sources,
        })
    return result


def load_evidence() -> list[dict]:
    records = []
    for path in (RAG_ASIS, RAG_TAGGEO):
        records.extend(json.loads(path.read_text(encoding="utf-8"))["records"])
    return [
        {
            "id": row["id"],
            "title": row["title"],
            "status": row["status"],
            "category": row["category"],
            "scope": row["scope"],
            "summary": row["summary"],
            "next": row.get("next_step", ""),
            "tags": row.get("tags", []),
            "dependencies": row.get("dependencies", []),
        }
        for row in records
    ]


CONTRASTS = [
    {
        "id": "R01", "scope": "Alcance", "status": "Falta decisión",
        "rule": "Piloto, canales y sesión",
        "asis": "Los cuatro hosts nativos, Web y BFF tienen recorridos y reglas distintas. La existencia de una ruta no acredita alcance compartido.",
        "tobe": "La referencia preliminar es Liverpool iOS 10.9.6, usuario autenticado, Mi Bolsa → Entrega a domicilio → entrada a Pago. Android queda como paridad por validar.",
        "gap": "Ratificar marcas, plataformas, Guest/Login y variantes que forman la primera entrega.",
        "deps": ["Producto/BA", "Líderes iOS y Android", "QA"],
        "questions": ["D01", "D02", "D04"], "rag": ["POCKET-50", "POCKET-51", "AUDIT-03"],
    },
    {
        "id": "R02", "scope": "Navegación", "status": "Conflicto",
        "rule": "Comprar general frente a Comprar ahora",
        "asis": "iOS y Android conservan intención y contexto distintos, pero hoy ambos recorridos pueden converger en One Page.",
        "tobe": "Comprar general desde Mi Bolsa debe usar tres pasos; Comprar ahora por artículo se trata como variante separada.",
        "gap": "Definir destino por origen y CTA, continuidad de sesión, cantidad de SKU y regreso sin pérdida de selección.",
        "deps": ["Producto/UX", "Checkout Apps", "Carrito"],
        "questions": ["D05", "D06", "D07", "D08"], "rag": ["POCKET-05", "POCKET-10", "POCKET-21", "ASIS-12"],
    },
    {
        "id": "R03", "scope": "Carrito", "status": "Falta decisión",
        "rule": "Inventario parcial y subconjunto elegible",
        "asis": "Cart puede formar un Buy Now con el subconjunto elegible cuando detecta agotados; excluye garantías, protección celular y regalos gratuitos.",
        "tobe": "El rediseño debe conservar contexto y explicar qué pasó al continuar o regresar a Bolsa.",
        "gap": "Falta la UX para uno, varios o todos los artículos agotados y la regla de recuperación.",
        "deps": ["Carrito", "Checkout Apps", "UX", "QA"],
        "questions": ["D05", "D30", "D34"], "rag": ["ASIS-12", "ASIS-25", "POCKET-13", "POCKET-24"],
    },
    {
        "id": "R04", "scope": "Entrega", "status": "Coincide",
        "rule": "Dirección del pedido no equivale a preferencia global",
        "asis": "Pocket actualiza la entrega en Cart. Profile puede aportar un domicilio predeterminado, pero la selección ordinaria no muestra una escritura global explícita.",
        "tobe": "Seleccionar para el pedido, dar de alta un domicilio y actualizar Header/Profile se estiman como operaciones distintas.",
        "gap": "Acordar cuándo se escribe la preferencia: confirmar, cancelar o completar compra.",
        "deps": ["Profile", "Checkout", "Header"],
        "questions": ["D09", "D10", "D11"], "rag": ["ASIS-13", "ASIS-58", "ASIS-62", "POCKET-06", "POCKET-52"],
    },
    {
        "id": "R05", "scope": "Entrega", "status": "Dependencia",
        "rule": "Alta y validación de domicilio",
        "asis": "Address Validator rechaza CP desconocido y combinaciones inconsistentes de estado, municipio y colonia. El primer domicilio puede volverse predeterminado.",
        "tobe": "El rango base usa un domicilio existente; alta, edición y domicilio con solo CP son variantes.",
        "gap": "Separar la validación de datos de la selección del pedido y definir mensajes recuperables.",
        "deps": ["Profile", "Address Validator", "UX"],
        "questions": ["D09", "D12", "D13"], "rag": ["ASIS-59", "ASIS-62", "POCKET-13"],
    },
    {
        "id": "R06", "scope": "EDD", "status": "Falta decisión",
        "rule": "Promesa por SKU y ausencia de fecha",
        "asis": "Pocket consulta EDD por separado, empata por SKU, toma la primera opción y tolera fallo o ausencia al construir One Page.",
        "tobe": "El paso de Entrega debe actualizar promesa después de elegir domicilio y decidir si Continuar se habilita sin fecha.",
        "gap": "Cerrar qué se muestra y qué bloquea cuando uno, varios o todos los SKU no tienen EDD.",
        "deps": ["Logística", "Inventario", "Checkout BFF", "QA"],
        "questions": ["D14", "D15", "D16"], "rag": ["ASIS-14", "POCKET-07", "POCKET-19", "POCKET-52"],
    },
    {
        "id": "R07", "scope": "EDD", "status": "Dependencia",
        "rule": "Reutilización o cambio del contrato EDD",
        "asis": "El backend actual ya recibe contexto de CP, modalidad y productos, con exclusiones por tipo de artículo.",
        "tobe": "La estimación debe separar escenario A, reutilización, de escenario B, cambio de contrato o dos promesas simultáneas.",
        "gap": "Faltan owner, endpoint, fixtures, entorno, capacidad y fecha objetivo del proveedor.",
        "deps": ["Logística", "Inventario", "Arquitectura", "QA"],
        "questions": ["D14", "D15", "D17"], "rag": ["ASIS-14", "ASIS-15", "ASIS-18"],
    },
    {
        "id": "R08", "scope": "Click & Collect", "status": "Dependencia",
        "rule": "Tienda, modalidad y productos excluidos",
        "asis": "Checkout usa la tienda del carrito para promesa; digitales, certificados, preventa, garantías y protección celular pueden quedar fuera de la consulta.",
        "tobe": "Click & Collect permanece separado del piloto de entrega a domicilio.",
        "gap": "Validar selección de tienda, promesa, falta de disponibilidad y retorno a Bolsa.",
        "deps": ["Tiendas", "Logística", "Checkout"],
        "questions": ["D14", "D17"], "rag": ["ASIS-15", "POCKET-24", "POCKET-31"],
    },
    {
        "id": "R09", "scope": "Variantes", "status": "Dependencia",
        "rule": "Cambio de SKU conserva o invalida estado",
        "asis": "Cantidad, inventario, precio y promoción se reprocesan en capas distintas; el RAG identifica el contrato SP-5806 como dependencia.",
        "tobe": "El selector de variante debe actualizar Bolsa sin duplicar reglas de catálogo o carrito.",
        "gap": "Definir quién cambia el SKU y qué conserva ante éxito, error o agotado.",
        "deps": ["PDP/S&B", "Carrito", "Checkout"],
        "questions": ["D18", "D19", "D20"], "rag": ["ASIS-25", "ASIS-42", "AUDIT-02"],
    },
    {
        "id": "R10", "scope": "Promociones", "status": "Falta decisión",
        "rule": "Promoción por artículo y estado sin selección",
        "asis": "Promotion distingue SKU, vendedor, banco, método, BIN, marca y multibuy; Cart reinicia y revalida promociones al entrar a Checkout.",
        "tobe": "El rediseño agrega selección por artículo y debe definir casos con 0, 1 o varias opciones.",
        "gap": "Acordar autoelección, pago único, bloqueo y diferencias entre tres pasos y One Page.",
        "deps": ["Promociones", "Pagos", "Producto", "Checkout"],
        "questions": ["D21", "D22", "D23"], "rag": ["ASIS-17", "ASIS-29", "ASIS-43", "POCKET-23"],
    },
    {
        "id": "R11", "scope": "Promociones", "status": "Dependencia",
        "rule": "Recálculo e invalidación",
        "asis": "Cambios de cantidad, cupón, SKU o medio pueden reprocesar carrito y promociones; existen modos Enabled, Disabled y SkuOnly sin valor runtime verificado.",
        "tobe": "La UI debe conservar únicamente selecciones todavía válidas y explicar el total nuevo.",
        "gap": "Faltan precedencia, respuesta contractual, flags efectivos y matriz de regresión.",
        "deps": ["Promotion Service", "Cart Service", "Payment Service"],
        "questions": ["D22", "D23", "D25"], "rag": ["ASIS-28", "ASIS-29", "ASIS-43", "AUDIT-02"],
    },
    {
        "id": "R12", "scope": "Pago", "status": "Conflicto",
        "rule": "Puntos BBVA y Monedero",
        "asis": "Web desactiva ambos sentidos. Pocket expone acciones separadas y no acredita la misma interacción ni éxito de la combinación.",
        "tobe": "Las historias de rediseño contienen señales incompatibles sobre exclusión y combinación.",
        "gap": "Pagos debe emitir una regla única por canal, precedencia y efecto sobre total y selección.",
        "deps": ["Pagos", "Negocio", "Checkout Apps", "QA"],
        "questions": ["D24", "D25", "D26"], "rag": ["ASIS-21", "ASIS-22", "ASIS-31", "POCKET-08", "POCKET-18", "POCKET-53"],
    },
    {
        "id": "R13", "scope": "Pago", "status": "Dependencia",
        "rule": "Métodos dinámicos, Wallet y tokenización",
        "asis": "Los métodos dependen de carrito, sesión, tarjeta y restricciones. Wallet diferencia saldo inexistente de saldo cero; tokenización tiene reglas propias.",
        "tobe": "La primera entrega solo requiere entrar a Pago y presentar métodos; cobro y combinaciones se estiman aparte.",
        "gap": "Definir smoke test de entrada y no incorporar antifraude, 3DS o tokenización al rango base sin cambio explícito.",
        "deps": ["Payment Service", "Wallet", "Tokenization"],
        "questions": ["D24", "D25", "D26"], "rag": ["ASIS-16", "ASIS-31", "ASIS-32", "ASIS-44", "ASIS-60"],
    },
    {
        "id": "R14", "scope": "Mesa de Regalos", "status": "Falta decisión",
        "rule": "Destino del evento y actor",
        "asis": "Los clientes transportan contexto de Mesa y Cart aplica restricciones; Web evita algunas autoasociaciones, sin regla única para todos los canales.",
        "tobe": "Evento propio, tercero, Guest y carrito mixto necesitan contrato y prioridad de destino.",
        "gap": "Decidir bloquear, desvincular o hacer prevalecer el evento cuando dirección o tienda no coinciden.",
        "deps": ["Mesa de Regalos", "Checkout", "Profile", "QA"],
        "questions": ["D27", "D28", "D29"], "rag": ["ASIS-27", "ASIS-42", "POCKET-14", "POCKET-26"],
    },
    {
        "id": "R15", "scope": "Orden", "status": "Dependencia",
        "rule": "Colocación, respuesta incierta y confirmación",
        "asis": "Colocar orden, retos 3DS/OTP, estado procesando y consultar confirmación son operaciones distintas. Confirmación no implica fulfillment terminado.",
        "tobe": "La frontera base termina al entrar a Pago; Finalizar compra y confirmación deben conservarse como variante separada.",
        "gap": "Acordar intento duplicado, pendiente, reintento, cobro parcial y recuperación.",
        "deps": ["Checkout", "Pagos", "Order Service", "QA"],
        "questions": ["D33", "D34", "D35"], "rag": ["ASIS-30", "ASIS-32", "ASIS-33", "ASIS-45", "POCKET-12", "POCKET-54"],
    },
    {
        "id": "R16", "scope": "Canales", "status": "Conflicto",
        "rule": "Paridad Web, iOS y Android",
        "asis": "Web usa One Checkout y posee un catálogo declarado de 402 reglas. Los hosts nativos y SDK tienen implementaciones y versiones distintas.",
        "tobe": "iOS es la referencia de estimación; Android es paridad por validar y Web solo sirve como contraste.",
        "gap": "No sumar reglas Web ni descontar Android por paridad hasta comprobar interfaces y flags.",
        "deps": ["Líderes de canal", "Arquitectura", "QA"],
        "questions": ["D03", "D04", "D05"], "rag": ["ASIS-20", "ASIS-34", "ASIS-65", "POCKET-09", "POCKET-28", "POCKET-50"],
    },
    {
        "id": "R17", "scope": "Runtime", "status": "Dependencia",
        "rule": "Flags, SDK y artefacto desplegado",
        "asis": "Se observaron tags y revisiones nominales, no digest, routing, tráfico ni flags. iOS tiene dos locks de Bolsa y Android declara One Page SNAPSHOT.",
        "tobe": "La estimación debe usar interfaces verificadas y registrar diferencias por plataforma.",
        "gap": "Resolver artefactos exactos, binarios de tienda, CMS/Firebase y valores de feature flags.",
        "deps": ["DevOps", "Mobile Platform", "Arquitectura"],
        "questions": ["D31", "D32", "D36"], "rag": ["ASIS-18", "POCKET-09", "POCKET-17", "POCKET-28", "AUDIT-01"],
    },
    {
        "id": "R18", "scope": "Salida", "status": "Dependencia",
        "rule": "Medición A/B y criterio de salida",
        "asis": "El inventario incluye historias de eventos GA4/Firebase/QM, pero no acredita implementación, paridad ni evidencia de tráfico.",
        "tobe": "El lanzamiento requiere eventos, variante, audiencia, métricas y criterio de rollback por canal.",
        "gap": "Definir owner, esquema, validación en BigQuery/QM y condición para ampliar tráfico.",
        "deps": ["Analytics", "Producto", "QA", "Release"],
        "questions": ["D36", "D37", "D38"], "rag": ["ASIS-18", "AUDIT-03"],
    },
    {
        "id": "R19", "scope": "Taggeo", "status": "Conflicto",
        "rule": "Guía, DataLayer, GTM y BigQuery son evidencias distintas",
        "asis": "iOS y Android conservan begin_checkout heredado; Web mezcla ATG y V1. En Web, shipping y payment aparecen en DataLayer pero no en BigQuery para el corte analizado.",
        "tobe": "Cada evento del rediseño debe acreditarse de punta a punta: contrato, disparo semántico, DataLayer o SDK, tag/request y registro final en BigQuery.",
        "gap": "La presencia del nombre del evento no prueba implementación completa ni medición; faltan recorridos controlados y evidencia correlacionada por canal.",
        "deps": ["Analytics", "QA", "Checkout Apps", "Checkout Web", "GTM"],
        "questions": ["D36", "D37", "D38"], "rag": ["TAGGEO-01", "TAGGEO-02", "TAGGEO-05", "TAGGEO-06", "TAGGEO-07"],
    },
    {
        "id": "R20", "scope": "Taggeo", "status": "Falta decisión",
        "rule": "Contrato canónico de parámetros de evento e item",
        "asis": "El corte mezcla omisión, not set, nil, texto libre, mayúsculas, index base 1 y nombres heredados. Android además llega con item_params vacío y un índice mapeado desde quantity.",
        "tobe": "La guía debe fijar por parámetro tipo, obligatoriedad, nivel, normalización, valor por defecto y ejemplos válidos para los tres eventos y cada canal.",
        "gap": "Confirmar si V1 sigue vigente o V2 la sustituye, y cerrar sentinelas como na/0.00, minúsculas, index base 0, categorías, pago y delivery_date.",
        "deps": ["Analytics", "Arquitectura de datos", "Checkout Apps", "Checkout Web", "Catálogo", "Logística"],
        "questions": ["D36", "D37"], "rag": ["TAGGEO-03", "TAGGEO-05", "TAGGEO-09"],
    },
    {
        "id": "R21", "scope": "Salida", "status": "Dependencia",
        "rule": "Publicación GTM, no duplicidad y criterio de rollback",
        "asis": "El workspace JF - Eventos de checkout contiene tags V1 y cambios a triggers ATG, pero está pendiente de VoBo y publicación. Configurado no equivale a activo.",
        "tobe": "La salida necesita owner, versión de contenedor, ventana de publicación, validación posterior, monitoreo de duplicados y rollback por canal.",
        "gap": "Identificar aprobador y demostrar que begin_checkout se dispara solo al llegar, y que shipping/payment llegan a BigQuery sin triggers falsos.",
        "deps": ["Analytics", "GTM", "Release", "QA", "Producto"],
        "questions": ["D36", "D37", "D38"], "rag": ["TAGGEO-04", "TAGGEO-07", "TAGGEO-08", "TAGGEO-10"],
    },
]


def build() -> None:
    questions = load_questions()
    evidence = load_evidence()
    data = json.dumps({"contrasts": CONTRASTS, "questions": questions, "evidence": evidence}, ensure_ascii=False).replace("</", "<\\/")
    document = TEMPLATE.replace("__GANTT__", (ROOT / "gantt.html").read_text(encoding="utf-8")).replace("__DATA__", data)
    (ROOT / "index.html").write_text(document, encoding="utf-8")
    (ROOT / "404.html").write_text(document, encoding="utf-8")


TEMPLATE = r'''<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="robots" content="noindex,nofollow">
  <meta name="description" content="Contraste público AS-IS y TO-BE del rediseño de Checkout, con dudas y dependencias verificables.">
  <title>Checkout · contraste AS-IS / TO-BE</title>
  <style>
    :root{--ink:#16202a;--muted:#5f6c77;--paper:#f3f6f8;--white:#fff;--line:#cfd8df;--magenta:#b5165a;--amber:#d99000;--green:#14745b;--blue:#22577a;--red:#a43931;--shadow:0 12px 40px rgba(22,32,42,.1)}
    *{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font-family:"Avenir Next","Segoe UI",sans-serif;line-height:1.55}button,input,select{font:inherit}a{color:inherit}.shell{width:min(1440px,calc(100% - 40px));margin:auto}.hero{position:relative;overflow:hidden;padding:54px 0 42px;background:var(--ink);color:white;border-bottom:7px solid var(--magenta)}.hero:after{content:"AS-IS  ⇄  TO-BE";position:absolute;right:-20px;bottom:-25px;color:rgba(255,255,255,.05);font:700 clamp(52px,9vw,132px)/1 "Avenir Next",sans-serif;white-space:nowrap}.hero-grid{display:grid;grid-template-columns:1.4fr .6fr;gap:48px;align-items:end}.hero h1{position:relative;z-index:1;margin:0 0 14px;font:700 clamp(39px,6vw,78px)/.98 Georgia,serif;max-width:820px;letter-spacing:-.035em}.hero p{position:relative;z-index:1;margin:0;max-width:760px;color:#d9e2e8;font-size:18px}.stamp{position:relative;z-index:1;border-left:3px solid var(--magenta);padding-left:18px}.stamp strong{display:block;font-size:29px}.stamp span{color:#b9c7d1}.notice{padding:13px 0;background:#fff3c9;border-bottom:1px solid #e8ce78;font-size:14px}.notice strong{color:#6e4a00}.metrics{display:grid;grid-template-columns:repeat(5,1fr);background:var(--white);border:1px solid var(--line);box-shadow:var(--shadow);margin-top:30px}.metric{padding:24px;border-right:1px solid var(--line)}.metric:last-child{border:0}.metric b{display:block;font:700 34px/1 Georgia,serif;color:var(--magenta)}.metric span{display:block;margin-top:7px;color:var(--muted);font-size:14px}.decision-strip{margin:28px 0 0;padding:22px 24px;background:var(--ink);color:white}.decision-strip h2{margin:0 0 15px;font-size:16px}.decision-list{display:grid;grid-template-columns:repeat(5,1fr);gap:1px;background:#46515b}.decision{background:var(--ink);padding:13px 15px;font-size:13px}.decision b{display:block;color:#ffcf60;margin-bottom:4px}.tabs{position:sticky;top:0;z-index:20;background:rgba(243,246,248,.94);backdrop-filter:blur(12px);border-bottom:1px solid var(--line);margin-top:34px}.tab-row{display:flex;gap:0;overflow:auto}.tab{border:0;border-bottom:3px solid transparent;background:transparent;padding:17px 20px;color:var(--muted);cursor:pointer;white-space:nowrap}.tab[aria-selected="true"]{color:var(--ink);border-color:var(--magenta);font-weight:700}.tab:focus-visible,.control:focus-visible,summary:focus-visible{outline:3px solid #64a9d1;outline-offset:2px}.panel{padding:38px 0 70px}.panel[hidden]{display:none}.section-head{display:grid;grid-template-columns:.75fr 1.25fr;gap:30px;align-items:end;margin-bottom:24px}.section-head h2{margin:0;font:700 clamp(29px,4vw,47px)/1.03 Georgia,serif}.section-head p{margin:0;color:var(--muted);max-width:780px}.controls{display:grid;grid-template-columns:1fr 230px 230px;gap:10px;margin:22px 0}.control{width:100%;border:1px solid var(--line);background:white;padding:11px 13px;border-radius:0;color:var(--ink)}.ledger-wrap{overflow:auto;border:1px solid var(--line);background:white;box-shadow:var(--shadow)}.ledger{width:100%;border-collapse:collapse;min-width:1080px}.ledger th{position:sticky;top:56px;z-index:2;text-align:left;padding:12px 14px;background:#e7edf1;border-bottom:1px solid var(--line);font-size:12px;color:#45525d}.ledger td{vertical-align:top;padding:16px 14px;border-bottom:1px solid var(--line);font-size:14px}.ledger tr:last-child td{border-bottom:0}.ledger tr:hover td{background:#fafcfd}.rule{min-width:190px}.rule b{display:block;font-size:16px}.code{color:var(--muted);font-size:12px}.asis{border-left:4px solid var(--green)}.tobe{border-left:4px solid var(--magenta)}.gap{border-left:4px solid var(--amber)}.status{display:inline-block;padding:4px 8px;font-size:12px;font-weight:700;border:1px solid currentColor}.s-coincide{color:var(--green)}.s-conflicto{color:var(--red)}.s-falta-decisión{color:#8a5d00}.s-dependencia{color:var(--blue)}.chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:9px}.chip{padding:2px 6px;background:#edf2f5;color:#4d5a65;font-size:11px}.qgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.qcard{background:white;border:1px solid var(--line)}.qcard summary{cursor:pointer;padding:17px 18px;list-style:none}.qcard summary::-webkit-details-marker{display:none}.qcard[open]{border-color:#8fa2b0;box-shadow:var(--shadow)}.qtop{display:flex;gap:8px;align-items:center;margin-bottom:8px}.qid{font-weight:800}.priority{font-size:11px;padding:2px 7px;color:white}.p0{background:var(--magenta)}.p1{background:var(--blue)}.salida{background:var(--amber);color:#342400}.qcard h3{margin:0;font-size:16px;line-height:1.35}.qmeta{color:var(--muted);font-size:12px;margin-top:7px}.qbody{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:0 18px 18px;border-top:1px solid var(--line)}.qbody h4{margin:15px 0 4px;font-size:12px}.qbody p{margin:0;font-size:13px}.wide{grid-column:1/-1}.deps{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.dep{background:white;border-top:5px solid var(--blue);padding:20px;border-left:1px solid var(--line);border-right:1px solid var(--line);border-bottom:1px solid var(--line)}.dep h3{margin:0 0 10px}.dep ul{margin:0;padding-left:18px}.dep li{margin:8px 0;font-size:14px}.evidence-list{display:grid;gap:1px;background:var(--line);border:1px solid var(--line)}.evidence-row{display:grid;grid-template-columns:150px 1fr 1.25fr;gap:18px;background:white;padding:17px}.evidence-row h3{margin:0;font-size:16px}.evidence-row p{margin:5px 0 0;font-size:13px}.evidence-row .next{color:var(--muted)}.empty{padding:38px;text-align:center;color:var(--muted);background:white;border:1px dashed var(--line)}.count{color:var(--muted);font-size:13px;margin:8px 0 15px}.footer{background:var(--ink);color:#cdd8df;padding:28px 0;font-size:13px}.footer b{color:white}.footer-grid{display:flex;justify-content:space-between;gap:20px}.public-note{max-width:800px}.toplink{color:white}.toplink:hover{text-decoration:none}
    .question-example{grid-column:1/-1;margin-top:15px;padding:14px 15px;background:#eef6fb;border-left:4px solid var(--blue)}.question-example h4{margin:0 0 4px}.roadmap{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px;counter-reset:phase}.phase{position:relative;background:white;border:1px solid var(--line);border-top:5px solid var(--magenta);padding:20px;min-height:310px}.phase:before{counter-increment:phase;content:"0" counter(phase);display:block;font:700 28px/1 Georgia,serif;color:var(--magenta);margin-bottom:15px}.phase h3{margin:0 0 8px;font-size:17px}.phase .duration{display:inline-block;margin-bottom:12px;color:var(--muted);font-size:12px}.phase h4{margin:15px 0 4px;font-size:12px}.phase p{margin:0;font-size:13px}.human-gate{margin-top:15px;padding:10px;background:#fff3c9;border-left:3px solid var(--amber);font-size:13px}.roadmap-principles{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:18px}.principle{background:var(--ink);color:white;padding:18px}.principle b{display:block;color:#ffcf60;margin-bottom:5px}.principle span{font-size:13px;color:#d9e2e8}
    @media(max-width:1100px){.roadmap{grid-template-columns:repeat(2,1fr)}.phase:last-child{grid-column:1/-1}}
    @media(max-width:900px){.hero-grid,.section-head{grid-template-columns:1fr}.metrics{grid-template-columns:repeat(2,1fr)}.metric{border-bottom:1px solid var(--line)}.metric:nth-child(2n){border-right:0}.decision-list{grid-template-columns:1fr}.controls{grid-template-columns:1fr}.qgrid,.deps,.roadmap-principles{grid-template-columns:1fr}.evidence-row{grid-template-columns:1fr}.hero{padding-top:36px}.stamp{max-width:380px}.footer-grid{display:block}.toplink{display:inline-block;margin-top:14px}}
    @media(max-width:560px){.shell{width:min(100% - 22px,1440px)}.metrics,.roadmap{grid-template-columns:1fr}.phase:last-child{grid-column:auto}.metric{border-right:0;border-bottom:1px solid var(--line)!important}.qbody{grid-template-columns:1fr}.wide,.question-example{grid-column:auto}.tab{padding:13px 14px}.hero h1{font-size:40px}}
    @media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
    @media print{.tabs,.controls,.notice{display:none}.hero{padding:20px 0;background:white;color:black;border-bottom:2px solid black}.hero p,.stamp span{color:#333}.hero:after{display:none}.panel{display:block!important;padding:25px 0}.ledger-wrap{overflow:visible;box-shadow:none}.ledger{min-width:0}.qgrid,.deps{grid-template-columns:1fr 1fr}.qcard{break-inside:avoid}.footer{background:white;color:#333}}
  </style>
</head>
<body>
  <header class="hero" id="top"><div class="shell hero-grid"><div><h1>Checkout: lo que existe y lo que todavía hay que decidir</h1><p>Conciliación del AS‑IS observado en código con el TO‑BE del rediseño. La página hace visibles las tensiones, las dudas y las dependencias que cambian el rango.</p></div><div class="stamp"><strong>Corte 3 dic 2026</strong><span>iOS como referencia · Android por validar · evidencia antes que fecha</span></div></div></header>
  <div class="notice"><div class="shell"><strong>Versión pública.</strong> Conserva folios y trazabilidad, pero omite vínculos directos a herramientas privadas. Las reglas pendientes no son acuerdos.</div></div>
  <main class="shell">
    <section class="metrics" aria-label="Resumen"><div class="metric"><b id="ruleCount">—</b><span>familias de reglas contrastadas</span></div><div class="metric"><b id="evidenceCount">—</b><span>fichas AS‑IS curadas</span></div><div class="metric"><b id="doubtCount">—</b><span>dudas del registro original</span></div><div class="metric"><b id="p0Count">—</b><span>dudas P0</span></div><div class="metric"><b id="depCount">—</b><span>equipos o dependencias</span></div></section>
    <section class="decision-strip" aria-labelledby="blockers"><h2 id="blockers">Cinco decisiones que mueven el rango iOS</h2><div class="decision-list"><div class="decision"><b>Alcance</b>Marcas, canales, sesión y variantes del piloto.</div><div class="decision"><b>Navegación</b>Comprar general a tres pasos, sin mezclar Exprés.</div><div class="decision"><b>Dirección</b>Pedido, libreta y preferencia global son estados distintos.</div><div class="decision"><b>EDD</b>Qué ocurre cuando falta fecha y si cambia el contrato.</div><div class="decision"><b>Dependencias</b>Owners, fixtures, flags y artefactos exactos.</div></div></section>
  </main>
  <nav class="tabs" aria-label="Vistas"><div class="shell tab-row"><button class="tab" data-panel="contrast" aria-selected="true">Contraste de reglas</button><button class="tab" data-panel="evidence" aria-selected="false">Evidencia RAG</button><button class="tab" data-panel="questions" aria-selected="false">Dudas</button><button class="tab" data-panel="roadmap" aria-selected="false">Roadmap IA</button><button class="tab" data-panel="gantt" aria-selected="false">Gantt de desarrollo</button><button class="tab" data-panel="dependencies" aria-selected="false">Dependencias</button></div></nav>
  <main class="shell">
    <section class="panel" id="contrast"><div class="section-head"><h2>AS‑IS / TO‑BE</h2><p>Cada fila separa la conducta observada, la intención del rediseño y la brecha que necesita una decisión o una entrega externa. “Coincide” significa alineación conceptual, no aprobación del alcance.</p></div><div class="controls"><input class="control" id="ruleSearch" placeholder="Buscar regla, duda, dependencia o ID RAG" aria-label="Buscar reglas"><select class="control" id="ruleStatus" aria-label="Estado de contraste"><option value="">Todos los estados</option></select><select class="control" id="ruleScope" aria-label="Dominio"><option value="">Todos los dominios</option></select></div><p class="count" id="ruleShown"></p><div class="ledger-wrap"><table class="ledger"><thead><tr><th>Regla</th><th>AS‑IS observado</th><th>TO‑BE del rediseño</th><th>Duda o dependencia</th><th>Estado / evidencia</th></tr></thead><tbody id="ruleRows"></tbody></table></div></section>
    <section class="panel" id="evidence" hidden><div class="section-head"><h2>Evidencia curada</h2><p>Las 112 fichas AS‑IS/Pocket/estimación y 10 fichas del manual de taggeo. Se omiten vínculos privados, pero se conservan ID, estado, alcance, resumen y siguiente paso.</p></div><div class="controls"><input class="control" id="eSearch" placeholder="Buscar ID, regla, alcance o dependencia" aria-label="Buscar evidencia"><select class="control" id="eStatus" aria-label="Estado de evidencia"><option value="">Todos los estados</option></select><select class="control" id="eCategory" aria-label="Categoría"><option value="">Todas las categorías</option></select></div><p class="count" id="eShown"></p><div class="evidence-list" id="eRows"></div></section>
    <section class="panel" id="questions" hidden><div class="section-head"><h2>Registro de dudas</h2><p>Las 38 preguntas del corte original, ahora con un escenario concreto para facilitar la conversación. El ejemplo no resuelve la duda: muestra qué decisión o evidencia hace falta.</p></div><div class="controls"><input class="control" id="qSearch" placeholder="Buscar pregunta, ejemplo, equipo, misión o folio" aria-label="Buscar dudas"><select class="control" id="qPriority" aria-label="Prioridad"><option value="">Todas las prioridades</option><option>P0</option><option>P1</option><option>Salida</option></select><select class="control" id="qKind" aria-label="Tipo"><option value="">Todos los tipos</option></select></div><p class="count" id="qShown"></p><div class="qgrid" id="qRows"></div></section>
    <section class="panel" id="roadmap" hidden><div class="section-head"><h2>Roadmap sugerido para IA</h2><p>La IA acelera descubrimiento, contraste y cobertura; Producto, Arquitectura y los dueños de dominio conservan la decisión. Las duraciones son rangos de planeación, no compromisos.</p></div><div class="roadmap" aria-label="Fases del roadmap de IA"><article class="phase"><h3>Base gobernada</h3><span class="duration">1 semana</span><h4>Trabajo de IA</h4><p>Indexar repos, Jira, BRD, taggeo y contratos con versión, commit, fecha y nivel de confianza.</p><h4>Entregable</h4><p>RAG reproducible, inventario de fuentes y ficha de procedencia.</p><div class="human-gate"><b>Compuerta humana:</b> owners autorizan fuentes, accesos y alcance.</div></article><article class="phase"><h3>Extracción de reglas</h3><span class="duration">1–2 semanas</span><h4>Trabajo de IA</h4><p>Proponer reglas AS‑IS, contradicciones, supuestos y dependencias con evidencia de código o documento.</p><h4>Entregable</h4><p>Matriz regla → canal → fuente → estado → owner.</p><div class="human-gate"><b>Compuerta humana:</b> cada dominio acepta, corrige o rechaza candidatos.</div></article><article class="phase"><h3>Contraste TO‑BE</h3><span class="duration">1–2 semanas</span><h4>Trabajo de IA</h4><p>Comparar Figma/Jira contra AS‑IS, generar escenarios y convertir dudas en decisiones verificables.</p><h4>Entregable</h4><p>Mapa de brechas, contratos faltantes y rango estimable por canal.</p><div class="human-gate"><b>Compuerta humana:</b> Producto/UX cierra conducta y Arquitectura contratos.</div></article><article class="phase"><h3>QA y asistencia de implementación</h3><span class="duration">Por sprint</span><h4>Trabajo de IA</h4><p>Generar fixtures, casos Given/When/Then, matriz de regresión y borradores de cambios bajo revisión.</p><h4>Entregable</h4><p>Pruebas trazables por regla, canal y dependencia; PR siempre revisado.</p><div class="human-gate"><b>Compuerta humana:</b> Desarrollo aprueba código y QA acredita recorridos.</div></article><article class="phase"><h3>Control de deriva</h3><span class="duration">Continuo</span><h4>Trabajo de IA</h4><p>Reindexar por release, detectar reglas alteradas, contratos incompatibles y evidencia analítica faltante.</p><h4>Entregable</h4><p>Reporte delta, alertas de contradicción y cobertura antes/después.</p><div class="human-gate"><b>Compuerta humana:</b> Release decide salida, tráfico y rollback.</div></article></div><div class="roadmap-principles"><div class="principle"><b>Evidencia antes que generación</b><span>Ninguna regla se publica sin fuente, versión y owner.</span></div><div class="principle"><b>IA propone; el dominio decide</b><span>Los modelos no aprueban negocio, seguridad, pagos ni producción.</span></div><div class="principle"><b>Medir valor</b><span>Tiempo para cerrar dudas, cobertura de reglas, defectos escapados y deriva detectada.</span></div></div></section>
    __GANTT__
    <section class="panel" id="dependencies" hidden><div class="section-head"><h2>Dependencias verificables</h2><p>Agrupación por equipo o capacidad. Cada elemento indica qué reglas y dudas esperan una decisión, contrato, fixture, flag o evidencia de runtime.</p></div><div class="controls"><input class="control" id="depSearch" placeholder="Buscar equipo, regla o duda" aria-label="Buscar dependencias"><select class="control" id="depState" aria-label="Estado relacionado"><option value="">Todos los estados</option></select><span></span></div><p class="count" id="depShown"></p><div class="deps" id="depRows"></div></section>
  </main>
  <footer class="footer"><div class="shell footer-grid"><div class="public-note"><b>Fuentes del corte:</b> RAG de Checkout, código fijado por commit, registro de dudas, Jira/BRD/Figma y manual de taggeo al 2 dic, AS‑IS al 3 dic 2026. No acredita flags activos, tráfico, binarios publicados ni aprobación humana.</div><a class="toplink" href="#top">Volver arriba</a></div></footer>
  <script type="application/json" id="data">__DATA__</script>
  <script>
  const DATA=JSON.parse(document.getElementById('data').textContent),$=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)];
  const norm=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const match=(q,values)=>{const terms=norm(q).trim().split(/\s+/).filter(Boolean),hay=norm(values.join(' '));return terms.every(t=>hay.includes(t))};
  const slug=s=>'s-'+norm(s).replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
  const uniq=xs=>[...new Set(xs)].sort((a,b)=>a.localeCompare(b,'es'));
  function fillSelect(el,items){el.insertAdjacentHTML('beforeend',items.map(x=>'<option>'+esc(x)+'</option>').join(''))}
  const statuses=uniq(DATA.contrasts.map(x=>x.status)),scopes=uniq(DATA.contrasts.map(x=>x.scope));fillSelect($('#ruleStatus'),statuses);fillSelect($('#ruleScope'),scopes);fillSelect($('#depState'),statuses);fillSelect($('#qKind'),uniq(DATA.questions.map(x=>x.kind)));fillSelect($('#eStatus'),uniq(DATA.evidence.map(x=>x.status)));fillSelect($('#eCategory'),uniq(DATA.evidence.map(x=>x.category)));
  const deps=uniq(DATA.contrasts.flatMap(x=>x.deps));$('#ruleCount').textContent=DATA.contrasts.length;$('#evidenceCount').textContent=DATA.evidence.length;$('#doubtCount').textContent=DATA.questions.length;$('#p0Count').textContent=DATA.questions.filter(x=>x.priority==='P0').length;$('#depCount').textContent=deps.length;
  function chips(items){return '<div class="chips">'+items.map(x=>'<span class="chip">'+esc(x)+'</span>').join('')+'</div>'}
  function renderRules(){const q=$('#ruleSearch').value,status=$('#ruleStatus').value,scope=$('#ruleScope').value;const rows=DATA.contrasts.filter(r=>(!status||r.status===status)&&(!scope||r.scope===scope)&&match(q,[r.id,r.scope,r.status,r.rule,r.asis,r.tobe,r.gap,...r.deps,...r.questions,...r.rag]));$('#ruleShown').textContent=rows.length+' de '+DATA.contrasts.length+' reglas';$('#ruleRows').innerHTML=rows.map(r=>'<tr><td class="rule"><span class="code">'+esc(r.id)+' · '+esc(r.scope)+'</span><b>'+esc(r.rule)+'</b>'+chips(r.questions)+'</td><td class="asis">'+esc(r.asis)+'</td><td class="tobe">'+esc(r.tobe)+'</td><td class="gap">'+esc(r.gap)+chips(r.deps)+'</td><td><span class="status '+slug(r.status)+'">'+esc(r.status)+'</span>'+chips(r.rag)+'</td></tr>').join('')||'<tr><td colspan="5"><div class="empty">No hay reglas con esos filtros.</div></td></tr>'}
  function renderQuestions(){const q=$('#qSearch').value,p=$('#qPriority').value,k=$('#qKind').value,order={P0:0,P1:1,Salida:2};const rows=DATA.questions.filter(x=>(!p||x.priority===p)&&(!k||x.kind===k)&&match(q,[x.id,x.mission,x.priority,x.kind,x.question,x.team,x.done,x.impact,x.example,...x.sources])).sort((a,b)=>order[a.priority]-order[b.priority]||a.id.localeCompare(b.id));$('#qShown').textContent=rows.length+' de '+DATA.questions.length+' dudas';$('#qRows').innerHTML=rows.map(x=>'<details class="qcard"><summary><div class="qtop"><span class="qid">'+esc(x.id)+'</span><span class="priority '+norm(x.priority)+'">'+esc(x.priority)+'</span><span class="chip">'+esc(x.kind)+'</span></div><h3>'+esc(x.question)+'</h3><div class="qmeta">'+esc(x.mission)+' · '+esc(x.team)+'</div></summary><div class="qbody"><div class="question-example"><h4>Ejemplo de escenario</h4><p>'+esc(x.example)+'</p></div><div><h4>Qué pedir para cerrar</h4><p>'+esc(x.done)+'</p></div><div><h4>Por qué cambia la estimación</h4><p>'+esc(x.impact)+'</p></div><div class="wide"><h4>Trazabilidad pública</h4>'+chips(x.sources)+'</div></div></details>').join('')||'<div class="empty wide">No hay dudas con esos filtros.</div>'}
  function renderEvidence(){const q=$('#eSearch').value,s=$('#eStatus').value,c=$('#eCategory').value;const labels={confirmado:'Confirmado',pendiente:'Pendiente',supuesto:'Supuesto',contradiccion:'Contradicción'};const rows=DATA.evidence.filter(x=>(!s||x.status===s)&&(!c||x.category===c)&&match(q,[x.id,x.title,x.status,x.category,x.scope,x.summary,x.next,...x.tags,...x.dependencies]));$('#eShown').textContent=rows.length+' de '+DATA.evidence.length+' fichas';$('#eRows').innerHTML=rows.map(x=>'<article class="evidence-row"><div><span class="code">'+esc(x.id)+'</span><h3>'+esc(x.title)+'</h3>'+chips([labels[x.status]||x.status,x.category])+'</div><div><p>'+esc(x.summary)+'</p>'+chips(x.dependencies)+'</div><div><p><b>Alcance:</b> '+esc(x.scope)+'</p><p class="next"><b>Siguiente paso:</b> '+esc(x.next||'Sin siguiente paso registrado.')+'</p></div></article>').join('')||'<div class="empty">No hay fichas con esos filtros.</div>'}
  function dependencyRows(){return deps.map(dep=>{const rules=DATA.contrasts.filter(r=>r.deps.includes(dep));return {dep,rules,states:uniq(rules.map(r=>r.status)),questions:uniq(rules.flatMap(r=>r.questions))}})}
  function renderDeps(){const q=$('#depSearch').value,s=$('#depState').value;const rows=dependencyRows().filter(x=>(!s||x.states.includes(s))&&match(q,[x.dep,...x.states,...x.questions,...x.rules.flatMap(r=>[r.id,r.rule,r.gap])]));$('#depShown').textContent=rows.length+' de '+deps.length+' dependencias';$('#depRows').innerHTML=rows.map(x=>'<article class="dep"><h3>'+esc(x.dep)+'</h3>'+chips(x.states)+'<ul>'+x.rules.map(r=>'<li><b>'+esc(r.id)+' · '+esc(r.rule)+'</b><br>'+esc(r.gap)+'</li>').join('')+'</ul>'+chips(x.questions)+'</article>').join('')||'<div class="empty">No hay dependencias con esos filtros.</div>'}
  $$('.tab').forEach(btn=>btn.addEventListener('click',()=>{$$('.tab').forEach(x=>x.setAttribute('aria-selected',String(x===btn)));$$('.panel').forEach(x=>x.hidden=x.id!==btn.dataset.panel);document.querySelector('.tabs').scrollIntoView({block:'start'})}));
  [['#ruleSearch','input',renderRules],['#ruleStatus','change',renderRules],['#ruleScope','change',renderRules],['#eSearch','input',renderEvidence],['#eStatus','change',renderEvidence],['#eCategory','change',renderEvidence],['#qSearch','input',renderQuestions],['#qPriority','change',renderQuestions],['#qKind','change',renderQuestions],['#depSearch','input',renderDeps],['#depState','change',renderDeps]].forEach(([id,event,fn])=>$(id).addEventListener(event,fn));
  renderRules();renderEvidence();renderQuestions();renderDeps();
  </script>
</body>
</html>'''


if __name__ == "__main__":
    build()
