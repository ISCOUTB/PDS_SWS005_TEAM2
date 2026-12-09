
// Con VITE_API_URL (ver .env.example) se llama directo al Flask, que ya
// permite CORS desde http://localhost:5173. Sin esa variable las rutas son
// relativas y en desarrollo las reenvia el proxy de vite.config.js.
const BASE_URL = import.meta.env.VITE_API_URL || "";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function request(
  path,
  { method = "GET", body, token } = {}
) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token && { Authorization: token }),
    },
    body: body ? JSON.stringify(body) : undefined,
  });

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    throw new ApiError(
      data.message ?? "Error inesperado",
      res.status
    );
  }

  return data;
}
