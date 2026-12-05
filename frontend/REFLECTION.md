# REFLECTION.md — Módulo Frontend

**Proyecto:** Sistema de gestión de pedidos y productos
**Curso:** Patrones de Diseño de Software — UTB
**Equipo:** PDS_SWS005_TEAM2
**Responsable del módulo:** Leisman — Frontend
**Repositorio:** https://github.com/ISCOUTB/PDS_SWS005_TEAM2

## 1. Objetivo y alcance del módulo

El módulo frontend tiene como objetivo proporcionar una interfaz de usuario para interactuar con el sistema de gestión de productos, carrito de compras y pedidos.

Su desarrollo se realizó utilizando React y Vite, siguiendo la arquitectura definida en el documento de diseño del equipo. Se buscó mantener una separación clara entre la presentación, la lógica de interacción y la comunicación con los servicios de backend.

Mi responsabilidad dentro del equipo corresponde al desarrollo frontend, incluyendo la estructura de la aplicación, la navegación, los componentes visuales, la gestión del estado de autenticación y la preparación de la integración con la API.

## 2. Decisiones de diseño

Durante el desarrollo se adoptaron las siguientes decisiones:

- **React:** utilizado para construir la interfaz mediante componentes reutilizables.
- **Vite:** seleccionado como herramienta de desarrollo y ejecución del proyecto.
- **React Router:** utilizado para gestionar la navegación entre las diferentes páginas.
- **Context API:** empleado para centralizar el estado de autenticación y preparar la gestión compartida del carrito.
- **Módulos de API:** se creó una separación entre las solicitudes HTTP y los componentes de presentación.
- **SessionStorage:** utilizado para conservar el token de autenticación durante la sesión del navegador.

La estructura busca facilitar el mantenimiento y permitir que los diferentes módulos del sistema evolucionen de manera independiente.

## 3. Arquitectura y organización

El frontend se organizó de la siguiente manera:

- `api/`: contiene los módulos responsables de la comunicación con los servicios.
- `context/`: administra los estados compartidos de autenticación y carrito.
- `hooks/`: concentra la lógica reutilizable para productos, carrito y pedidos.
- `components/`: contiene componentes visuales reutilizables.
- `pages/`: agrupa las páginas principales de la aplicación.
- `domain/`: contiene elementos relacionados con las reglas del dominio.
- `App.jsx`: organiza las rutas y la estructura principal.
- `main.jsx`: constituye el punto de entrada de la aplicación.

Esta organización permite separar responsabilidades y reducir el acoplamiento entre los componentes.

## 4. Patrones de diseño aplicados

Se utilizaron los siguientes patrones y enfoques arquitectónicos en el frontend:

### 4.1. Facade / Adapter

Los módulos ubicados en `api/` centralizan y organizan las solicitudes realizadas al backend. El archivo `client.js` proporciona una interfaz común para ejecutar peticiones HTTP, mientras que los módulos específicos organizan las operaciones de autenticación, productos, carrito y pedidos.

**Beneficio:** evita distribuir la lógica de comunicación HTTP entre las páginas y facilita los cambios en la integración.

### 4.2. Provider

Se implementó `AuthContext` para compartir el estado de autenticación entre los componentes de la aplicación. También se preparó `CartContext` para la gestión compartida del carrito.

**Beneficio:** permite compartir información entre diferentes páginas sin necesidad de transmitir propiedades manualmente por múltiples niveles de componentes.

### 4.3. Custom Hooks

Se crearon hooks como `useProducts`, `useCart` y `useOrders` para organizar la lógica de consulta y gestión de información.

**Beneficio:** permite reutilizar la lógica y mantener los componentes visuales más sencillos.

### 4.4. Container / Presentational

Se separaron las páginas encargadas de coordinar las operaciones de los componentes que presentan la información, como `ProductCard`, `CartLine`, `PricingSelect` y `OrderActions`.

**Beneficio:** mejora la reutilización, legibilidad y mantenimiento de la interfaz.

## 5. Procesos de desarrollo y funcionalidades implementadas

Durante el desarrollo del módulo se realizaron las siguientes actividades:

- Configuración inicial del proyecto React con Vite.
- Instalación y configuración de React Router.
- Organización de la estructura de carpetas.
- Creación de los módulos de comunicación con la API.
- Implementación del contexto de autenticación.
- Creación de componentes reutilizables.
- Desarrollo de las páginas de inicio de sesión, catálogo, carrito, finalización de compra y pedidos.
- Configuración del proxy de Vite para facilitar la comunicación con el backend durante el desarrollo.

## 6. Resultados de las pruebas

Se realizaron pruebas de ejecución y navegación para verificar el comportamiento del frontend y su comunicación con los servicios disponibles.

| Elemento | Resultado observado |
|---|---|
| Inicio de sesión | Verificado con las credenciales de prueba definidas en el proyecto. |
| Catálogo de productos | Verificado mediante consulta al endpoint de productos. |
| Navegación | Verificada entre las páginas principales. |
| Página del carrito | Interfaz visual disponible; operaciones pendientes de integración con el backend. |
| Finalización de compra | Interfaz visual disponible; consulta de modalidades de precio pendiente. |
| Página de pedidos | Interfaz visual disponible; consulta de pedidos pendiente. |

Las pruebas permitieron comprobar que el frontend se ejecuta correctamente y que puede comunicarse con los endpoints de autenticación y productos disponibles.

## 7. Integración con los demás módulos del equipo

El proyecto requiere la colaboración de los módulos frontend, backend, testing y diseño de software.

La integración se plantea de la siguiente manera:

- **Frontend:** proporciona las interfaces de usuario y consume los servicios definidos para las operaciones del sistema.
- **Backend:** debe implementar los endpoints y las reglas de negocio correspondientes a autenticación, productos, carrito, precios y pedidos.
- **Testing:** debe verificar el comportamiento de los módulos y la integración entre sus componentes.
- **Diseño de software:** debe documentar la arquitectura, las decisiones de diseño y la aplicación de los patrones definidos para el proyecto.

Estas responsabilidades se describen conforme a la distribución de trabajo del equipo. No implican que las actividades pendientes de otros módulos ya hayan sido completadas.

## 8. Limitaciones y aspectos pendientes

Durante las pruebas se identificó que el backend disponible responde correctamente a las operaciones de autenticación y consulta de productos, pero todavía no dispone de todos los endpoints previstos en el contrato de API.

En particular, las operaciones relacionadas con carrito, modalidades de precio y pedidos no pudieron verificarse mediante integración real.

También se identificó que la respuesta actual de autenticación proporciona un token, pero no incluye un identificador de usuario. Este dato es necesario para realizar correctamente determinadas operaciones del carrito y los pedidos.

Por tanto, estas funcionalidades se encuentran preparadas desde la estructura frontend, pero su funcionamiento completo depende de la disponibilidad de los servicios correspondientes y de la definición del identificador de usuario.

## 9. Conclusiones

El desarrollo del frontend permitió establecer una estructura organizada y modular para la aplicación, implementar la autenticación, consultar el catálogo de productos y habilitar la navegación entre las principales páginas del sistema.

La aplicación de patrones y enfoques de diseño contribuyó a separar responsabilidades, reutilizar lógica y facilitar el mantenimiento del código.

Las pruebas realizadas permitieron identificar tanto los componentes funcionales como las dependencias pendientes de integración con el backend. Esto proporciona una base clara para continuar el desarrollo conjunto y completar las funcionalidades del sistema.

**Nota:** este documento describe específicamente el trabajo realizado en el módulo frontend y diferencia los resultados verificados de las actividades que dependen de la integración con los demás módulos.