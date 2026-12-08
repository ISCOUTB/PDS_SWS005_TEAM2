// El backend tiene un unico usuario de prueba (student) y /auth solo devuelve
// el token, sin el id del usuario. Todas las operaciones (carrito, checkout,
// pedidos) usan este user_id. Por defecto es 7, el mismo de la variable
// user_id de la coleccion Postman; se puede cambiar con VITE_DEFAULT_USER_ID.
export const DEFAULT_USER_ID = String(import.meta.env.VITE_DEFAULT_USER_ID ?? "7");
