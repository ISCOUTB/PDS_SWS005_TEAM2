/**
 * Pruebas unitarias de api/client.js: el unico punto que habla con fetch.
 */
import { describe, expect, it, vi } from "vitest";
import { ApiError, request } from "./client";

function stubFetch(response) {
  const fetchMock = vi.fn().mockResolvedValue(response);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const jsonResponse = (status, body) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

describe("request", () => {
  it("hace GET por defecto, sin body y con Content-Type json", async () => {
    const fetchMock = stubFetch(jsonResponse(200, []));
    await request("/products");
    expect(fetchMock).toHaveBeenCalledWith("/products", {
      method: "GET",
      headers: { "Content-Type": "application/json" },
      body: undefined,
    });
  });

  it("envia el token en Authorization solo cuando existe", async () => {
    const fetchMock = stubFetch(jsonResponse(200, {}));
    await request("/cart/1", { token: "abc" });
    expect(fetchMock.mock.calls[0][1].headers).toEqual({
      "Content-Type": "application/json",
      Authorization: "abc",
    });
  });

  it("serializa el body a JSON", async () => {
    const fetchMock = stubFetch(jsonResponse(201, {}));
    await request("/cart/items", { method: "POST", body: { product_id: 1 } });
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      method: "POST",
      body: '{"product_id":1}',
    });
  });

  it("devuelve el json de la respuesta cuando es exitosa", async () => {
    stubFetch(jsonResponse(200, { token: "abcd12345" }));
    await expect(request("/auth")).resolves.toEqual({ token: "abcd12345" });
  });

  it("devuelve un objeto vacio si la respuesta exitosa no es json", async () => {
    stubFetch(new Response("", { status: 200 }));
    await expect(request("/algo")).resolves.toEqual({});
  });

  it("lanza ApiError con el mensaje y el status del backend", async () => {
    stubFetch(jsonResponse(400, { message: "Cart is empty" }));
    const error = await request("/orders", { method: "POST" }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ name: "ApiError", message: "Cart is empty", status: 400 });
  });

  it("usa 'Error inesperado' si el error no trae mensaje json", async () => {
    stubFetch(new Response("<html>", { status: 500 }));
    const error = await request("/products").catch((e) => e);
    expect(error).toMatchObject({ message: "Error inesperado", status: 500 });
  });

  it("F3: con VITE_API_URL llama directo a esa URL", async () => {
    vi.stubEnv("VITE_API_URL", "http://127.0.0.1:5000");
    vi.resetModules();
    try {
      const { request: requestConUrl } = await import("./client");
      const fetchMock = stubFetch(jsonResponse(200, []));
      await requestConUrl("/cart/7", { token: "tk" });
      expect(fetchMock.mock.calls[0][0]).toBe("http://127.0.0.1:5000/cart/7");
    } finally {
      vi.unstubAllEnvs();
      vi.resetModules();
    }
  });

  it("propaga el error de red tal cual", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(request("/products")).rejects.toThrow("Failed to fetch");
  });
});
