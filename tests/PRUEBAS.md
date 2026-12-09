# Pruebas del backend

> La documentación de las pruebas del frontend está en
> [`frontend/PRUEBAS.md`](../frontend/PRUEBAS.md).

Documento de las pruebas unitarias y de integración del backend (Flask): qué
se probó, el resultado esperado de cada prueba, la cobertura obtenida y los
hallazgos encontrados con su corrección.

## 1. Resumen

| Indicador | Valor |
|---|---|
| Pruebas ejecutadas | **280** (177 funciones; varias parametrizadas) |
| Resultado | **280 pasan**, 0 fallan, 0 xfail, 0 omitidas |
| Cobertura del código de la app (sin contar `tests/`) | **99%** (856 sentencias, 9 sin cubrir) |
| Cobertura antes de este trabajo | ~74% (35 pruebas) |
| Hallazgos corregidos | 3 (H1, H2 y H3) |
| Hallazgos abiertos | 0 |
| Code smells corregidos (barrido de buenas prácticas, sección 8) | 9 (CS1 a CS9) |

Las pruebas nunca tocan el `db.json` real. Se verificó con su hash MD5 antes y
después de cada corrida.

## 2. Cómo ejecutarlas

```bash
python -m venv venv
source venv/bin/activate          # en Windows: venv\Scripts\activate
pip install -r requirements.txt

pytest -v                                         # todas las pruebas
pytest tests/test_orders_api.py -v                # un archivo
pytest --cov=. --cov-report=term-missing          # con cobertura
coverage report --omit="tests/*"                  # cobertura solo del código de la app
```

Para levantar el servidor (ver CS4, CS7 y CS8):

```bash
python app.py                     # debug apagado por defecto
FLASK_DEBUG=1 python app.py       # debug y recarga automática, solo en desarrollo
flask --app app run               # alternativa con el CLI de Flask
```

## 3. Estrategia

| Tipo | Archivos | Cómo se aísla |
|---|---|---|
| **Unitarias** | `test_pricing.py`, `test_order_states.py`, `test_checkout_validators.py`, `test_order_events.py`, `test_services.py` | Sin Flask ni json. Se usan dobles en memoria: repositorios falsos, loggers falsos, observadores "grabadores" y un validador "espía". |
| **Code smells** | `test_code_smells.py` | Mezcla: unitarias de `JsonStore` y de `services/validation.py` sobre un archivo temporal, e integración HTTP con la fixture `client`. Las de concurrencia lanzan hilos contra el mismo `test_client`. |
| **Integración (HTTP)** | `test_cart_api.py`, `test_orders_api.py`, `test_auth.py`, `test_categories.py`, `test_favorites.py`, `test_products.py` | Recorren toda la pila: endpoint → service → validadores / strategy / eventos → repositorio → `JsonStore`. Usan la fixture `client` de `conftest.py`, que copia `db.json` a un directorio temporal, hace `chdir` ahí y reinicia el singleton `JsonStore`. |

Fixtures relevantes:

- `client` (`conftest.py`): app nueva por prueba, sobre una copia temporal de `db.json`.
- `auth_headers` (`conftest.py`): header `Authorization` con el token válido.
- `login(client)` (`conftest.py`): hace `POST /auth` y devuelve el token real.
- `client_con_producto_borrado` (`test_cart_api.py` y `test_orders_api.py`): carrito con un producto (id 999) que ya no existe en el catálogo.

Datos de `db.json` usados en los cálculos: producto 1 *T-Shirt* $20.99
(men) y producto 5 *Socks* $7.99 (kids). El monto mínimo de checkout es $10 y
el máximo por producto en el carrito es 10 unidades.

## 4. Cobertura por módulo

| Módulo | Cobertura | Líneas sin cubrir |
|---|---|---|
| `authentication.py` | 100% | |
| `checkout/validators.py` | 100% | |
| `endpoints/cart.py`, `orders.py`, `categories.py`, `favorites.py`, `products.py` | 100% | |
| `events/order_events.py` | 100% | |
| `factory.py`, `models.py`, `config.py` | 100% | |
| `orders/states.py` | 100% | |
| `pricing/registry.py`, `pricing/strategies.py` | 100% | |
| `repositories/base.py`, `categories.py`, `favorites.py`, `orders.py`, `products.py` | 100% | |
| `services/cart.py`, `services/orders.py`, `services/favorites.py`, `services/exceptions.py` | 100% | |
| `services/products.py`, `services/validation.py` | 100% | |
| `app.py` | 97% | Bloque `__main__` y el log de errores de negocio (`got_request_exception`) |
| `utils/json_store.py` | 94% | Arranque cuando no existe el archivo json |
| `endpoints/auth.py` | 94% | Login con body pero sin usuario o contraseña |
| `repositories/cart.py` | 95% | Red de seguridad de cantidad ≤ 0 (el service ya lo impide antes) |
| `services/categories.py` | 96% | Categoría no encontrada por id |

## 5. Catálogo de pruebas

Convención de resultados: **401** sin token o token inválido, **400** dato
inválido o regla de negocio incumplida, **404** recurso inexistente, **409**
transición de estado no permitida.

### 5.1 `test_pricing.py`: políticas de precio (Strategy) y registro (unitarias, 32)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_regular_no_aplica_descuento` | REGULAR con 2 líneas | subtotal = total = 56.5, descuento 0 |
| `test_regular_con_carrito_vacio_da_cero` | Carrito sin líneas | subtotal y total en 0 |
| `test_subtotal_redondea_a_dos_decimales` | 0.1 × 3 | 0.3 (sin residuo de float) |
| `test_porcentaje_descuenta_sobre_todo_el_carrito` | 10% sobre $100 | descuento 10, total 90 |
| `test_porcentaje_redondea_descuento_y_total` | 10% de 33.33 | descuento 3.33, total 30.0 |
| `test_porcentaje_genera_su_descripcion` | Texto para el frontend | "15% de descuento en todo el carrito" |
| `test_volumen_3x2_regala_una_unidad_por_grupo_completo` (×6) | 3x2 con cantidades 1, 2, 3, 5, 6 y 7 | 0, 0, 1, 1, 2 y 2 unidades gratis |
| `test_volumen_no_suma_unidades_de_productos_distintos` | 2 de un producto + 1 de otro | sin descuento |
| `test_volumen_regala_la_unidad_al_precio_de_cada_linea` | 3 × $10 y 3 × $4 | descuento 14, total 28 |
| `test_categoria_solo_descuenta_las_lineas_de_esa_categoria` | KIDS20 con kids $50 y men $100 | descuento 10, total 140 |
| `test_categoria_compara_sin_importar_mayusculas` | Categoría "KIDS" contra "kids" | aplica el descuento |
| `test_categoria_sin_lineas_de_la_categoria_no_descuenta` | Ninguna línea kids | descuento 0 |
| `test_categoria_tolera_linea_sin_categoria` | Línea sin la clave `category` | descuento 0, sin error |
| `test_categoria_tolera_linea_con_categoria_nula` | Línea con `category: None` más una línea kids (**H1**) | sin error; descuento 10 solo sobre la línea kids |
| `test_los_descuentos_redondean_la_mitad_hacia_arriba` (×4) | Medios centavos: 7.895, 2.675, 1.005 y 0.025 (**H2**) | 7.90, 2.68, 1.01 y 0.03 |
| `test_total_es_exactamente_subtotal_menos_descuento` | 78.95 con 10% | (78.95, 7.9, 71.05) y `repr(total) == '71.05'` |
| `test_el_desglose_se_entrega_en_float_para_el_json` | Tipo de los montos | los 3 son `float` (serializables a json) |
| `test_registro_busca_por_codigo_sin_importar_mayusculas` | `get('percent10')` | devuelve PERCENT10 |
| `test_registro_sin_codigo_usa_regular` (×2) | Código `None` o `''` | devuelve RegularPricing |
| `test_registro_codigo_desconocido_da_validation_error` | Código "nope" | ValidationError 400 que menciona "NOPE" |
| `test_registro_sin_regular_registrada_falla_si_no_se_envia_codigo` | Registro vacío | ValidationError |
| `test_registro_lista_codigos_y_descripciones` | `codes()` | lista de código y descripción en orden de registro |
| `test_registro_mismo_codigo_reemplaza_la_estrategia` | Registrar dos veces el mismo código | queda la última y no se duplica |

### 5.2 `test_order_states.py`: ciclo de vida del pedido (State) (unitarias, 36)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_transicion_valida_lleva_al_estado_esperado` (×5) | pending→pay, pending→cancel, paid→ship, paid→cancel, shipped→deliver | paid, cancelled, shipped, cancelled y delivered |
| `test_transicion_no_permitida_da_conflict` (×15) | Los demás pares de estado y acción | ConflictError 409 |
| `test_flujo_completo_hasta_entregado` | pay → ship → deliver | estado final delivered |
| `test_estados_finales_no_tienen_salidas` (×2) | delivered y cancelled con cualquier acción | ConflictError |
| `test_accion_desconocida_da_validation_error` (×4) | "refund", "", "PAY", " pay" | ValidationError 400 (las acciones distinguen mayúsculas) |
| `test_accion_que_no_es_string_da_validation_error` (×4) | `None`, 1, lista, dict | ValidationError (no TypeError) |
| `test_get_state_devuelve_la_misma_instancia_compartida` | Instancias compartidas | `get_state('paid') is get_state('paid')` |
| `test_get_state_desconocido_da_conflict` (×4) | "refunded", "", `None`, "PENDING" | ConflictError (no KeyError ni 500) |

### 5.3 `test_checkout_validators.py`: validación del checkout (Chain of Responsibility) (unitarias, 25)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_contexto_suma_el_subtotal_redondeado` | 0.1 + 0.2 | 0.3 |
| `test_contexto_sin_lineas_tiene_subtotal_cero` | Contexto vacío | 0 |
| `test_carrito_vacio_da_validation_error` | Sin líneas ni faltantes | ValidationError "Cart is empty" |
| `test_carrito_con_lineas_pasa` | Con líneas | no lanza error |
| `test_carrito_solo_con_productos_faltantes_no_se_toma_como_vacio` | Solo productos faltantes | no lanza error (el error lo da ProductsExist) |
| `test_producto_faltante_da_not_found_con_el_primer_id` | Faltantes [7, 8] | NotFoundError 404 "Product not found: 7" |
| `test_sin_productos_faltantes_pasa` | Sin faltantes | no lanza error |
| `test_cantidades_en_el_limite_pasan` (×2) | Cantidad 1 y 10 | no lanza error |
| `test_cantidades_fuera_de_rango_dan_validation_error` (×3) | Cantidad 0, -1 y 11 | ValidationError que menciona el producto |
| `test_cantidades_respeta_el_maximo_configurado` | Máximo 2, cantidad 3 | ValidationError |
| `test_cantidades_revisa_todas_las_lineas` | La 2.ª línea es inválida | ValidationError por el producto 2 |
| `test_monto_igual_al_minimo_pasa` | Subtotal = 10.0 | no lanza error |
| `test_monto_menor_al_minimo_da_validation_error` | Subtotal 9.99 | ValidationError "Minimum order amount is 10.0" |
| `test_set_next_devuelve_el_siguiente_para_encadenar` | API fluida | devuelve el validador siguiente |
| `test_cadena_completa_con_carrito_valido_pasa` | Cadena igual a la de `create_app` | no lanza error |
| `test_cadena_completa_detecta_cada_regla` (×4) | Carrito vacío, producto faltante, cantidad 0, monto < 10 | 400, 404, 400 y 400 |
| `test_cadena_se_corta_en_el_primer_error` | Un validador espía después del que falla | el espía no se ejecuta |
| `test_cadena_llega_al_ultimo_eslabon_si_todo_pasa` | Espía al final | el espía se ejecuta |
| `test_cadena_reporta_faltante_antes_que_monto_minimo` | Faltante con subtotal 0 | 404, no el 400 del mínimo |

### 5.4 `test_order_events.py`: eventos del pedido (Observer) (unitarias, 8)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_publica_a_los_observadores_en_orden_de_suscripcion` | Dos suscriptores | se llaman en el orden en que se suscribieron |
| `test_solo_notifica_a_los_suscritos_a_ese_evento` | Eventos distintos | solo se avisa al suscriptor de ese evento |
| `test_publicar_evento_sin_suscriptores_no_falla` | Evento sin suscriptores | no lanza error |
| `test_un_observador_que_falla_no_frena_a_los_siguientes` | Un observador lanza excepción | los demás se ejecutan y el error queda en el log |
| `test_order_logger_registra_evento_id_y_estado` | OrderLogger | "evento order_created del pedido 1 (estado pending)" |
| `test_notification_mock_registra_la_notificacion` | NotificationMock | "simulando notificacion del pedido 1" |
| `test_favorites_cleaner_quita_lo_comprado_solo_de_ese_usuario` | Favoritos de 2 usuarios | quita solo lo comprado por ese usuario |
| `test_favorites_cleaner_ignora_otros_eventos` | `order_status_changed` | los favoritos no cambian |

### 5.5 `test_services.py`: reglas de negocio con repositorios falsos (unitarias, 6, ya existían)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_crear_producto_con_precio_negativo_rechaza` | Precio -5 | ValidationError |
| `test_crear_producto_con_categoria_inexistente_rechaza` | Categoría que no existe | ValidationError |
| `test_crear_producto_asigna_id_max_mas_uno` | Asignación de id | id = máximo + 1 |
| `test_categoria_duplicada_sin_importar_mayusculas_rechaza` | "MEN" cuando ya existe "men" | ValidationError |
| `test_borrar_categoria_inexistente_lanza_not_found` | Borrar una categoría que no existe | NotFoundError |
| `test_agregar_favorito_de_producto_inexistente_rechaza` | Producto 9999 | NotFoundError |

### 5.6 `test_cart_api.py`: carrito por HTTP (integración, 38)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_endpoints_del_carrito_sin_token_dan_401` (×5) | GET/POST/DELETE del carrito, total y `/pricing` | 401 |
| `test_endpoints_del_carrito_con_token_invalido_dan_401` | Token "otro" | 401 |
| `test_carrito_nuevo_esta_vacio` | `GET /cart/1` | items vacío, item_count 0, subtotal 0 |
| `test_pricing_lista_los_codigos_registrados` | `GET /pricing` | REGULAR, PERCENT10, VOLUME3X2, KIDS20 |
| `test_agregar_producto_devuelve_201_y_el_carrito` | 2 × T-Shirt | 201; línea completa con line_total 41.98 |
| `test_agregar_sin_cantidad_usa_uno` | Body sin `quantity` | cantidad 1 |
| `test_agregar_el_mismo_producto_suma_la_cantidad` | 2 + 3 del mismo producto | una sola línea con 5 unidades |
| `test_agregar_acepta_ids_numericos_en_texto` | "1", "5", "2" | 201 |
| `test_agregar_cantidad_fuera_de_rango_da_400` (×3) | Cantidad 0, -1 y 11 | 400 |
| `test_agregar_con_valores_no_enteros_da_400` (×5) | 2.5, `True`, "dos", `None` en product_id y en user_id | 400 "must be an integer" |
| `test_agregar_sin_body_da_400` | Sin json | 400 |
| `test_agregar_producto_inexistente_da_404` | Producto 9999 | 404 |
| `test_acumular_por_encima_del_maximo_da_400_y_no_cambia_el_carrito` | 9 + 2 unidades | 400 y la cantidad sigue en 9 |
| `test_los_carritos_de_cada_usuario_son_independientes` | Usuarios 1 y 2 | cada uno ve solo su carrito |
| `test_quitar_producto_del_carrito` | DELETE de una de 2 líneas | 200; queda la otra línea |
| `test_quitar_producto_que_no_esta_en_el_carrito_da_404` | DELETE de algo que no está | 404 |
| `test_quitar_solo_afecta_al_usuario_indicado` | El mismo producto en 2 carritos | el del otro usuario se conserva |
| `test_total_aplica_cada_politica` (×4) | 3 T-Shirt + 2 Socks = $78.95 | REGULAR 78.95; PERCENT10 −7.90 = 71.05 (**H2**); VOLUME3X2 −20.99 = 57.96; KIDS20 −3.20 = 75.75 |
| `test_total_sin_parametro_usa_regular` | Sin `?pricing` | REGULAR |
| `test_total_acepta_el_codigo_en_minusculas` | `?pricing=percent10` | PERCENT10 |
| `test_total_con_codigo_desconocido_da_400` | `?pricing=GRATIS` | 400 |
| `test_el_carrito_queda_guardado_en_el_json` | Persistencia | `carts` en el archivo json con la línea agregada |
| `test_producto_borrado_se_muestra_como_no_disponible` | Producto 999 en el carrito | línea con `available: false`; no suma al subtotal (20.99) pero sí cuenta sus unidades (3) |
| `test_producto_borrado_no_entra_en_el_total` | Total con un producto borrado | 20.99 |
| `test_producto_borrado_se_puede_quitar_del_carrito` | DELETE del producto 999 | 200; solo quedan líneas disponibles |

### 5.7 `test_orders_api.py`: flujo de compra y pedidos por HTTP (integración, 36)

| Prueba | Qué valida | Resultado esperado |
|---|---|---|
| `test_endpoints_de_pedidos_sin_token_dan_401` (×4) | GET/POST `/orders`, GET/PATCH `/orders/<id>` | 401 |
| `test_flujo_completo_de_compra_con_el_token_del_login` | **Flujo completo:** login → carrito → checkout VOLUME3X2 → pay → ship → deliver → consulta | 201 con (78.95, 20.99, 57.96); carrito vacío; estados paid, shipped y delivered; el GET devuelve delivered |
| `test_checkout_guarda_una_copia_de_cada_linea` | Copia del producto en el pedido | items con nombre, categoría, precio y cantidad; user_id y created_at presentes |
| `test_checkout_sin_pricing_usa_regular` | Sin `pricing` | REGULAR, descuento 0 |
| `test_checkout_aplica_descuento_por_categoria` | 2 Socks con "kids20" | KIDS20; descuento 3.2, total 12.78 |
| `test_checkout_guarda_el_descuento_con_redondeo_comercial` | PERCENT10 sobre $78.95 (**H2**) | el pedido queda con (78.95, 7.9, 71.05) |
| `test_checkout_con_carrito_vacio_da_400` | Carrito vacío | 400 "Cart is empty" |
| `test_checkout_por_debajo_del_monto_minimo_da_400_y_conserva_el_carrito` | 1 Socks ($7.99) | 400 "Minimum order amount" y el carrito sigue intacto |
| `test_el_minimo_se_valida_antes_del_descuento` | $15.98 que con KIDS20 quedan en $12.78 | 201 (el mínimo se valida sobre el subtotal) |
| `test_checkout_con_pricing_desconocido_da_400_y_no_crea_pedido` | `pricing: GRATIS` | 400; no se crea el pedido y el carrito no cambia |
| `test_checkout_con_user_id_invalido_da_400` (×3) | Sin user_id, "abc", 1.5 | 400 |
| `test_segundo_checkout_seguido_da_400_por_carrito_vacio` | Doble clic | el 1.º da 201 y el 2.º da 400 |
| `test_checkout_solo_vacia_el_carrito_del_comprador` | Usuarios 1 y 2 | el carrito del usuario 2 se conserva |
| `test_checkout_quita_de_favoritos_lo_comprado` | Observer FavoritesCleaner de punta a punta | se quita (1,1); se conservan (1,2) y (2,1) |
| `test_el_pedido_queda_guardado_en_el_json` | Persistencia | `orders` igual al pedido devuelto y `carts` vacío |
| `test_checkout_con_producto_borrado_da_404_y_no_crea_pedido` | Carrito con el producto 999 | 404 "Product not found: 999" y no se crea el pedido |
| `test_los_pedidos_tienen_ids_consecutivos` | Dos pedidos | id₂ = id₁ + 1 |
| `test_listar_pedidos_del_mas_reciente_al_mas_antiguo` | 3 pedidos | orden descendente (desempata por id) |
| `test_listar_pedidos_solo_trae_los_del_usuario` | `?user_id=2` | solo los pedidos del usuario 2 |
| `test_listar_pedidos_sin_user_id_valido_da_400` (×3) | Sin parámetro, vacío, "abc" | 400 |
| `test_consultar_pedido_inexistente_da_404` | `GET /orders/999` | 404 |
| `test_cancelar_pedido_pendiente` | `cancel` | cancelled |
| `test_transicion_no_permitida_da_409_y_no_cambia_el_estado` | `ship` sin pagar | 409 y el estado sigue en pending |
| `test_pedido_entregado_no_se_puede_cancelar` | `cancel` sobre delivered | 409 |
| `test_accion_invalida_da_400` (×3) | Sin action, "refund", ["pay"] | 400 |
| `test_cambiar_estado_de_pedido_inexistente_da_404` | PATCH `/orders/999` | 404 |
| `test_el_cambio_de_estado_queda_guardado_en_el_json` | Persistencia | `status: paid` en el archivo json |

### 5.8 Suites que ya existían (integración, 38)

A `test_favorites.py` se le agregaron las pruebas `test_h3_*` y la de ids en texto (9 casos) por el hallazgo H3.

| Archivo | Prueba | Resultado esperado |
|---|---|---|
| `test_auth.py` | `test_login_con_credenciales_correctas_devuelve_token` | 200 con `token` |
| | `test_login_con_contrasena_mala_da_401` | 401 |
| | `test_bug1_el_token_del_login_deberia_servir_para_los_endpoints` | el token de `/auth` sirve en los endpoints (200) |
| | `test_bug9_login_sin_body_deberia_dar_400_en_json` | 400 en json |
| `test_categories.py` | `test_get_categories_sin_token_da_401` | 401 |
| | `test_get_categories_con_token_devuelve_lista` | 200 con una lista |
| | `test_get_categoria_por_id` | 200 con id 1 |
| | `test_crear_categoria` | 201 |
| | `test_bug5_no_se_deberia_poder_crear_una_categoria_duplicada` | 400, también con mayúsculas distintas |
| | `test_eliminar_categoria_existente` | 200 y la categoría deja de aparecer |
| | `test_borrar_categoria_inexistente_da_404` | 404 |
| | `test_bug7_post_sobre_categoria_por_id_no_deberia_dar_500` | 405 o 404, nunca 500 |
| `test_favorites.py` | `test_get_favorites_sin_token_da_401` | 401 |
| | `test_get_favorites_con_token_devuelve_lista` | 200 con una lista |
| | `test_bug3a_el_favorito_agregado_deberia_persistir` | el favorito aparece en el GET |
| | `test_bug3b_eliminar_favorito_deberia_dar_200` | 200 |
| | `test_no_se_puede_agregar_favorito_de_producto_inexistente` | 404 |
| | `test_h3_agregar_favorito_con_ids_no_enteros_da_400` (×6) | `user_id` 1.9 o `True`, `product_id` 1.0 o `False`, "abc", `None` → 400 "`<campo>` must be an integer" y no se guarda nada (**H3**) |
| | `test_h3_eliminar_favorito_con_ids_no_enteros_da_400` (×2) | DELETE con `user_id` 1.9 o `product_id` `True` → 400 y el favorito existente se conserva (**H3**) |
| | `test_agregar_favorito_acepta_ids_numericos_en_texto` | "1" y "2" → 201, guardados como enteros |
| `test_products.py` | `test_get_products_sin_token_da_401` | 401 |
| | `test_get_products_con_token_valido_devuelve_lista` | 200 con una lista |
| | `test_get_product_por_id` | 200 con id 1 |
| | `test_get_product_que_no_existe_da_404` | 404 |
| | `test_filtrar_por_categoria` | solo productos de la categoría men |
| | `test_crear_producto_con_token_y_datos_validos` | 201 |
| | `test_no_se_puede_crear_producto_con_precio_negativo` | 400 |
| | `test_no_se_puede_crear_producto_con_categoria_inexistente` | 400 |
| | `test_bug2_crear_producto_sin_token_deberia_dar_401` | 401 |
| | `test_bug4_los_ids_de_los_productos_deberian_ser_unicos` | ids sin duplicados |
| | `test_nuevo_producto_recibe_el_siguiente_id` | id = máximo + 1 |
| | `test_bug8_el_id_deberia_tener_prioridad_sobre_el_filtro` | `/products/1?category=x` devuelve el producto 1 |

### 5.9 `test_code_smells.py`: barrido de code smells (unitarias e integración, 61)

| Prueba | Qué prueba | Resultado esperado |
|---|---|---|
| `test_cs1_altas_simultaneas_de_favoritos_no_se_pierden` | 20 `POST /favorites` en paralelo | los 20 favoritos quedan guardados (**CS1**) |
| `test_cs1_sumas_simultaneas_al_mismo_producto_del_carrito` | 10 `POST /cart/items` en paralelo, 1 unidad cada uno | la línea queda con 10 unidades (**CS1**) |
| `test_cs1_altas_simultaneas_de_productos_tienen_ids_unicos` | 10 `POST /products` en paralelo | 10 productos nuevos con ids distintos (**CS1**) |
| `test_cs1_las_lecturas_no_esperan_al_candado_de_escritura` | Un `GET` mientras otro hilo tiene el candado | el `GET` responde 200 sin esperar (**CS1**) |
| `test_cs1_el_candado_se_libera_aunque_la_peticion_falle` | Un `POST` que da 400 y luego otro `POST` | el candado queda libre y el segundo responde (**CS1**) |
| `test_cs2_si_la_escritura_falla_db_json_queda_intacto` | `json.dump` falla a mitad de la escritura | el archivo conserva el contenido anterior y no quedan `.tmp` (**CS2**) |
| `test_cs2_un_valor_no_json_no_llega_al_archivo` | `set` con `NaN` | `ValueError` y el archivo sigue igual (**CS2**) |
| `test_cs2_set_guarda_json_valido` | `set` normal | el archivo se puede leer con `json.loads` (**CS2**) |
| `test_cs2_modificar_lo_que_devuelve_get_no_cambia_el_store` | Mutar el dict que entrega `get` | el store no cambia (**CS2**) |
| `test_cs3_producto_con_datos_de_tipo_invalido_da_400` (×8) | Categoría `5` o `["men"]`, nombre `123` o en blanco, precio `"NaN"`, `"inf"`, `"-Infinity"` o `true` | 400 con mensaje claro, no se crea nada y `db.json` sigue siendo JSON válido (**CS3**) |
| `test_cs3_precio_numerico_en_texto_se_sigue_aceptando` | Precio `"12.5"` y nombre `" Gorra "` | 201, precio 12.5 y nombre `"Gorra"` sin espacios (**CS3**) |
| `test_cs3_categoria_con_nombre_que_no_es_texto_da_400` (×4) | `POST /categories` con `123`, `["men"]` o en blanco, y `DELETE` con `5` | 400 "Category name is required" (**CS3**) |
| `test_cs4_debug_apagado_si_no_se_define_flask_debug` | Sin `FLASK_DEBUG` | `DEBUG` es `False` (**CS4**) |
| `test_cs4_debug_se_prende_con_flask_debug_1` | `FLASK_DEBUG=1` | `DEBUG` es `True` (**CS4**) |
| `test_cs5_require_auth_usa_el_auth_service_de_la_app` | App armada con otro `TokenValidator` | `require_auth` valida con el de esa app, no con uno global (**CS5**) |
| `test_cs5_login_con_credenciales_que_no_son_texto_da_401` (×2) | Usuario o contraseña que no son texto | 401, sin 500 (**CS5**) |
| `test_cs6_parse_int_acepta_enteros_y_texto_numerico` (×3) | `7`, `"7"`, `" 7 "` | 7 (**CS6**) |
| `test_cs6_parse_int_rechaza_lo_demas` (×8) | `True`, `False`, `1.9`, `1.0`, `None`, `"abc"`, `""`, `[1]` | `ValidationError` "user_id must be an integer" (**CS6**) |
| `test_cs6_parse_text_recorta_espacios` | `"  men  "` | `"men"` (**CS6**) |
| `test_cs6_parse_text_rechaza_vacios_y_no_textos` (×5) | `None`, `""`, `"   "`, `5`, `["x"]` | `ValidationError` "Category is required" (**CS6**) |
| `test_cs6_parse_price_acepta_positivos_finitos` (×3) | `10`, `"12.5"`, `0.01` | el número como `float` (**CS6**) |
| `test_cs6_parse_price_rechaza_lo_demas` (×8) | `0` y `-5`; `"NaN"`, `"inf"`, `math.inf`, `True`, `"diez"`, `None` | "Price must be greater than 0" para los primeros, "Price must be a number" para el resto (**CS6**) |
| `test_cs7_el_monto_minimo_sale_de_la_configuracion` | `MIN_ORDER_AMOUNT = 50` y un carrito de $41.98 | el checkout da 400 por monto mínimo (**CS7**) |
| `test_cs7_cors_permite_los_dos_origenes_del_dev_server` (×2) | Origen `localhost:5173` y `127.0.0.1:5173` | el header `Access-Control-Allow-Origin` devuelve ese origen (**CS7**) |
| `test_cs7_cors_no_permite_otros_origenes` | Origen `http://evil.example` | sin header `Access-Control-Allow-Origin` (**CS7**) |
| `test_cs8_importar_app_no_crea_la_app_ni_lee_db_json` | `importlib.reload(app)` | no se crea ningún `JsonStore` ni existe `app.app` (**CS8**) |
| `test_cs9_filtrar_por_categoria_tolera_productos_con_categoria_nula` | `ProductRepository` con un producto de categoría `None` | lo ignora y no lanza `AttributeError` (**CS9**) |

## 6. Hallazgos

### H1. `CategoryDiscount` fallaba con una categoría nula. **Corregido**

| | |
|---|---|
| **Dónde** | `pricing/strategies.py`, `CategoryDiscount.calculate` |
| **Síntoma** | `AttributeError: 'NoneType' object has no attribute 'lower'`, que por la API saldría como un 500. |
| **Reproducción** | `CategoryDiscount('KIDS20', 'kids', 20).calculate([{'unit_price': 10.0, 'quantity': 1, 'category': None}])` |
| **Causa** | `l.get('category', '')` solo usa `''` cuando la clave **no existe**. Si la clave existe con valor `None`, devuelve `None` y `.lower()` revienta. |
| **Severidad** | Baja. Hoy no se puede provocar por la API porque `ProductService.create` exige la categoría, pero bastaría un `db.json` editado a mano o un cambio en esa validación. |
| **Ajuste realizado** | `(l.get('category') or '').lower()`: el `or ''` cubre tanto la clave ausente como el valor `None`. |
| **Pruebas que lo cubren** | `test_categoria_tolera_linea_con_categoria_nula`, `test_categoria_tolera_linea_sin_categoria` |

### H2. Los descuentos podían quedar un centavo por debajo. **Corregido**

| | |
|---|---|
| **Dónde** | `pricing/strategies.py`, en todas las estrategias (subtotal, descuento y total) |
| **Síntoma** | 3 T-Shirt + 2 Socks = $78.95 con PERCENT10: el 10% es $7.895, que en redondeo comercial da **$7.90** y total **$71.05**. La API devolvía **$7.89** y **$71.06**, y el pedido quedaba guardado con esos valores. |
| **Causa** | Los montos se calculaban con `float`. 7.895 queda guardado como `7.894999999999999573…`, así que `round(x, 2)` lo baja. Lo mismo pasa con 2.675 → 2.67 y 1.005 → 1.0. Además, `round()` de Python redondea al par (*banker's rounding*), no la mitad hacia arriba. |
| **Severidad** | Media-baja. Es un centavo, pero en dinero, reproducible con datos reales y persistido en el pedido. |
| **Ajuste realizado** | Los cálculos de `pricing/strategies.py` pasan a `Decimal`:<br>• `to_money(value)` convierte con `Decimal(str(value))` para no arrastrar el error binario del float.<br>• `round_money(amount)` aplica `quantize(Decimal('0.01'), ROUND_HALF_UP)`, es decir, redondeo comercial.<br>• El método común `_breakdown` redondea el descuento, calcula `total = subtotal − descuento` en `Decimal` y devuelve `float` en el `PriceBreakdown`, así que el json, los services y el frontend no cambian. |
| **Pruebas que lo cubren** | `test_los_descuentos_redondean_la_mitad_hacia_arriba` (4 casos), `test_total_es_exactamente_subtotal_menos_descuento`, `test_el_desglose_se_entrega_en_float_para_el_json`, `test_total_aplica_cada_politica[PERCENT10]`, `test_checkout_guarda_el_descuento_con_redondeo_comercial` |

### H3. `/favorites` aceptaba ids decimales y booleanos. **Corregido**

| | |
|---|---|
| **Dónde** | `services/favorites.py`, `FavoriteService._as_int` |
| **Síntoma** | `POST /favorites` con `{"user_id": 1.9, "product_id": true}` respondía **201** y guardaba `{"user_id": 1, "product_id": 1}`, es decir, un favorito de otro usuario y otro producto. `DELETE /favorites` con esos valores borraba el favorito (1, 1). El mismo body en `POST /cart/items` responde **400** "user_id must be an integer". |
| **Causa** | `int(1.9)` trunca a 1 e `int(True)` vale 1, porque `bool` es subclase de `int`. El `_as_int` de `CartService` y `OrderService` rechaza explícitamente `bool` y `float`, pero el de `FavoriteService` no. |
| **Severidad** | Baja. Es una inconsistencia de validación entre módulos que podía crear o borrar un favorito distinto al enviado. |
| **Ajuste realizado** | Se agregó a `FavoriteService._as_int` la misma guarda que ya tenían el carrito y los pedidos: `if isinstance(value, (bool, float)): raise ValidationError(f'{field} must be an integer')`. Los ids numéricos en texto (`"1"`) se siguen aceptando, igual que en el carrito. |
| **Pruebas que lo cubren** | `test_h3_agregar_favorito_con_ids_no_enteros_da_400` (6 casos), `test_h3_eliminar_favorito_con_ids_no_enteros_da_400` (2 casos), `test_agregar_favorito_acepta_ids_numericos_en_texto`. Con el código anterior fallaban 6 de esos casos. |
| **Mejora posterior** | `_as_int` estaba repetido en tres services. En el barrido de code smells se extrajo a `services/validation.py` como `parse_int`, para que la regla no vuelva a divergir (ver **CS6**). |

## 7. Notas de comportamiento para tener en cuenta

- **El monto mínimo ($10) se valida sobre el subtotal, antes del descuento.** Un carrito de $15.98 con KIDS20 queda en $12.78 y se acepta; si un descuento dejara el total por debajo de $10, también se aceptaría. Hay que confirmar que esa es la regla de negocio deseada (`test_el_minimo_se_valida_antes_del_descuento` documenta el comportamiento actual).
- Las acciones de estado distinguen mayúsculas: `"PAY"` da 400.
- Un producto borrado del catálogo sigue en el carrito como `available: false`: cuenta en `item_count`, pero no en el subtotal, y bloquea el checkout con 404 hasta que se quite.

## 8. Barrido de code smells

Antes de armar los commits se revisó todo el backend contra buenas prácticas:
concurrencia, persistencia, validación de entradas, seguridad, configuración,
duplicación y efectos secundarios al importar. Cada smell se confirmó primero
con una prueba o una petición contra el código original, después se corrigió
y quedó cubierto en `test_code_smells.py` (sección 5.9).

### 8.1 Resumen

| Id | Severidad | Smell / buena práctica | Dónde | Corrección |
|---|---|---|---|---|
| CS1 | **Alta** | Condición de carrera (*read-modify-write* sin sincronizar) | `app.py`, `utils/json_store.py` | Candado reentrante por petición de escritura |
| CS2 | **Alta** | Escritura no atómica del archivo y fuga de estado mutable | `utils/json_store.py` | Archivo temporal + `os.replace`, `allow_nan=False` y `deepcopy` en `get` |
| CS3 | **Media** | Entradas sin validar tipo (500 y JSON corrupto) | `services/products.py`, `services/categories.py` | Validación de tipo, texto y número finito |
| CS4 | **Alta** (seguridad) | Debug de Werkzeug encendido por defecto | `config.py` | `FLASK_DEBUG` por defecto en `'0'` |
| CS5 | Media | Estado global y comparación de secretos no constante | `authentication.py`, `app.py` | Servicio desde `app.extensions` y `hmac.compare_digest` |
| CS6 | Baja | Código duplicado (`_as_int` en tres services) | `services/*.py` | Helpers en `services/validation.py` |
| CS7 | Baja | Valores mágicos (monto mínimo y origen de CORS) | `app.py` | `MIN_ORDER_AMOUNT` y `CORS_ORIGINS` en `config.py` |
| CS8 | Media | Efecto secundario al importar el módulo | `app.py` | La app solo se arma en `__main__` o con la factory |
| CS9 | Baja | Mismo patrón de H1 (`None.lower()`) | `repositories/products.py` | `(p.get('category') or '').lower()` |

### 8.2 Detalle

#### CS1. Condición de carrera en las escrituras. **Corregido**

| | |
|---|---|
| **Síntoma** | Con 20 `POST /favorites` simultáneos solo quedaron **2** favoritos guardados y los otros 18 se perdieron. Lo mismo pasa con las sumas al carrito y con los ids de productos nuevos, que podían salir repetidos. |
| **Causa** | `app.run()` atiende cada petición en un hilo (`threaded=True` por defecto). Cada service hace leer → modificar → `store.set(...)`, y el candado de `JsonStore` solo protegía el `set`: dos hilos leían la misma lista y el último en guardar pisaba al otro. |
| **Corrección** | `JsonStore.write_lock` ahora es un `threading.RLock` público. En `app.py`, `_serialize_writes` toma el candado en `before_request` para `POST`, `PUT`, `PATCH` y `DELETE`, y lo suelta en `teardown_request`, que Flask ejecuta siempre, aunque la petición falle. Las lecturas (`GET`) no lo toman. Es reentrante porque `set` vuelve a tomarlo dentro de la misma petición. |
| **Pruebas** | Las 5 `test_cs1_*`. La del carrito depende de cómo se intercalen los hilos, así que con el código original no siempre falla; la de favoritos falla siempre. |
| **Alcance** | Sirve para un solo proceso, que es como corre la app. Con varios *workers* (por ejemplo gunicorn `-w 4`) cada proceso tiene su propia copia en memoria; ahí habría que pasar a una base de datos real. |

#### CS2. Escritura no atómica de `db.json`. **Corregido**

| | |
|---|---|
| **Síntoma** | `set` abría `db.json` en modo `'w'`, lo que lo vacía, y luego hacía `json.dump`. Si el dump fallaba a mitad de camino, el archivo quedaba truncado. Un precio `NaN` o `inf` se guardaba como `NaN` o `Infinity`, que no es JSON estándar, y el archivo quedaba ilegible para otros lectores. Además, el docstring decía "de forma atómica" y no lo era. |
| **Causa** | Escritura directa sobre el archivo destino. `get` devolvía `list(...)`, una copia superficial, así que los dicts de adentro eran los mismos del store y modificarlos cambiaba el estado sin pasar por `set`. |
| **Corrección** | `_save` escribe en un temporal del mismo directorio (`tempfile.mkstemp`) y lo reemplaza con `os.replace`, que es atómico. Si algo falla, borra el temporal y el original queda intacto. `json.dump(..., allow_nan=False)` rechaza `NaN` e `inf`. `get` devuelve `copy.deepcopy`. |
| **Pruebas** | Las 4 `test_cs2_*`. |

#### CS3. Entradas sin validar tipo. **Corregido**

| | |
|---|---|
| **Síntoma** | `POST /products` con `category: 5` daba **500**, porque llamaba `.strip()` sobre un número. `name: 123` se aceptaba y se guardaba como número. `price: "NaN"` o `"inf"` se aceptaba porque `float("nan") <= 0` es `False`, y dejaba `db.json` inválido (ver CS2). `POST /categories` con `name: 123` también daba **500**. |
| **Causa** | Se validaba "que exista" pero no "que sea texto", y el precio se convertía con `float()` sin verificar que fuera finito. |
| **Corrección** | `ProductService.create` usa `parse_text` para nombre y categoría y `parse_price` para el precio. `CategoryService.create` y `delete` usan `parse_text`. Todos responden 400 con mensaje claro. Los precios numéricos en texto (`"12.5"`) se siguen aceptando. |
| **Pruebas** | `test_cs3_*` (13 casos). |

#### CS4. Debug encendido por defecto. **Corregido**

| | |
|---|---|
| **Síntoma** | `DEBUG = os.getenv('FLASK_DEBUG', '1') == '1'`: si no se define la variable, `python app.py` arranca con el depurador interactivo de Werkzeug. |
| **Riesgo** | Ese depurador permite ejecutar código Python desde el navegador cuando ocurre un error. Es una mala práctica conocida (OWASP: *security misconfiguration*). |
| **Corrección** | El valor por defecto pasa a `'0'`. En desarrollo se activa con `FLASK_DEBUG=1`. |
| **Pruebas** | `test_cs4_debug_apagado_si_no_se_define_flask_debug`, que falla con el código original, y `test_cs4_debug_se_prende_con_flask_debug_1`. |

#### CS5. Servicio de autenticación global y comparación de secretos. **Corregido**

| | |
|---|---|
| **Síntoma** | `authentication.py` creaba un `auth_service` global y `require_auth` usaba ese, mientras `create_app` armaba otro distinto para `/auth`. Si se inyectaba otro `TokenValidator` en la factory, los endpoints protegidos lo ignoraban. Token y contraseña se comparaban con `==`. |
| **Causa** | Estado global de módulo que se salta la inyección de dependencias de la factory. La comparación con `==` corta en el primer carácter distinto, así que su tiempo filtra información (*timing attack*). |
| **Corrección** | `create_app` registra su servicio en `app.extensions['auth_service']` y `require_auth` lo lee con `current_app`. Se eliminó el global. Las comparaciones usan `hmac.compare_digest` a través de `_same_secret`, que devuelve `False` si el valor no es texto, en lugar de lanzar un error. |
| **Pruebas** | `test_cs5_require_auth_usa_el_auth_service_de_la_app`, que falla con el código original, y `test_cs5_login_con_credenciales_que_no_son_texto_da_401` (×2). |

#### CS6. Validación duplicada. **Corregido**

| | |
|---|---|
| **Síntoma** | `_as_int` estaba copiado en `CartService`, `OrderService` y `FavoriteService`. Esa duplicación es la causa de H3: una de las copias se quedó sin la guarda de `bool` y `float`. |
| **Corrección** | Nuevo módulo `services/validation.py` con `parse_int`, `parse_text` y `parse_price`. Los cinco services lo usan y se borraron las copias. |
| **Pruebas** | `test_cs6_*` (28 casos unitarios), más todas las pruebas de carrito, pedidos y favoritos, que siguen pasando sin cambios. |

#### CS7. Valores mágicos en `app.py`. **Corregido**

| | |
|---|---|
| **Síntoma** | `MinimumAmount(10.0)` y `CORS(app, origins='http://localhost:5173')` estaban fijos en el código. `config.py` ya centralizaba el resto de la configuración, así que estos dos rompían esa convención. Además, si el frontend se abría en `http://127.0.0.1:5173`, CORS lo bloqueaba. |
| **Corrección** | `config.py` define `MIN_ORDER_AMOUNT = 10.0` y `CORS_ORIGINS`, que se lee de la variable `CORS_ORIGINS` (orígenes separados por coma) y por defecto incluye `localhost:5173` y `127.0.0.1:5173`. |
| **Pruebas** | Las 4 `test_cs7_*`. |

#### CS8. Efecto secundario al importar `app.py`. **Corregido**

| | |
|---|---|
| **Síntoma** | La línea `app = create_app()` a nivel de módulo hacía que cualquier `import app`, como los de los tests, leyera `db.json` y armara una app completa. |
| **Corrección** | Se eliminó esa línea. La app se arma en `if __name__ == '__main__': create_app().run(debug=DEBUG)`. Flask encuentra la factory sola con `flask --app app run`. |
| **Pruebas** | `test_cs8_importar_app_no_crea_la_app_ni_lee_db_json`, que falla con el código original. |

#### CS9. `ProductRepository` con categoría nula. **Corregido**

| | |
|---|---|
| **Síntoma** | Es el mismo patrón de H1: `p.get('category', '').lower()` lanza `AttributeError` si un producto tiene `"category": null`, y `GET /products?category=...` respondería 500. |
| **Corrección** | `(p.get('category') or '').lower()`. |
| **Pruebas** | `test_cs9_filtrar_por_categoria_tolera_productos_con_categoria_nula`, que falla con el código original. |

### 8.3 Verificación

- Con el código original fallan **23 de las 30** pruebas de comportamiento del barrido; las unitarias de `services/validation.py` no aplican porque el módulo no existía. Con las correcciones pasan las 280 de la suite, y se corrieron 5 veces seguidas para descartar resultados intermitentes en las de concurrencia.
- Prueba de humo con el servidor real (`python app.py` sobre una copia de `db.json`): 20 `POST /favorites` en paralelo dejaron 20 favoritos guardados, un precio `NaN` respondió 400, el log mostró "Debug mode: off" y `db.json` quedó como JSON válido.
- El `db.json` del repo no cambió: su hash MD5 es el mismo antes y después.

### 8.4 Cambios de comportamiento

| Antes | Ahora |
|---|---|
| `python app.py` arrancaba en modo debug | Arranca sin debug. Para desarrollo: `FLASK_DEBUG=1 python app.py` |
| Existía `app.app` (para `from app import app`) | Ya no existe. Usar `python app.py`, `flask --app app run` o `create_app()` |
| CORS solo permitía `http://localhost:5173` | Permite también `http://127.0.0.1:5173`; se puede cambiar con la variable `CORS_ORIGINS` |
| Nombres de producto y categoría se guardaban tal cual | Se guardan sin espacios al inicio ni al final |
| Precio `NaN` o `inf`, y nombre o categoría que no son texto, daban 201 o 500 | Dan 400 con mensaje |

### 8.5 Observaciones no corregidas

Se dejan anotadas porque cambian reglas de negocio o el contrato de la API, y eso lo debe decidir el equipo:

| Observación | Impacto | Sugerencia |
|---|---|---|
| Al borrar una categoría, sus productos siguen apuntando a ella | Productos huérfanos que no aparecen en ningún filtro válido | Impedir el borrado si tiene productos (409) o borrarlos en cascada |
| Los ids nuevos se calculan como `max(id) + 1` | Si se borra el producto con el id más alto, el siguiente que se cree reutiliza ese id, y los favoritos, carritos o pedidos viejos que lo referencian apuntan al producto nuevo | Guardar un contador de ids en `db.json` |
| `POST /categories` no devuelve la categoría creada | El cliente no conoce el id sin hacer otro `GET` | Devolver la entidad con 201, como hace `POST /products` |
| Las fechas de los pedidos usan `datetime.now()` sin zona horaria | Las fechas son ambiguas si cliente y servidor están en zonas distintas | `datetime.now(timezone.utc).isoformat()` |
| El monto mínimo se valida antes del descuento | Ver sección 7 | Pendiente de decisión del equipo |
