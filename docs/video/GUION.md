# Guion del video — Proyecto de software, fase 2

**Módulo:** Carrito y Pedidos de la Tienda API
**Duración objetivo:** 6 minutos 30 segundos (rango pedido: 5 a 7 minutos)

| Integrante | Rol en el proyecto | Bloques que presenta |
|---|---|---|
| Luis Herrera | Diseño, revisión de código, CI y despliegue | 1, 2, 5B |
| Santiago (santidev21) | Backend | 3, 7 |
| Leisman Santiago | Frontend | 4, 6 |
| Julio César Torres | Testing y calidad | 5A |

> Los textos entre comillas son la narración sugerida; no hay que leerlos literalmente. A ritmo normal se dicen unas 140 palabras por minuto: si un bloque se pasa de tiempo, recortar narración, no acelerar.

## Resumen de bloques

| # | Bloque | Presenta | Tiempo | Acumulado |
|---|---|---|---|---|
| 1 | Introducción | Luis | 0:30 | 0:30 |
| 2 | Arquitectura del módulo | Luis | 0:45 | 1:15 |
| 3 | Patrones de diseño del backend | Santiago | 2:00 | 3:15 |
| 4 | Patrones del frontend | Leisman | 0:30 | 3:45 |
| 5 | Mejoras al código y por qué | Julio y Luis | 1:15 | 5:00 |
| 6 | Demostración en vivo | Leisman | 1:15 | 6:15 |
| 7 | Cierre | Santiago | 0:15 | 6:30 |

## Diapositivas por integrante

Presentación: https://claude.ai/artifact/Q2eVQcAwKvo6yvMLjhpjk5 (cada diapositiva tiene notas del orador con la narración). Copias exportadas: `docs/video/presentacion.pdf` y `docs/video/presentacion.html` (para presentar sin internet). Enunciado y checklist de entrega: [ACTIVIDAD.md](ACTIVIDAD.md).

| Diapositiva | Contenido | Bloque | Presenta |
|---|---|---|---|
| 1 | Portada | 1 | Luis |
| 2 | El problema: carrito → total → pedido → seguimiento | 1 | Luis |
| 3 | Arquitectura por capas | 2 | Luis |
| 4 | Objetivo de diseño: necesidad → patrón | 2 | Luis |
| 5 | Strategy | 3 | Santiago |
| 6 | Chain of Responsibility | 3 | Santiago |
| 7 | State | 3 | Santiago |
| 8 | Observer | 3 | Santiago |
| 9 | Patrones del frontend | 4 | Leisman |
| 10 | Pruebas: 280 · 99% · 111 · 19 | 5A | Julio |
| 11 | Tabla de mejoras | 5A | Julio |
| 12 | Revisión, CI y despliegue | 5B | Luis |
| 13 | Demo en vivo | 6 | Leisman |
| 14 | Cierre y equipo | 7 | Santiago |

| Integrante | Diapositivas | Tiempo aproximado |
|---|---|---|
| Luis | 1–4 y 12 | 1:45 |
| Santiago | 5–8 y 14 | 2:15 |
| Leisman | 9 y 13 | 1:45 |
| Julio | 10–11 | 0:45 |

**Si hay que llegar a 5 minutos:** quitar el bloque 4 (el espejo del State se ve igual en la demo) y acortar la demo a los pasos 1, 3 y 5.

---

## Bloque 1 — Introducción (Luis, 0:30)

**En pantalla:** diapositiva de portada (curso, equipo, módulo).

> "Hola, somos el equipo 2: Santiago, Leisman, Julio y Luis. Nuestra tienda en línea permitía ver productos y marcar favoritos, pero no comprar. En esta fase agregamos el módulo de **carrito y pedidos**: agregar productos, calcular el total con promociones, confirmar el pedido y seguirlo hasta la entrega. Les mostramos los patrones que usamos, las mejoras al código y una demo."

---

## Bloque 2 — Arquitectura del módulo (Luis, 0:45)

**En pantalla:** `docs/diseno/diagramas/01-componentes.png`.

> "El módulo respeta la arquitectura por capas que ya tenía la API: endpoints, services, repositories y `JsonStore` sobre un archivo JSON. Agrega `CartService`, `OrderService` y cuatro paquetes: `pricing`, `checkout`, `orders` y `events`, conectados en `create_app()` con inyección de dependencias."

> "Nuestro objetivo de diseño fue la **extensibilidad**: poder agregar una promoción, una validación o una reacción nueva sin modificar el código que ya funciona. Y reutilizamos los patrones existentes, como Singleton, Repository y Factory Method, en lugar de repetirlos."

---

## Bloque 3 — Patrones de diseño del backend (Santiago, 2:00)

Unos 30 segundos por patrón: problema, por qué este patrón, código.

**En pantalla:** el archivo de cada patrón en el editor (zoom al 150%).

**Strategy** — `pricing/strategies.py`
> "El total depende de la promoción: regular, 10%, 3x2 o 20% en productos de niños. En vez de un `if/elif` que había que modificar con cada promoción, cada una es una clase con su `calculate()`, y un registro las busca por código. Una promoción nueva es una clase nueva; el service no cambia."

**Chain of Responsibility** — `checkout/validators.py` y el armado en `app.py`
> "Antes de crear un pedido validamos que el carrito no esté vacío, que los productos existan, que las cantidades sean válidas y que se alcance el monto mínimo. Cada regla es un eslabón; la cadena se arma en `create_app()` y se detiene en el primer error. Agregar o reordenar reglas no toca el service."

**State** — `docs/diseno/diagramas/05-estados-pedido.png` y `orders/states.py`
> "El pedido pasa por pendiente, pagado, enviado, entregado o cancelado, y no todas las transiciones son válidas: un pedido enviado no se puede cancelar. Cada estado es una clase que sabe qué acciones acepta; si no es válida, responde 409. La regla vive en un solo lugar."

**Observer** — `events/order_events.py`
> "Al crear un pedido se registra en el log, se quitan de favoritos los productos comprados y se envía una notificación. El checkout solo publica el evento y cada observador reacciona por su cuenta. Si uno falla, la compra no se pierde."

---

## Bloque 4 — Patrones del frontend (Leisman, 0:30)

**En pantalla:** `frontend/src/api/client.js` → `frontend/src/domain/orderStates.js`.

> "El frontend en React también aplica patrones: un **Facade** en `client.js`, el único lugar que habla con la API; **custom hooks** que separan la lógica de la vista; y un **espejo del State** del backend, para que cada pedido muestre solo los botones válidos."

---

## Bloque 5 — Mejoras al código y por qué (1:15)

### 5A — Pruebas y calidad (Julio, 0:45)

**En pantalla:** terminal con `pytest` y `npm test` en verde → informe consolidado de pruebas (PDF).

> "Escribimos **280 pruebas en el backend, con 99% de cobertura, y 111 en el frontend**, unitarias y de integración. Las pruebas encontraron errores reales que corregimos: descuentos que quedaban un centavo abajo por usar `float`, que pasamos a `Decimal`; escrituras simultáneas que podían pisarse en el JSON, que resolvimos con un candado; y el modo debug encendido por defecto, un riesgo de seguridad. En total corregimos 9 code smells y 10 hallazgos, cada uno con su prueba."

### 5B — Revisión, CI y despliegue (Luis, 0:30)

**En pantalla:** PR #4 con "Request changes" → pestaña **Actions** en verde.

> "Trabajamos con pull requests revisados por otro integrante. En la revisión del backend detectamos, por ejemplo, que un doble clic podía duplicar pedidos, y se corrigió antes de mergear. Además, GitHub Actions corre todas las pruebas en cada pull request, y el proyecto está desplegado en Render y Vercel."

---

## Bloque 6 — Demostración en vivo (Leisman, 1:15)

**Antes de grabar:** abrir https://tienda-api-zla6.onrender.com un par de minutos antes para que Render no esté dormido. Dejar el carrito vacío.

**En pantalla:** https://pds-sws-005-team-2.vercel.app

| Paso | Acción | Qué decir |
|---|---|---|
| 1 | Login con `student` / `desingp` y agregar 3 unidades de un producto | "Iniciamos sesión y agregamos productos." |
| 2 | Carrito: cambiar el **Tipo de precio** entre REGULAR y VOLUME3X2 | "Esto es **Strategy**: con 3x2 el total baja." |
| 3 | Confirmar pedido | "La **cadena de validaciones** aprueba el carrito y se crea el pedido." |
| 4 | Mis pedidos: **Pagar** → **Enviar** | "Con **State**, un pedido enviado ya no ofrece cancelar." |
| 5 | **Entregar** | "Y llega a su estado final." |

---

## Bloque 7 — Cierre (Santiago, 0:15)

**En pantalla:** diapositiva final con el enlace al repositorio, la URL de la demo y los nombres.

> "Cada patrón resolvió un problema concreto del módulo, y por eso extenderlo no obliga a tocar lo que ya funciona. Los enlaces están en la descripción. ¡Gracias!"

---

## Material visual necesario

| Material | Dónde está | Bloque |
|---|---|---|
| Diapositivas de portada y de cierre | Por crear (PowerPoint o Canva) | 1, 7 |
| Diagrama de componentes | `docs/diseno/diagramas/01-componentes.png` | 2 |
| Diagrama de estados del pedido | `docs/diseno/diagramas/05-estados-pedido.png` | 3 |
| Código de cada patrón | `pricing/`, `checkout/`, `orders/`, `events/`, `frontend/src/api/`, `frontend/src/domain/` | 3, 4 |
| Pruebas en verde | Terminal con `pytest` y `npm test`; informe consolidado en PDF | 5A |
| PR #4 con la revisión | https://github.com/ISCOUTB/PDS_SWS005_TEAM2/pull/4 | 5B |
| GitHub Actions en verde | Pestaña **Actions** del repositorio | 5B |
| Demo desplegada | https://pds-sws-005-team-2.vercel.app | 6 |

## Recomendaciones de grabación

- Grabar cada bloque por separado (OBS o Loom) y unirlos en la edición; cronometrar cada uno.
- Resolución 1920×1080 y zoom del editor al 150%, para que el código se lea.
- Cerrar notificaciones y pestañas que no se usen.
- En la edición: un título breve con el nombre de cada patrón, subtítulos y cortes de silencios.
- Descripción del video en YouTube: enlace al repositorio, URL de la demo y nombres de los integrantes.
