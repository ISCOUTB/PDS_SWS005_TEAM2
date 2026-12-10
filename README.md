# Description

The following is a simple implementation of a REST API with poor coding practices and no software design. Try to improve this code by applying everything you've learned about software design patterns, clean code, and SOLID principles.

# Equipo

| Integrante | GitHub | Rol | Responsabilidades |
|---|---|---|---|
| Luis Herrera | [@LuHer18](https://github.com/LuHer18) | Diseño de software | Documento de diseño, diagramas UML y contrato OpenAPI; revisión de pull requests; CI y despliegue |
| Santiago | [@santidev21](https://github.com/santidev21) | Backend | Módulo de carrito y pedidos en Flask: services, repositorios, endpoints y patrones de diseño |
| Leisman Santiago | [@sasanro55](https://github.com/sasanro55) | Frontend | Aplicación React + Vite: pantallas, consumo de la API y diseño visual |
| Julio César Torres Valderrama | [@jctvapp2019](https://github.com/jctvapp2019) | Testing | Pruebas unitarias y de integración del backend y del frontend, barrido de code smells e informe de calidad |

# How to Run

1. **Download Python** from [Python Official Website](https://www.python.org/downloads/).

2. **Install Python** and set up the environment variable.

3. **Open Git Bash.** I recommend using Git Bash for the following steps.

4. **Clone this repository** or unzip the folder and go to the folder

5. **Create a virtual environment** using the following command:
   ```
   python -m venv venv
   ```

6. **Activate the virtual environment** with this command:
   ```
   source venv/bin/activate
   ```

7. **Install the dependencies** with this command:
   ```
   pip install -r requirements.txt
   ```

8. **Download Insomnia** from [Insomnia Website](https://insomnia.rest/download) or Postman

9. **Run** the Flask app with this command:
   ```
   python app.py
   ```

10. **Use Insomnia** or Postman to make requests to the URL provided by the Python app.

Certainly, here are the improved and corrected steps for your API endpoints:

# Pruebas

| Componente | Pruebas | Cobertura | Documentación |
|---|---|---|---|
| Backend | 280 | 99% de líneas | [tests/PRUEBAS.md](tests/PRUEBAS.md) |
| Frontend | 111 | 100% de líneas, 84.87% de ramas | [frontend/PRUEBAS.md](frontend/PRUEBAS.md) |

Backend: `pytest`. Frontend: `cd frontend && npm test` (`npm run coverage` para la cobertura).

GitHub Actions ejecuta ambas suites en cada pull request y en cada push a `main` (`.github/workflows/tests.yml`).

# Despliegue

Backend en Render y frontend en Vercel, en plan gratuito. Pasos y limitaciones en [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md).

# Endpoints

1. **Login**: Returns a fake token for authentication.
    - **Method**: POST
    - **Path**: /auth

2. **Products**:

   - **Get Products**
     ```
     {
         "method": "GET",
         "path": "/products",
         "authToken": "required"
     }
     ```

   - **Get Product**
     ```
     {
         "method": "GET",
         "path": "/products/productId",
         "authToken": "required"
     }
     ```

   - **Get Products by Category**
     ```
     {
         "method": "GET",
         "path": "/products?category=categoryName",
         "authToken": "required"
     }
     ```

   - **Create Product**
     ```
     {
         "method": "POST",
         "path": "/products",
         "authToken": "required",
         "body": {
             "name": "nameProduct",
             "category": "categoryProduct",
             "price": 9
         }
     }
     ```

3. **Categories**

   - **Get Categories**
     ```
     {
         "method": "GET",
         "path": "/categories",
         "authToken": "required"
     }
     ```

   - **Create Category**
     ```
     {
         "method": "POST",
         "path": "/categories",
         "authToken": "required",
         "body": {
             "name": "nameProduct"
         }
     }
     ```

   - **Delete Category**
     ```
     {
         "method": "DELETE",
         "path": "/categories",
         "authToken": "required",
         "body": {
             "name": "nameProduct"
         }
     }
     ```
