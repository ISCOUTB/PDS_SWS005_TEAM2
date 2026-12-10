# Guion del video — Proyecto de software, fase 2

**Módulo:** Carrito y Pedidos de la Tienda API
**Duración objetivo:** 13 minutos (ajustable: cada bloque indica qué recortar si hay que acortar)
**Integrantes y rol en el video**

| Integrante | Rol en el proyecto | Bloques que presenta |
|---|---|---|
| Luis Herrera | Diseño, revisión de código, CI y despliegue | 1, 2, 5B, 7 |
| Santiago (santidev21) | Backend | 3 |
| Leisman Santiago | Frontend | 4, 6 |
| Julio César Torres | Testing y calidad | 5A |

> Los textos entre comillas son la narración sugerida. No hay que leerlos literalmente: sirven para no olvidar ninguna idea. Cada bloque indica qué se ve en pantalla.

## Resumen de bloques

| # | Bloque | Presenta | Tiempo | Acumulado |
|---|---|---|---|---|
| 1 | Introducción | Luis | 1:00 | 1:00 |
| 2 | Contexto y arquitectura | Luis | 1:30 | 2:30 |
| 3 | Patrones de diseño del backend | Santiago | 3:30 | 6:00 |
| 4 | Patrones del frontend | Leisman | 1:15 | 7:15 |
| 5 | Mejoras al código y por qué | Julio y Luis | 2:30 | 9:45 |
| 6 | Demostración en vivo | Leisman | 2:30 | 12:15 |
| 7 | Cierre y aprendizajes | Luis (con todos) | 0:45 | 13:00 |

---

## Bloque 1 — Introducción (Luis, 1:00)

**En pantalla:** diapositiva de portada (nombre del curso, equipo, módulo) → foto o cámara de los integrantes → página del repositorio en GitHub.

> "Hola, somos el equipo 2 del curso de Patrones de Diseño de Software: Santiago, Leisman, Julio y Luis. En la fase anterior refactorizamos la API de una tienda en línea aplicando patrones de diseño. En esta fase le agregamos un módulo nuevo: **carrito de compras y pedidos**."

> "La tienda permitía ver productos y marcar favoritos, pero no se podía comprar. Nuestro módulo agrega el flujo completo: agregar productos al carrito, calcular el total con promociones, confirmar el pedido y seguirlo por sus estados hasta la entrega."

> "En este video les mostramos qué patrones elegimos y por qué, qué mejoras le hicimos al código y una demostración del sistema desplegado."

**Si hay que recortar:** quitar la foto del equipo.

---

## Bloque 2 — Contexto y arquitectura (Luis, 1:30)

**En pantalla:** `docs/diseno/diagramas/01-componentes.png` → tabla de objetivos de diseño (DISENO.md §2).

> "La API ya tenía una arquitectura por capas: los **endpoints** solo traducen HTTP, los **services** tienen las reglas de negocio, los **repositories** acceden a los datos y `JsonStore` es la base de datos sobre un archivo JSON."

> "El módulo nuevo respeta esas mismas capas. Agrega `CartService` y `OrderService`, sus repositorios, y cuatro paquetes nuevos: `pricing`, `checkout`, `orders` y `events`. Todo se conecta en un solo lugar, `create_app()`, con inyección de dependencias."

> "Partimos de un objetivo de diseño concreto, que es el del resultado de aprendizaje: que el módulo sea **reutilizable y fácil de extender**. Por ejemplo: agregar una promoción nueva, o una regla de validación nueva, sin modificar el código que ya funciona."

> "También reutilizamos los patrones que ya existían en la API: Singleton en `JsonStore`, Repository con Template Method, Factory Method para crear entidades, Facade en los services y Decorator para la autenticación. No los repetimos: los extendimos."

**Material:** diagrama de componentes; opcional, la estructura de carpetas en el editor.

---

## Bloque 3 — Patrones de diseño del backend (Santiago, 3:30)

Para cada patrón: el problema, por qué este patrón y no otra solución, y el código. Unos 50 segundos por patrón.

**En pantalla:** `02-clases.png` al inicio; luego el código de cada patrón en el editor.

### 3.1 Strategy — políticas de precio

**En pantalla:** `pricing/strategies.py` (clase `PricingStrategy` y las concretas) y `pricing/registry.py`.

> "El total del carrito depende de la promoción: precio regular, 10% de descuento, 3x2 por volumen o 20% en productos de niños. La solución fácil era un `if/elif` en el service, pero cada promoción nueva nos obligaba a modificar y volver a probar el service."

> "Usamos **Strategy**: cada promoción es una clase que implementa `calculate()`, y un registro las encuentra por su código. Agregar una promoción es crear una clase y registrarla; el service no cambia. Además, el endpoint `/pricing` le entrega al frontend la lista de promociones, así que el frontend tampoco cambia."

### 3.2 Chain of Responsibility — validación del checkout

**En pantalla:** `checkout/validators.py` y el armado de la cadena en `app.py`.

> "Antes de crear un pedido hay que validar varias cosas: que el carrito no esté vacío, que los productos existan, que las cantidades sean válidas y que se alcance el monto mínimo de compra."

> "Con **Chain of Responsibility** cada regla es un eslabón independiente. La cadena se arma en `create_app()`: `CartNotEmpty`, luego `ProductsExist`, luego `ValidQuantities` y por último `MinimumAmount`. Las reglas más baratas van primero, y la cadena se detiene en el primer error. Agregar o reordenar una regla no toca el service."

### 3.3 State — ciclo de vida del pedido

**En pantalla:** `05-estados-pedido.png` y `orders/states.py`.

> "Un pedido pasa por estados: pendiente, pagado, enviado, entregado o cancelado. No todas las transiciones son válidas: por ejemplo, no se puede cancelar un pedido ya enviado."

> "Con **State** cada estado es una clase que sabe qué acciones acepta. Si la transición no es válida, responde 409 Conflict. Así la regla vive en un solo lugar y no regada en `if` por todo el código."

### 3.4 Observer — reacciones al pedido

**En pantalla:** `events/order_events.py` (`OrderLogger`, `FavoritesCleaner`, `NotificationMock`).

> "Cuando se crea un pedido pasan cosas secundarias: se registra en el log, se quitan de favoritos los productos comprados y se envía una notificación."

> "Con **Observer** el checkout solo publica el evento 'pedido creado', y cada observador reacciona por su cuenta. Agregar una reacción nueva no modifica el checkout. Y si un observador falla, la compra no se pierde."

> "Un dato interesante: en la reflexión de la fase anterior escribimos que no usábamos Observer ni Chain of Responsibility porque no había eventos ni validaciones largas. Este módulo introdujo justamente esas dos condiciones, y por eso ahora sí se justificaban."

**Si hay que recortar:** quitar el dato de la reflexión anterior.

---

## Bloque 4 — Patrones del frontend (Leisman, 1:15)

**En pantalla:** `07-frontend.png` → `frontend/src/api/client.js` → `frontend/src/domain/orderStates.js`.

> "El frontend está hecho en React con Vite y también aplica patrones."

> "Un **Facade** en `api/client.js`: es el único lugar que hace `fetch`. Los componentes nunca conocen el token ni las URLs; si la API cambia, se ajusta solo esa capa."

> "**Custom hooks** y **Container/Presentational**: `useCart`, `useOrders` y `useProducts` manejan la carga y los errores, las páginas orquestan y los componentes solo muestran datos."

> "Y un **espejo del State del backend**: `orderStates.js` tiene la misma tabla de transiciones, así la pantalla de pedidos solo muestra los botones válidos para cada estado."

---

## Bloque 5 — Mejoras al código y por qué (2:30)

### 5A — Pruebas y calidad (Julio, 1:30)

**En pantalla:** resumen de `tests/PRUEBAS.md` y `frontend/PRUEBAS.md` → terminal con `pytest` y `npm test` en verde → `Informe Consolidado de Pruebas_ Backend y Frontend.pdf`.

> "Para asegurar que el módulo funciona, escribimos **280 pruebas en el backend, con 99% de cobertura**, y **111 en el frontend**. Hay pruebas unitarias de cada patrón y pruebas de integración del flujo completo: login, carrito, total, checkout, pagar, enviar y entregar."

> "Las pruebas encontraron problemas reales, que corregimos. Algunos ejemplos:"
> - "**Montos con `Decimal`**: los descuentos podían quedar un centavo por debajo por el error de redondeo de los `float`. Pasamos los cálculos a `Decimal` con redondeo comercial."
> - "**Concurrencia**: dos peticiones simultáneas podían pisarse al escribir el JSON. Agregamos un candado para que las escrituras vayan de a una."
> - "**Seguridad**: el modo debug venía encendido por defecto, lo que permitía ejecutar código desde el navegador. Ahora está apagado."
> - "En el frontend, después del login la app no conocía el usuario, y 'Agregar al carrito' no enviaba el `user_id`. Las dos cosas quedaron corregidas y con pruebas."

> "En total corregimos 9 code smells en el backend, 3 hallazgos de pruebas en el backend y 7 en el frontend. Cada uno está documentado con su prueba."

### 5B — Revisión de código, CI y despliegue (Luis, 1:00)

**En pantalla:** PR #4 en GitHub con la revisión "Request changes" → pestaña **Actions** con el workflow en verde → `docs/DESPLIEGUE.md`.

> "Trabajamos con ramas y pull requests revisados por otro integrante. Por ejemplo, en la revisión del backend encontramos que la app no arrancaba en una instalación nueva porque faltaba una dependencia, y que un doble clic en 'Confirmar compra' podía crear pedidos duplicados. Pedimos los cambios, se corrigieron y se volvieron a verificar antes de mergear."

> "Agregamos **integración continua con GitHub Actions**: cada pull request corre automáticamente las pruebas del backend y del frontend. Y **desplegamos** el proyecto: la API en Render y el frontend en Vercel."

---

## Bloque 6 — Demostración en vivo (Leisman, 2:30)

**Antes de grabar:** abrir https://tienda-api-zla6.onrender.com un par de minutos antes para que Render no esté dormido. Tener el carrito vacío.

**En pantalla:** https://pds-sws-005-team-2.vercel.app

| Paso | Acción | Qué decir |
|---|---|---|
| 1 | Login con `student` / `desingp` | "La aplicación está desplegada. Iniciamos sesión." |
| 2 | Catálogo: agregar 3 unidades de un mismo producto y uno de la categoría *kids* | "Agregamos productos al carrito." |
| 3 | Carrito: cambiar el **Tipo de precio** entre REGULAR, 10%, 3x2 y KIDS20 | "Aquí se ve **Strategy** en acción: el mismo carrito con distintas promociones, y el total cambia." |
| 4 | Confirmar pedido | "Al confirmar, la **cadena de validaciones** revisa el carrito y se crea el pedido. El carrito queda vacío." |
| 5 | Intentar confirmar con el carrito vacío (o con menos de $10) | "Si una regla falla, la cadena se detiene y muestra el error." |
| 6 | Mis pedidos: **Pagar** → **Enviar** → **Entregar** | "Con **State**, cada estado muestra solo las acciones válidas. Un pedido enviado ya no ofrece cancelar." |
| 7 | (Opcional) Mostrar el log de Render con el evento del pedido | "Y el **Observer** registró el pedido en el log." |

**Si hay que recortar:** quitar los pasos 5 y 7.

---

## Bloque 7 — Cierre y aprendizajes (Luis, 0:45; cada integrante puede decir una frase)

**En pantalla:** diapositiva final con el enlace al repositorio, la URL de la demo y los nombres.

> "Como conclusión: los patrones nos sirvieron porque cada uno resolvía un problema concreto del módulo, no por usarlos por usarlos. Gracias a eso, agregar una promoción, una validación o una reacción nueva no obliga a tocar el código que ya funciona."

> "Lo que nos llevamos: las pruebas encontraron errores que no veíamos, y la revisión entre compañeros evitó que entraran problemas a la rama principal."

Sugerencia: cada integrante dice en una frase qué aprendió o qué haría distinto (sirve también para el paso 5 de la actividad, la reflexión).

> "Gracias por vernos. Los enlaces al repositorio y a la demo están en la descripción."

---

## Material visual necesario

| Material | Dónde está | Bloque |
|---|---|---|
| Diapositiva de portada y de cierre | Por crear (PowerPoint o Canva) | 1, 7 |
| Diagrama de componentes | `docs/diseno/diagramas/01-componentes.png` | 2 |
| Diagrama de clases | `docs/diseno/diagramas/02-clases.png` | 3 |
| Diagrama de estados del pedido | `docs/diseno/diagramas/05-estados-pedido.png` | 3 |
| Secuencia del checkout (opcional) | `docs/diseno/diagramas/04-secuencia-checkout.png` | 3 |
| Diagrama del frontend | `docs/diseno/diagramas/07-frontend.png` | 4 |
| Código de cada patrón | `pricing/`, `checkout/`, `orders/`, `events/`, `frontend/src/api/`, `frontend/src/domain/` | 3, 4 |
| Resultados de pruebas | Terminal con `pytest` y `npm test`; `tests/PRUEBAS.md`; `frontend/PRUEBAS.md`; informe en PDF | 5A |
| PR #4 con la revisión | https://github.com/ISCOUTB/PDS_SWS005_TEAM2/pull/4 | 5B |
| GitHub Actions en verde | Pestaña **Actions** del repositorio | 5B |
| Demo desplegada | https://pds-sws-005-team-2.vercel.app | 6 |

## Recomendaciones de grabación

- Grabar cada bloque por separado (OBS o Loom) y unirlos en la edición. Así un error no obliga a repetir todo.
- Resolución de pantalla 1920×1080 y zoom del editor al 150%, para que el código se lea en el video.
- Cerrar notificaciones y pestañas que no se usen.
- En la edición: diapositivas entre bloques con el nombre del patrón, subtítulos y cortes de silencios.
- Descripción del video en YouTube: enlace al repositorio, URL de la demo y nombres de los integrantes.
