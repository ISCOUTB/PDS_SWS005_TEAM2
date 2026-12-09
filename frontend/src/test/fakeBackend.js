/**
 * Backend falso para las pruebas de integracion del frontend.
 *
 * Reemplaza `fetch` y responde como el Flask del proyecto: mismas rutas,
 * mismo token, mismas validaciones (user_id entero, cantidades, monto
 * minimo, transiciones de estado) y los mismos mensajes de error. Asi las
 * pruebas recorren pagina -> hook -> api -> client sin levantar el backend.
 */
import { vi } from "vitest";

export const TOKEN = "abcd12345";

const PRODUCTS = [
  { id: 1, name: "T-Shirt", price: 20.99, category: "men" },
  { id: 5, name: "Socks", price: 7.99, category: "kids" },
];

const PRICING = [
  { code: "REGULAR", description: "Precio normal" },
  { code: "PERCENT10", description: "10% de descuento en todo el carrito" },
];

const TRANSITIONS = {
  pending: { pay: "paid", cancel: "cancelled" },
  paid: { ship: "shipped", cancel: "cancelled" },
  shipped: { deliver: "delivered" },
  delivered: {},
  cancelled: {},
};

const round = (n) => Math.round(n * 100) / 100;

function json(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function asInt(value, field) {
  if (typeof value === "boolean" || (typeof value === "number" && !Number.isInteger(value))) {
    throw new HttpError(400, `${field} must be an integer`);
  }
  const n = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isInteger(n)) {
    throw new HttpError(400, `${field} must be an integer`);
  }
  return n;
}

export function createFakeBackend({ carts = [], orders = [] } = {}) {
  const state = {
    carts: structuredClone(carts),
    orders: structuredClone(orders),
  };
  const calls = [];

  function cartView(userId) {
    const items = state.carts
      .filter((c) => c.user_id === userId)
      .map((c) => {
        const p = PRODUCTS.find((x) => x.id === c.product_id);
        return {
          product_id: c.product_id,
          name: p.name,
          category: p.category,
          unit_price: p.price,
          quantity: c.quantity,
          line_total: round(p.price * c.quantity),
          available: true,
        };
      });
    return {
      user_id: userId,
      items,
      item_count: items.reduce((a, i) => a + i.quantity, 0),
      subtotal: round(items.reduce((a, i) => a + i.line_total, 0)),
    };
  }

  function handle(method, url, body) {
    const path = url.pathname;

    if (method === "POST" && path === "/auth") {
      if (body?.username === "student" && body?.password === "desingp") {
        return json(200, { token: TOKEN });
      }
      return json(401, { message: "unauthorized" });
    }

    if (method === "GET" && path === "/products") {
      const category = url.searchParams.get("category");
      return json(200, category ? PRODUCTS.filter((p) => p.category === category) : PRODUCTS);
    }

    if (method === "GET" && path === "/pricing") return json(200, PRICING);

    let m = path.match(/^\/cart\/(\d+)$/);
    if (method === "GET" && m) return json(200, cartView(Number(m[1])));

    if (path === "/cart/items" && method === "POST") {
      const userId = asInt(body?.user_id, "user_id");
      const productId = asInt(body?.product_id, "product_id");
      const quantity = asInt(body?.quantity ?? 1, "quantity");
      if (!PRODUCTS.some((p) => p.id === productId)) throw new HttpError(404, "Product not found");
      const existing = state.carts.find((c) => c.user_id === userId && c.product_id === productId);
      if (existing) existing.quantity += quantity;
      else state.carts.push({ user_id: userId, product_id: productId, quantity });
      return json(201, { message: "Product added to cart", cart: cartView(userId) });
    }

    if (path === "/cart/items" && method === "DELETE") {
      const userId = asInt(body?.user_id, "user_id");
      const productId = asInt(body?.product_id, "product_id");
      const before = state.carts.length;
      state.carts = state.carts.filter((c) => !(c.user_id === userId && c.product_id === productId));
      if (state.carts.length === before) throw new HttpError(404, "Product not in cart");
      return json(200, { message: "Product removed from cart", cart: cartView(userId) });
    }

    if (method === "POST" && path === "/orders") {
      const userId = asInt(body?.user_id, "user_id");
      const cart = cartView(userId);
      if (cart.items.length === 0) throw new HttpError(400, "Cart is empty");
      if (cart.subtotal < 10) throw new HttpError(400, "Minimum order amount is 10.0");
      const code = (body?.pricing || "REGULAR").toUpperCase();
      const discount = code === "PERCENT10" ? round(cart.subtotal * 0.1) : 0;
      const order = {
        id: state.orders.reduce((a, o) => Math.max(a, o.id), 0) + 1,
        user_id: userId,
        items: cart.items,
        pricing: code,
        subtotal: cart.subtotal,
        discount,
        total: round(cart.subtotal - discount),
        status: "pending",
        created_at: "2026-12-08T10:00:00",
      };
      state.orders.push(order);
      state.carts = state.carts.filter((c) => c.user_id !== userId);
      return json(201, { message: "Order created", order });
    }

    if (method === "GET" && path === "/orders") {
      const userId = asInt(url.searchParams.get("user_id"), "user_id");
      return json(200, state.orders.filter((o) => o.user_id === userId).reverse());
    }

    m = path.match(/^\/orders\/(\d+)$/);
    if (m) {
      const order = state.orders.find((o) => o.id === Number(m[1]));
      if (!order) throw new HttpError(404, "Order not found");
      if (method === "GET") return json(200, order);
      if (method === "PATCH") {
        const next = TRANSITIONS[order.status][body?.action];
        if (!next) throw new HttpError(409, `Cannot ${body?.action} an order in state ${order.status}`);
        order.status = next;
        return json(200, { message: "Order status updated", order });
      }
    }

    // lo que no es una ruta del backend: lo que haria el dev server de Vite
    return new Response("<!doctype html><html></html>", {
      status: 404,
      headers: { "Content-Type": "text/html" },
    });
  }

  const fetchMock = vi.fn(async (input, init = {}) => {
    const url = new URL(String(input), "http://localhost");
    const method = (init.method || "GET").toUpperCase();
    const body = init.body ? JSON.parse(init.body) : undefined;
    calls.push({ method, path: url.pathname + url.search, body });

    if (url.pathname !== "/auth" && init.headers?.Authorization !== TOKEN) {
      return json(401, { message: "Unauthorized access token not found" });
    }
    try {
      return handle(method, url, body);
    } catch (err) {
      if (err instanceof HttpError) return json(err.status, { message: err.message });
      throw err;
    }
  });

  return { fetch: fetchMock, state, calls };
}

/** Instala el backend falso como `fetch` global y lo devuelve. */
export function installFakeBackend(seed) {
  const backend = createFakeBackend(seed);
  vi.stubGlobal("fetch", backend.fetch);
  return backend;
}

/** Deja la sesion como si el usuario ya hubiera iniciado sesion. */
export function startSession({ userId } = {}) {
  sessionStorage.setItem("token", TOKEN);
  if (userId !== undefined) sessionStorage.setItem("user_id", String(userId));
}
