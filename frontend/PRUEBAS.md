# Pruebas del frontend

Pruebas unitarias y de integración del frontend (React 19 + Vite 8): qué se
probó, el resultado esperado de cada prueba, la cobertura obtenida y los
hallazgos encontrados. Las pruebas del backend están documentadas en
[`../tests/PRUEBAS.md`](../tests/PRUEBAS.md).

## 1. Resumen

| Indicador | Valor |
|---|---|
| Archivos de prueba | 7 |
| Casos ejecutados | **111** |
| Resultado | **111 pasan**, 0 fallan, 0 `it.fails` |
| Cobertura de líneas (`src/`) | **100%** (202/202) |
| Cobertura de funciones | **100%** (68/68) |
| Cobertura de ramas | **84.87%** (101/119) |
| Cobertura antes de este trabajo | 0%; no había framework de pruebas |
| Hallazgos abiertos | 0 |
| Hallazgos corregidos | 7 (F1 a F7) |

### Cómo se trabajaron los hallazgos (`it.fails`)

Cada hallazgo se documentó primero con una prueba escrita con el
**comportamiento correcto** y marcada con `it.fails`: fallaba a propósito y
Vitest la contaba como "expected fail", así la suite seguía en verde. Se
verificó una por una que fallaran por el hallazgo y no por un error de la
prueba.

Al corregir cada hallazgo, su prueba pasó, se cambió `it.fails(` por `it(` y
quedó como prueba de regresión. Además, se volvió a correr la suite con el
código anterior para confirmar que esas pruebas detectan el problema (ver
"Pruebas que lo cubren" en cada hallazgo de la sección 6). Hoy no queda
ninguna `it.fails`. Para hallazgos nuevos se sigue el mismo procedimiento
(sección 7).

## 2. Cómo ejecutarlas

```bash
cd frontend
npm install
npm test               # vitest run: una corrida
npm run test:watch     # modo observación mientras se desarrolla
npm run coverage       # corrida con reporte de cobertura (carpeta coverage/)
```

**Herramientas** (`devDependencies`): `vitest` 5.1.2,
`@vitest/coverage-v8` 5.1.2, `jsdom` 29.1.1, `@testing-library/react`
16.3.3, `@testing-library/dom` 10.4.2, `@testing-library/jest-dom` 8.0.0 y
`@testing-library/user-event` 14.6.14.

- Se usa **jsdom 29** y no la 31 (la más reciente) porque la 31 exige Node ≥
  22.22.2. Con jsdom 29 funciona con Node 22.18, que es el del equipo.
- La configuración está en el bloque `test` de `vite.config.js`: entorno
  `jsdom`, archivo de setup `src/test/setup.js` y cobertura limitada a
  `src/`, sin contar las pruebas ni `main.jsx`.
- **Usuario por defecto:** `src/config.js` define `DEFAULT_USER_ID`, que vale `7` (el `user_id` de la colección Postman) y se puede cambiar con la variable `VITE_DEFAULT_USER_ID` (ver `.env.example`). Las pruebas lo importan en vez de repetir el número.
- El bloque `test` fija `env: { VITE_API_URL: "" }` para que las pruebas no dependan de un `.env` local: las rutas que revisan siempre son relativas (`/products`, `/cart/1`…).
- `src/test/setup.js` carga los matchers de jest-dom y, después de cada
  prueba, limpia el DOM, `sessionStorage`, los mocks y los `fetch` simulados.
- Durante la corrida aparece el aviso `Not implemented: navigation to another
  Document`. Viene de jsdom cuando `LoginPage` hace
  `window.location.href = "/"`, no es un fallo de la prueba.

## 3. Estrategia

| Tipo | Archivo | Cómo se aísla |
|---|---|---|
| Unitarias: cliente HTTP | `src/api/client.test.js` | `fetch` simulado con `vi.stubGlobal` |
| Unitarias: módulos de API | `src/api/api.test.js` | `fetch` simulado; se revisan URL, método, token y body |
| Unitarias: componentes | `src/components/components.test.jsx` | Render aislado con props y callbacks `vi.fn()` |
| Unitarias: contexto de sesión | `src/context/AuthContext.test.jsx` | `renderHook` con `AuthProvider` y backend falso |
| Unitarias: hooks | `src/hooks/hooks.test.jsx` | `vi.mock` de los módulos de `api/` |
| Configuración | `src/test/config.test.js` | Importa `vite.config.js` y revisa el proxy |
| **Integración** | `src/App.integration.test.jsx` | `App` completa (rutas → páginas → hooks → api → client) contra el **backend falso** |

**Backend falso** (`src/test/fakeBackend.js`): reemplaza `fetch` y responde
como el Flask del proyecto, con las mismas rutas, el token `abcd12345`, la
validación de `user_id` entero, el monto mínimo de $10, las transiciones de
estado (409) y los mismos mensajes de error. Expone `state` (carritos y
pedidos) para verificar efectos y `calls` (método, ruta y body) para revisar
lo que envió el frontend. Una ruta que no existe en el backend responde un
HTML 404, igual que haría el dev server de Vite.

Helpers: `installFakeBackend(seed)` instala el backend con datos iniciales y
`startSession({ userId })` simula una sesión iniciada. Datos del backend
falso: producto 1 *T-Shirt* $20.99 (men) y producto 5 *Socks* $7.99 (kids).

## 4. Cobertura por archivo

Todos los archivos de `src/` tienen 100% de sentencias, líneas y funciones.
La tabla muestra los que no llegan a 100% de ramas; el resto (`App.jsx`,
`config.js`, `api/*`, `components/*` y `context/*`) tienen 100% en las
cuatro métricas.

| Archivo | Líneas | Ramas | Sin cubrir y por qué |
|---|---|---|---|
| `pages/CatalogPage.jsx` | 100% | 87.5% | Mensaje por defecto del alert de error. |
| `pages/OrdersPage.jsx` | 100% | 75% | Rama de `useEffect` sin `userId` y el `alert` con mensaje por defecto. |
| `pages/CheckoutPage.jsx` | 100% | 90% | Mensaje de éxito por defecto (`\|\| "Pedido creado correctamente."`) cuando el backend no envía texto. |
| `pages/CartPage.jsx` | 100% | 91.7% | Mensaje por defecto del alert. |
| `pages/LoginPage.jsx` | 100% | 83% | Mensaje por defecto del error. |
| `hooks/useOrders.js` | 100% | 61% | Mensajes por defecto y la variante `data.order ?? data`. |
| `hooks/useCart.js` | 100% | 75% | Mensajes por defecto y la variante `data.cart ?? data`. |
| `hooks/useProducts.js` | 100% | 89% | La variante `data.products ?? []`. |

Las ramas sin cubrir son casi todas valores por defecto defensivos (`??` y
`||`) para respuestas que el backend actual nunca envía.

## 5. Catálogo de pruebas

### 5.1 `src/api/client.test.js`: `request()` (9)

| Prueba | Resultado esperado |
|---|---|
| hace GET por defecto, sin body y con Content-Type json | `fetch("/products", {method: "GET", headers: {Content-Type}, body: undefined})` |
| envía el token en Authorization solo cuando existe | headers con `Authorization: "abc"` |
| serializa el body a JSON | `body: '{"product_id":1}'` |
| devuelve el json de la respuesta cuando es exitosa | `{token: "abcd12345"}` |
| devuelve un objeto vacío si la respuesta exitosa no es json | `{}` |
| lanza ApiError con el mensaje y el status del backend | `ApiError` con `message: "Cart is empty"` y `status: 400` |
| usa "Error inesperado" si el error no trae mensaje json | `message: "Error inesperado"`, `status: 500` |
| **F3**: con VITE_API_URL llama directo a esa URL | con `VITE_API_URL=http://127.0.0.1:5000`, `fetch` recibe `http://127.0.0.1:5000/cart/7` |
| propaga el error de red tal cual | rechaza con "Failed to fetch" |

### 5.2 `src/api/api.test.js`: módulos de API (12)

| Prueba | Resultado esperado |
|---|---|
| `login` hace POST /auth con las credenciales y sin token | POST `/auth`, body con usuario y contraseña, sin `Authorization` |
| `list` hace GET /products con el token | GET `/products` con token |
| `listByCategory` codifica la categoría | `/products?category=kids%20%26%20co` |
| `getCart` hace GET /cart/&lt;userId&gt; | GET `/cart/1` |
| `addItem` hace POST /cart/items con el item | POST con `{user_id, product_id, quantity}` |
| `removeItem` hace DELETE /cart/items con el item | DELETE con `{user_id, product_id}` |
| `getTotal` codifica el pricing | `/cart/1/total?pricing=PERCENT10` y `pricing=A%20B` |
| `listPricing` hace GET /pricing | GET `/pricing` |
| `checkout` hace POST /orders con user_id y pricing | POST `/orders` con `{user_id, pricing}` |
| `listByUser` hace GET /orders?user_id=&lt;id&gt; | GET `/orders?user_id=7` |
| `getById` hace GET /orders/&lt;id&gt; | GET `/orders/3` |
| `changeStatus` hace PATCH /orders/&lt;id&gt; con la acción | PATCH con `{action: "pay"}` |

### 5.3 `src/components/components.test.jsx`: componentes (16 pruebas, 19 casos)

| Componente | Prueba | Resultado esperado |
|---|---|---|
| ProductCard | muestra nombre, categoría y precio | "T-Shirt", "men", "$20.99" |
| | llama a onAdd con el producto | `onAdd(producto)` |
| CartLine | muestra los datos de la línea | cantidad, precio unitario y total de la línea |
| | llama a onRemove con la línea | `onRemove(línea)` |
| | una línea no disponible se puede eliminar | `onRemove(línea no disponible)` |
| | **F6**: una línea no disponible lo indica y no muestra montos vacíos | heading "Producto no disponible", textos "ya no está en el catálogo" y "Cantidad: 2"; sin "$", categoría ni precios |
| | una línea sin el campo `available` se muestra normal | heading con el nombre del producto (compatibilidad con respuestas sin ese campo) |
| ErrorMessage | no renderiza nada sin mensaje | contenedor vacío |
| | muestra el mensaje como alerta | `role="alert"` con el texto |
| OrderActions | (×2) pending ofrece Pagar y Cancelar; shipped ofrece Entregar | botones exactos |
| | **F4**: paid ofrece ship y cancel, como permite el backend | botones exactos `["Enviar", "Cancelar"]` |
| | (×3) delivered, cancelled y un estado desconocido no ofrecen acciones | sin botones; "No hay acciones disponibles…" |
| | llama a onAction con la acción elegida | `onAction("cancel")` |
| PricingSelect | lista las opciones y marca la seleccionada | descripciones visibles y valor PERCENT10 |
| | llama a onChange con el código elegido | `onChange("PERCENT10")` |
| | sin opciones el select queda vacío | 0 opciones |

### 5.4 `src/context/AuthContext.test.jsx`: sesión (8)

| Prueba | Resultado esperado |
|---|---|
| sin sesión guardada no está autenticado | token y userId en `null`; `isAuthenticated` en false |
| recupera token y user_id desde sessionStorage | token, `userId "1"`; `isAuthenticated` en true |
| login correcto guarda el token en estado y en sessionStorage | token `abcd12345` en ambos |
| **F1**: login correcto asigna el usuario por defecto como userId | `userId` y `sessionStorage.user_id` iguales a `DEFAULT_USER_ID` ("7") |
| **F1**: una sesión con token pero sin user_id usa el usuario por defecto | `userId` igual a `DEFAULT_USER_ID` (sesiones iniciadas antes de la corrección) |
| si /auth devolviera user_id, el login usaría ese id | con `{token, user_id: 3}`: `userId` "3" en estado y en sessionStorage |
| login incorrecto lanza el error y no deja sesión | rechaza con 401 "unauthorized"; no hay token ni user_id |
| logout limpia token y user_id del estado y de sessionStorage | todo en `null` |

### 5.5 `src/hooks/hooks.test.jsx`: hooks (21 pruebas, 24 casos)

| Hook | Prueba | Resultado esperado |
|---|---|---|
| useProducts | sin categoría carga todos | llama a `list(token)` |
| | con categoría usa el filtro | llama a `listByCategory("kids", token)` |
| | acepta la respuesta envuelta en `{products}` | desempaqueta la lista |
| | marca loading mientras carga | `loading` en true durante la carga y false al terminar |
| | guarda el mensaje de error si falla | `error` con el texto del backend |
| | usa un mensaje por defecto si el error no trae texto | "No fue posible cargar los productos." |
| useCart | loadCart pide el carrito del usuario | `getCart("1", token)` y guarda el carrito |
| | loadCart guarda el error si falla | `error: "boom"`, `loading: false` |
| | addToCart desempaqueta `{cart}` | guarda `cart` |
| | addToCart deja propagar el error | rechaza con "user_id must be an integer" |
| | removeFromCart desempaqueta `{cart}` | guarda `cart` |
| | loadTotal guarda el desglose | `getTotal("1", "PERCENT10", token)` |
| | (×3) loadPricing normaliza la respuesta | arreglo, `{pricing: [...]}` o `{}` dan una lista |
| useOrders | createOrder guarda el pedido y devuelve la respuesta | `order` guardado y "Order created" |
| | createOrder guarda el error y lo vuelve a lanzar | `error: "Cart is empty"` y rechaza |
| | (×2) loadOrders normaliza la respuesta | arreglo o `{orders: [...]}` |
| | loadOrders guarda el error si falla | `error` con el mensaje |
| | loadOrder consulta un pedido por id | `getById(1, token)` |
| | loadOrder guarda el error si no existe | "Order not found" |
| | updateStatus guarda el pedido actualizado | `status: "paid"` |
| | updateStatus guarda el error y lo vuelve a lanzar | "Cannot ship an order in state pending" |

### 5.6 `src/test/config.test.js`: proxy de Vite (3 pruebas, 7 casos)

| Prueba | Resultado esperado |
|---|---|
| (×5) incluye /auth, /products, /categories, /favorites y /pricing | cada ruta está en `server.proxy` |
| **F3**: incluye /cart y /orders, que usan cartApi y ordersApi | `/cart` y `/orders` están en `server.proxy` |
| **F3**: cubre todas las rutas que llaman los módulos de api/ | lee el código de `src/api/*Api.js` y encuentra `/auth`, `/cart`, `/orders`, `/pricing` y `/products`; todas están en el proxy. Si mañana se agrega una ruta nueva a la API y no al proxy, esta prueba falla. |

### 5.7 `src/App.integration.test.jsx`: integración de la app completa (29 pruebas, 32 casos)

| Grupo | Prueba | Resultado esperado |
|---|---|---|
| Rutas y sesión | (×4) sin sesión, `/`, `/cart`, `/checkout` y `/orders` redirigen al login | heading "Tienda Online" y ruta `/login` |
| | con sesión muestra el menú y el catálogo | enlace "Carrito" y producto "T-Shirt" |
| | cerrar sesión limpia la sesión y vuelve al login | sin token y en la pantalla de login |
| Login | credenciales correctas: guarda el token y navega | token y `user_id` (`DEFAULT_USER_ID`) en sessionStorage; POST `/auth` con las credenciales |
| | credenciales incorrectas: muestra el error | alerta "unauthorized", sin token y el botón habilitado de nuevo |
| | los campos son obligatorios | Usuario y Contraseña con `required` |
| Catálogo | lista los productos del backend | "T-Shirt" y "Socks" |
| | token inválido: muestra el error | alerta "Unauthorized…" |
| | **F2**: agregar al carrito envía user_id y muestra la confirmación | alert "Producto agregado al carrito." y la línea `{user_id: 1, product_id: 1, quantity: 1}` en el backend |
| | si agregar falla muestra el error en un alert | alert "Failed to fetch" |
| Carrito | muestra las líneas del usuario | "T-Shirt" y "Total de la línea: $41.98" |
| | carrito vacío: lo indica | "Tu carrito está vacío." |
| | eliminar quita la línea en el backend y en pantalla | DELETE `/cart/items` con `{user_id: 1, product_id: 1}`; carrito vacío |
| | (defensivo) sin userId en el contexto avisa y no consulta | `CartPage` suelta con `userId: null`: aviso y ninguna llamada a `/cart` |
| | si eliminar falla muestra el error | alert "Product not in cart" |
| Checkout | carga las modalidades al pedirlas | sin opciones antes del clic; "Precio normal" después |
| | confirma el pedido con el pricing elegido | "Order created"; pedido PERCENT10 con (41.98, 4.2, 37.78); carrito vacío |
| | carrito vacío: muestra el error del backend | alerta "Cart is empty" |
| | (defensivo) sin userId en el contexto no llama al backend | `CheckoutPage` suelta con `userId: null`: aviso y ninguna llamada a `/orders` |
| | **F5**: el mensaje de pedido creado se muestra como estado, no como error | "Order created" con `role="status"` y ninguna alerta en pantalla |
| | **F5**: un error del backend se muestra una sola vez | alerta "Cart is empty" una sola vez y sin mensaje de estado |
| | **F5**: un nuevo intento borra el mensaje de éxito anterior | después del éxito, el 2.º intento (carrito vacío) muestra la alerta y quita el estado |
| Pedidos | lista los pedidos con estado, total y descuento | "Pedido #1", "Estado: pending", "Total: $41.98" |
| | recorre Pagar → Enviar → Entregar desde los botones | estados paid, shipped y delivered; sin acciones al final |
| | **F4**: cancelar un pedido pagado desde los botones | Pagar → "Estado: paid" → Cancelar → "Estado: cancelled"; el backend queda en cancelled |
| | cancelar un pedido pendiente | "Estado: cancelled" |
| | transición ya no válida: muestra el 409 | alert "Cannot pay an order in state cancelled" |
| Flujo completo | **F1**: tras iniciar sesión el carrito identifica al usuario por defecto | con solo el token en sesión, no aparece el aviso y se ve el carrito del usuario 7 |
| | **F1/F2**: un usuario puede comprar de punta a punta | login → agregar → checkout → "Pedido #1" en Mis pedidos, con `user_id` 7 |

Las pruebas con prefijo **F1** a **F6** son de regresión de los hallazgos de la sección 6.

## 6. Hallazgos

No quedan hallazgos abiertos. Resumen:

| # | Severidad | Hallazgo | Estado |
|---|---|---|---|
| F1 | Crítica | Después del login la app no conocía el `userId` | Corregido |
| F2 | Crítica | "Agregar al carrito" no enviaba `user_id` | Corregido |
| F3 | Alta | El proxy de Vite no incluía `/cart` ni `/orders` | Corregido |
| F4 | Baja | No se ofrecía cancelar un pedido pagado | Corregido |
| F5 | Baja | El mensaje de éxito del checkout se mostraba como error | Corregido |
| F6 | Baja | Una línea de carrito no disponible se mostraba incompleta | Corregido |
| F7 | Lint | 1 error y 3 warnings de ESLint | Corregido |

### F1. Después del login la app no conocía el `userId`. **Corregido**

| | |
|---|---|
| **Dónde** | `src/context/AuthContext.jsx` |
| **Síntoma** | Después de iniciar sesión, *Carrito* y *Mis pedidos* mostraban "No se ha podido identificar al usuario." y *Finalizar compra* no enviaba el pedido. |
| **Causa** | El backend `/auth` responde solo `{"token": ...}`. `AuthContext.login` guardaba el token pero nunca asignaba `userId`, y `sessionStorage.user_id` nunca se escribía. |
| **Decisión** | Como el backend tiene un único usuario de prueba (`student`), el frontend usa un **usuario por defecto configurable**. |
| **Ajuste realizado** | • Nuevo `src/config.js` con `DEFAULT_USER_ID = String(import.meta.env.VITE_DEFAULT_USER_ID ?? "7")`. Vale 7 para coincidir con la variable `user_id` de la colección Postman, así lo creado desde Postman también se ve en la interfaz. Se agregó `VITE_DEFAULT_USER_ID=7` a `.env.example`.<br>• `login` guarda el id en el estado y en `sessionStorage.user_id`, usando `data.user_id` si algún día `/auth` lo devuelve y `DEFAULT_USER_ID` si no.<br>• Al cargar la app, si hay token pero no `user_id` guardado (por ejemplo, una sesión iniciada antes de la corrección), se usa `DEFAULT_USER_ID`. Así una sesión con token siempre tiene usuario. |
| **Pruebas que lo cubren** | AuthContext: "F1: login correcto asigna el usuario por defecto…", "F1: una sesión con token pero sin user_id…" y "si /auth devolviera user_id…"; integración: login correcto (verifica `user_id`), "F1: tras iniciar sesión…" y "F1/F2: un usuario puede comprar de punta a punta". Con el código anterior fallan 6 de ellas. |
| **Nota** | Las validaciones "No se ha podido identificar al usuario." de las páginas quedan como defensa. Con sesión ya no se pueden alcanzar desde la app, así que se prueban renderizando la página con un contexto sin `userId` (pruebas "(defensivo)"). |

### F2. "Agregar al carrito" no enviaba `user_id`. **Corregido**

| | |
|---|---|
| **Dónde** | `src/pages/CatalogPage.jsx` |
| **Síntoma** | Al hacer clic en "Agregar al carrito" aparecía el alert "user_id must be an integer" y no se agregaba nada. |
| **Causa** | La página usaba `useCart(token, null)` y llamaba a `addToCart({product_id, quantity})` sin `user_id`, que el backend exige (400). |
| **Ajuste realizado** | La página toma `userId` de `useAuth()`, lo pasa a `useCart(token, userId)` y envía `user_id: Number(userId)` en el body, igual que `CartPage` y `CheckoutPage`. |
| **Pruebas que lo cubren** | Integración: "F2: agregar al carrito envía user_id y muestra la confirmación" y "F1/F2: un usuario puede comprar de punta a punta". Con el código anterior ambas fallan. |

### F3. El proxy de Vite no incluía `/cart` ni `/orders`. **Corregido**

| | |
|---|---|
| **Dónde** | `vite.config.js` (`server.proxy`) y `src/api/client.js` |
| **Síntoma** | Con `npm run dev`, las llamadas a `/cart/...` y `/orders...` no llegaban al Flask: las respondía el dev server de Vite con el `index.html`. |
| **Causa** | El proxy solo declaraba /auth, /products, /categories, /favorites y /pricing. Además, `BASE_URL` estaba fijo en `""` e ignoraba el `VITE_API_URL` que propone `.env.example` y que define `docs/diseno/DISENO.md`. |
| **Ajuste realizado** | • Se agregaron `'/cart'` y `'/orders'` a `server.proxy`.<br>• `client.js` usa `const BASE_URL = import.meta.env.VITE_API_URL \|\| ""`. Sin `.env`, las rutas son relativas y pasan por el proxy. Con `VITE_API_URL` (copiando `.env.example` a `.env`), se llama directo al Flask, como dice el diseño; el backend ya permite CORS desde `http://localhost:5173`.<br>• El bloque `test` de `vite.config.js` fija `VITE_API_URL: ""` para que un `.env` local no cambie el resultado de las pruebas. |
| **Pruebas que lo cubren** | config: "F3: incluye /cart y /orders…" y "F3: cubre todas las rutas que llaman los módulos de api/"; client: "F3: con VITE_API_URL llama directo a esa URL". Con el código anterior fallan las 3. |
| **Prueba de humo** | Con el Flask real (sobre una copia de `db.json`) y `vite` corriendo, a través de `http://localhost:5173`: `POST /cart/items` (201), `GET /cart/7`, `POST /orders` con PERCENT10 (201) y `GET /orders?user_id=7` (200, `application/json`). Todas las respuestas llegaron del Flask en JSON. |
| **Nota** | Si se usa `VITE_API_URL`, el frontend debe abrirse desde un origen que permita el CORS del backend. Por defecto son `http://localhost:5173` y `http://127.0.0.1:5173` (`CORS_ORIGINS` en `config.py`, ver CS7 en `../tests/PRUEBAS.md`). Con el proxy no aplica esta restricción. |

### F4. No se ofrecía cancelar un pedido pagado. **Corregido**

| | |
|---|---|
| **Dónde** | `src/components/OrderActions.jsx` |
| **Causa** | `actionsByStatus.paid` era `["ship"]`, pero el backend permite `paid → cancel` (`orders/states.py`, `PaidState`). |
| **Ajuste realizado** | `paid: ["ship", "cancel"]`, con un comentario que remite a `orders/states.py` para mantener las dos tablas alineadas. |
| **Pruebas que lo cubren** | OrderActions: "F4: en estado paid ofrece ship y cancel…"; integración: "F4: cancelar un pedido pagado desde los botones". Con el código anterior fallan las 2. |
| **Mejora sugerida (no aplicada)** | Que el backend exponga las acciones permitidas de cada pedido, para no duplicar la tabla de transiciones en el frontend. |

### F5. El mensaje de éxito del checkout se mostraba como error. **Corregido**

| | |
|---|---|
| **Dónde** | `src/pages/CheckoutPage.jsx` |
| **Síntoma** | "Order created" aparecía en rojo y con `role="alert"`. Cuando el checkout fallaba, el mismo error se mostraba dos veces: el de `useOrders` y el que la página copiaba en `message`. |
| **Causa** | Un único estado `message` guardaba el éxito y el error, y se pintaba con `<ErrorMessage>`. Además, el `catch` repetía el error que el hook ya había guardado. |
| **Ajuste realizado** | • El éxito y el error van en estados separados: `success` y `localError`.<br>• El éxito se pinta como `<p role="status">`.<br>• Los errores se pintan una sola vez con `<ErrorMessage message={localError \|\| error} />`: `localError` para la validación local (sin usuario) y `error` del hook para los errores del backend.<br>• El `catch` ya no duplica el mensaje.<br>• Cada intento limpia el éxito y el error anteriores. |
| **Pruebas que lo cubren** | Integración: "F5: el mensaje de pedido creado se muestra como estado…", "F5: un error del backend se muestra una sola vez" y "F5: un nuevo intento borra el mensaje de éxito anterior". Con el código anterior fallan las 3. |

### F6. Una línea de carrito no disponible se mostraba incompleta. **Corregido**

| | |
|---|---|
| **Dónde** | `src/components/CartLine.jsx` |
| **Síntoma** | Cuando el producto ya no existe, el backend envía `available: false` con nombre, categoría y precios en `null`. La línea se pintaba sin título y con "Precio unitario: $" y "Total de la línea: $" vacíos. |
| **Ajuste realizado** | Si `item.available === false`, se muestra el título "Producto no disponible", un texto que indica que ya no está en el catálogo, la cantidad y el botón Eliminar, sin montos. Al fusionar `main` (sección 8) se adoptó el texto y el diseño del equipo para esta vista. Se compara contra `false` explícito, así una línea sin el campo `available` se sigue mostrando normal. |
| **Pruebas que lo cubren** | CartLine: "F6: una línea no disponible lo indica y no muestra montos vacíos" (con el código anterior falla), "una línea no disponible se puede eliminar" y "una línea sin el campo available se muestra normal". |

### F7. Lint con errores. **Corregido**

| | |
|---|---|
| **Síntoma** | `npm run lint` reportaba 1 error y 3 warnings en código que ya existía. |
| **Error** | `react-refresh/only-export-components` en `src/context/AuthContext.jsx:49`: el archivo exportaba el componente `AuthProvider` y también el hook `useAuth`, lo que rompe el Fast Refresh de Vite (al editar el archivo se recarga la página completa en vez de solo el componente). |
| **Warnings** | `react-hooks/exhaustive-deps` en `CartPage.jsx:22`, `CatalogPage.jsx:15` y `OrdersPage.jsx:22`: los `useEffect` llamaban a `loadCart`, `loadProducts` y `loadOrders` sin declararlas como dependencias. Esas funciones se recreaban en cada render y capturaban el `token` y el `userId` de ese momento. |
| **Ajuste realizado** | • Nuevo archivo `src/context/useAuth.js` con `AuthContext` (`createContext`) y el hook `useAuth`. `AuthContext.jsx` ahora solo exporta el componente `AuthProvider` e importa el contexto desde `useAuth.js`.<br>• `App.jsx`, las 5 páginas y `AuthContext.test.jsx` importan `useAuth` desde `context/useAuth`. `main.jsx` sigue importando `AuthProvider` desde `context/AuthContext`.<br>• `loadProducts` (`useProducts`), `loadCart` (`useCart`) y `loadOrders` (`useOrders`) se envuelven en `useCallback`, con dependencias `[token]` o `[token, userId]`, y los `useEffect` las declaran: `[loadProducts]`, `[userId, loadCart]` y `[userId, loadOrders]`. Como las funciones son estables, el efecto solo se vuelve a ejecutar si cambia la sesión, igual que antes. |
| **Verificación** | `npm run lint` sin errores ni warnings; `npm test` con el mismo resultado que había en ese momento (95 pasan y 8 `it.fails`); `npm run build` compila. |

## 7. Cómo documentar y cerrar un hallazgo nuevo

1. Escribir una prueba con el comportamiento correcto, marcada con
   `it.fails`, y comprobar que falla por el hallazgo (correrla un momento
   como `it` y leer el motivo del fallo).
2. Documentar el hallazgo en la sección 6 como **Abierto**.
3. Corregir el código y correr `npm test`: la prueba `it.fails` saldrá en
   rojo ("Expect test to fail").
4. Cambiar `it.fails(` por `it(` y volver a correr; debe quedar en verde.
5. Volver a correr la prueba con el código anterior para confirmar que lo
   detecta.
6. Marcar el hallazgo como **Corregido** y anotar el ajuste realizado, igual
   que en `../tests/PRUEBAS.md`.

## 8. Actualización con `main` (diseño visual)

Al fusionar `origin/main` en `feature/testing` llegaron el diseño visual del
equipo (PR #7: un `.css` por página y componente) y su versión de la línea no
disponible del carrito (PR #5).

**Conflictos resueltos:**

| Archivo | Resolución |
|---|---|
| `src/pages/LoginPage.jsx` | Se conserva `useAuth` desde `context/useAuth` (F7) y se agrega el `import "./LoginPage.css"` del diseño. |
| `src/pages/CheckoutPage.jsx` | Se conserva la estructura del diseño (`checkout-card`) con los mensajes separados de F5: `<ErrorMessage message={localError \|\| error} />` y el éxito en `<p role="status">`. La versión de `main` partía del código anterior a F5: pintaba el éxito con `<ErrorMessage>` y repetía el error, así que tomarla tal cual habría reabierto F5. |
| `src/components/CartLine.jsx` | Se adopta la versión de `main` (diseño y texto del equipo). Cumple lo mismo que F6: título, cantidad, botón Eliminar y sin montos. |

**Pruebas ajustadas al nuevo marcado** (14 casos; solo cambian los textos que se buscan, no lo que se verifica):

- Los botones de `OrderActions` muestran etiquetas en español: Pagar, Cancelar, Enviar y Entregar. La acción que se envía al backend sigue siendo `pay`, `cancel`, `ship` y `deliver`.
- El título del login es "Tienda Online".
- `ProductCard` muestra la categoría sola ("men") y el precio con dos decimales ("$20.99").
- La línea no disponible ya no muestra el id del producto: se verifica el texto "ya no está en el catálogo" y la cantidad.

**Resultado:** 111 pruebas pasan, lint sin errores, build correcto y
cobertura de 100% en líneas y 84.87% en ramas.
