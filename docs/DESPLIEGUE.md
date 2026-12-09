# Despliegue

El backend (Flask) se despliega en **Render** y el frontend (React + Vite) en **Vercel**, ambos en su plan gratuito.

```
Navegador ──> Vercel (frontend estático) ──fetch──> Render (API Flask + db.json)
```

**Por qué el backend no va en Vercel:** Vercel ejecuta Python como funciones serverless, sin disco persistente. La base de datos es el archivo `db.json`, que la API reescribe al agregar al carrito o crear pedidos. En Render la API corre como un servidor normal y esas escrituras funcionan.

## Orden

1. Desplegar el backend en Render y copiar su URL.
2. Desplegar el frontend en Vercel con esa URL en `VITE_API_URL`.
3. Volver a Render y poner la URL de Vercel en `CORS_ORIGINS`.

## 1. Backend en Render

El repo incluye `render.yaml` (Blueprint), que ya define el build, el comando de inicio y las variables.

1. Crear una cuenta en <https://render.com> e iniciar sesión con GitHub.
2. **New → Blueprint** y elegir el repositorio `PDS_SWS005_TEAM2`, rama `main`.
3. Render lee `render.yaml` y pide el valor de `CORS_ORIGINS`. Por ahora poner `http://localhost:5173`; se corrige en el paso 3.
4. **Apply**. Al terminar, la API queda en una URL como `https://tienda-api.onrender.com`.
5. Probarla:

   ```bash
   curl -X POST https://<tu-api>.onrender.com/auth \
     -H "Content-Type: application/json" \
     -d '{"username": "student", "password": "desingp"}'
   ```

   Debe responder `{"token": "abcd12345"}`.

| Variable | Valor | Para qué |
|---|---|---|
| `CORS_ORIGINS` | URL del frontend en Vercel | Permite que el navegador llame a la API desde ese dominio. Varias URLs se separan con coma |
| `FLASK_DEBUG` | `0` | Debugger apagado en producción |
| `PYTHON_VERSION` | `3.12.8` | Misma versión que usa el CI |

Opcionales: `AUTH_USERNAME`, `AUTH_PASSWORD` y `AUTH_TOKEN` para cambiar las credenciales de demo (ver `config.py`).

## 2. Frontend en Vercel

1. Crear una cuenta en <https://vercel.com> e iniciar sesión con GitHub.
2. **Add New → Project** e importar `PDS_SWS005_TEAM2`.
3. En **Root Directory** elegir `frontend`. Vercel detecta Vite solo (build `npm run build`, salida `dist`).
4. En **Environment Variables** agregar `VITE_API_URL` = la URL de Render, **sin** `/` al final.
5. **Deploy**. El sitio queda en una URL como `https://pds-sws005-team2.vercel.app`.

`frontend/vercel.json` redirige todas las rutas a `index.html`, para que recargar la página en `/cart` o `/orders` no dé 404.

> `VITE_API_URL` se incrusta en el build. Si se cambia, hay que volver a desplegar el frontend (**Deployments → Redeploy**).

## 3. Conectar los dos

En Render: **tienda-api → Environment**, cambiar `CORS_ORIGINS` por la URL de Vercel (sin `/` final) y guardar. Render reinicia el servicio solo.

Abrir la URL de Vercel e iniciar sesión con `student` / `desingp`.

## Limitaciones del plan gratuito

- **Arranque en frío:** Render apaga el servicio tras unos 15 minutos sin uso. La primera petición después tarda unos 30–60 segundos. Conviene abrir la API un minuto antes de una demo.
- **Datos temporales:** el disco de Render no persiste. Cuando el servicio se reinicia o se vuelve a desplegar, `db.json` vuelve al contenido del repositorio y se pierden carritos y pedidos creados en la demo.
- **Un solo worker:** `render.yaml` arranca gunicorn con `--workers 1`. La base de datos vive en memoria dentro de un proceso; con más workers cada uno tendría su propia copia y los datos dejarían de coincidir.

## Despliegues automáticos

Con la configuración por defecto, cada push a `main` vuelve a desplegar el backend en Render y el frontend en Vercel. Además, Vercel crea una URL de vista previa para cada pull request. Esas URLs no están en `CORS_ORIGINS`, así que en las vistas previas las llamadas a la API fallan, salvo que se agreguen.
