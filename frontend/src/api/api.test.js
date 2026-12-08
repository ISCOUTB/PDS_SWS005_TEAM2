/**
 * Pruebas unitarias de los modulos de api: cada funcion debe llamar a la
 * ruta, con el metodo, el body y el token que espera el backend Flask.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";
import { login } from "./authApi";
import { addItem, getCart, getTotal, listPricing, removeItem } from "./cartApi";
import { changeStatus, checkout, getById, listByUser } from "./ordersApi";
import { list, listByCategory } from "./productsApi";

let fetchMock;

beforeEach(() => {
  fetchMock = vi.fn().mockResolvedValue(
    new Response("{}", { status: 200, headers: { "Content-Type": "application/json" } })
  );
  vi.stubGlobal("fetch", fetchMock);
});

function lastCall() {
  const [url, init] = fetchMock.mock.calls.at(-1);
  return {
    url,
    method: init.method,
    token: init.headers.Authorization,
    body: init.body ? JSON.parse(init.body) : undefined,
  };
}

describe("authApi", () => {
  it("login hace POST /auth con las credenciales y sin token", async () => {
    await login({ username: "student", password: "desingp" });
    expect(lastCall()).toEqual({
      url: "/auth",
      method: "POST",
      token: undefined,
      body: { username: "student", password: "desingp" },
    });
  });
});

describe("productsApi", () => {
  it("list hace GET /products con el token", async () => {
    await list("tk");
    expect(lastCall()).toMatchObject({ url: "/products", method: "GET", token: "tk" });
  });

  it("listByCategory codifica la categoria en la query", async () => {
    await listByCategory("kids & co", "tk");
    expect(lastCall().url).toBe("/products?category=kids%20%26%20co");
  });
});

describe("cartApi", () => {
  it("getCart hace GET /cart/<userId>", async () => {
    await getCart(1, "tk");
    expect(lastCall()).toMatchObject({ url: "/cart/1", method: "GET", token: "tk" });
  });

  it("addItem hace POST /cart/items con el item", async () => {
    await addItem({ user_id: 1, product_id: 5, quantity: 2 }, "tk");
    expect(lastCall()).toEqual({
      url: "/cart/items",
      method: "POST",
      token: "tk",
      body: { user_id: 1, product_id: 5, quantity: 2 },
    });
  });

  it("removeItem hace DELETE /cart/items con el item", async () => {
    await removeItem({ user_id: 1, product_id: 5 }, "tk");
    expect(lastCall()).toMatchObject({
      url: "/cart/items",
      method: "DELETE",
      body: { user_id: 1, product_id: 5 },
    });
  });

  it("getTotal hace GET /cart/<userId>/total con el pricing codificado", async () => {
    await getTotal(1, "PERCENT10", "tk");
    expect(lastCall()).toMatchObject({ url: "/cart/1/total?pricing=PERCENT10", method: "GET" });
    await getTotal(1, "A B", "tk");
    expect(lastCall().url).toBe("/cart/1/total?pricing=A%20B");
  });

  it("listPricing hace GET /pricing", async () => {
    await listPricing("tk");
    expect(lastCall()).toMatchObject({ url: "/pricing", method: "GET", token: "tk" });
  });
});

describe("ordersApi", () => {
  it("checkout hace POST /orders con user_id y pricing", async () => {
    await checkout({ user_id: 1, pricing: "REGULAR" }, "tk");
    expect(lastCall()).toEqual({
      url: "/orders",
      method: "POST",
      token: "tk",
      body: { user_id: 1, pricing: "REGULAR" },
    });
  });

  it("listByUser hace GET /orders?user_id=<id>", async () => {
    await listByUser(7, "tk");
    expect(lastCall()).toMatchObject({ url: "/orders?user_id=7", method: "GET" });
  });

  it("getById hace GET /orders/<id>", async () => {
    await getById(3, "tk");
    expect(lastCall()).toMatchObject({ url: "/orders/3", method: "GET" });
  });

  it("changeStatus hace PATCH /orders/<id> con la accion", async () => {
    await changeStatus(3, "pay", "tk");
    expect(lastCall()).toEqual({
      url: "/orders/3",
      method: "PATCH",
      token: "tk",
      body: { action: "pay" },
    });
  });
});
