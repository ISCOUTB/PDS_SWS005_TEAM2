/**
 * Pruebas unitarias de los hooks con los modulos de api simulados (vi.mock).
 * Se revisan los estados loading / error / datos y como se desempaqueta la
 * respuesta del backend.
 */
import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as cartApi from "../api/cartApi";
import * as ordersApi from "../api/ordersApi";
import * as productsApi from "../api/productsApi";
import { useCart } from "./useCart";
import { useOrders } from "./useOrders";
import { useProducts } from "./useProducts";

vi.mock("../api/cartApi");
vi.mock("../api/ordersApi");
vi.mock("../api/productsApi");

const CARRITO = { user_id: 1, items: [], item_count: 0, subtotal: 0 };
const PEDIDO = { id: 1, status: "pending", total: 20.99 };

beforeEach(() => {
  vi.resetAllMocks();
});

function deferred() {
  let resolve;
  const promise = new Promise((r) => { resolve = r; });
  return { promise, resolve };
}

describe("useProducts", () => {
  it("sin categoria carga todos los productos", async () => {
    productsApi.list.mockResolvedValue([{ id: 1 }]);
    const { result } = renderHook(() => useProducts("tk"));
    await act(() => result.current.loadProducts());
    expect(productsApi.list).toHaveBeenCalledWith("tk");
    expect(result.current.products).toEqual([{ id: 1 }]);
  });

  it("con categoria usa el filtro", async () => {
    productsApi.listByCategory.mockResolvedValue([{ id: 5 }]);
    const { result } = renderHook(() => useProducts("tk"));
    await act(() => result.current.loadProducts("kids"));
    expect(productsApi.listByCategory).toHaveBeenCalledWith("kids", "tk");
    expect(result.current.products).toEqual([{ id: 5 }]);
  });

  it("acepta la respuesta envuelta en {products}", async () => {
    productsApi.list.mockResolvedValue({ products: [{ id: 2 }] });
    const { result } = renderHook(() => useProducts("tk"));
    await act(() => result.current.loadProducts());
    expect(result.current.products).toEqual([{ id: 2 }]);
  });

  it("marca loading mientras carga", async () => {
    const pendiente = deferred();
    productsApi.list.mockReturnValue(pendiente.promise);
    const { result } = renderHook(() => useProducts("tk"));
    act(() => { result.current.loadProducts(); });
    expect(result.current.loading).toBe(true);
    await act(async () => pendiente.resolve([]));
    expect(result.current.loading).toBe(false);
  });

  it("guarda el mensaje de error si falla", async () => {
    productsApi.list.mockRejectedValue(new Error("Unauthorized invalid token"));
    const { result } = renderHook(() => useProducts("tk"));
    await act(() => result.current.loadProducts());
    expect(result.current.error).toBe("Unauthorized invalid token");
    expect(result.current.loading).toBe(false);
  });

  it("usa un mensaje por defecto si el error no trae texto", async () => {
    productsApi.list.mockRejectedValue(new Error(""));
    const { result } = renderHook(() => useProducts("tk"));
    await act(() => result.current.loadProducts());
    expect(result.current.error).toBe("No fue posible cargar los productos.");
  });
});

describe("useCart", () => {
  it("loadCart pide el carrito del usuario y lo guarda", async () => {
    cartApi.getCart.mockResolvedValue(CARRITO);
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.loadCart());
    expect(cartApi.getCart).toHaveBeenCalledWith("1", "tk");
    expect(result.current.cart).toEqual(CARRITO);
  });

  it("loadCart guarda el error si falla", async () => {
    cartApi.getCart.mockRejectedValue(new Error("boom"));
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.loadCart());
    expect(result.current.error).toBe("boom");
    expect(result.current.loading).toBe(false);
  });

  it("addToCart desempaqueta {cart} de la respuesta", async () => {
    cartApi.addItem.mockResolvedValue({ message: "ok", cart: CARRITO });
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.addToCart({ user_id: 1, product_id: 1 }));
    expect(cartApi.addItem).toHaveBeenCalledWith({ user_id: 1, product_id: 1 }, "tk");
    expect(result.current.cart).toEqual(CARRITO);
  });

  it("addToCart deja propagar el error para que la pagina lo muestre", async () => {
    cartApi.addItem.mockRejectedValue(new Error("user_id must be an integer"));
    const { result } = renderHook(() => useCart("tk", "1"));
    await expect(act(() => result.current.addToCart({}))).rejects.toThrow("user_id must be an integer");
  });

  it("removeFromCart desempaqueta {cart} de la respuesta", async () => {
    cartApi.removeItem.mockResolvedValue({ cart: CARRITO });
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.removeFromCart({ user_id: 1, product_id: 1 }));
    expect(result.current.cart).toEqual(CARRITO);
  });

  it("loadTotal guarda el desglose de precio", async () => {
    const total = { pricing: "PERCENT10", subtotal: 100, discount: 10, total: 90 };
    cartApi.getTotal.mockResolvedValue(total);
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.loadTotal("PERCENT10"));
    expect(cartApi.getTotal).toHaveBeenCalledWith("1", "PERCENT10", "tk");
    expect(result.current.total).toEqual(total);
  });

  it.each([
    [[{ code: "REGULAR" }], [{ code: "REGULAR" }]],
    [{ pricing: [{ code: "KIDS20" }] }, [{ code: "KIDS20" }]],
    [{}, []],
  ])("loadPricing normaliza la respuesta %j", async (respuesta, esperado) => {
    cartApi.listPricing.mockResolvedValue(respuesta);
    const { result } = renderHook(() => useCart("tk", "1"));
    await act(() => result.current.loadPricing());
    expect(result.current.pricing).toEqual(esperado);
  });
});

describe("useOrders", () => {
  it("createOrder guarda el pedido y devuelve la respuesta", async () => {
    ordersApi.checkout.mockResolvedValue({ message: "Order created", order: PEDIDO });
    const { result } = renderHook(() => useOrders("tk", "1"));
    let respuesta;
    await act(async () => { respuesta = await result.current.createOrder({ user_id: 1 }); });
    expect(respuesta.message).toBe("Order created");
    expect(result.current.order).toEqual(PEDIDO);
  });

  it("createOrder guarda el error y lo vuelve a lanzar", async () => {
    ordersApi.checkout.mockRejectedValue(new Error("Cart is empty"));
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(async () => {
      await expect(result.current.createOrder({ user_id: 1 })).rejects.toThrow("Cart is empty");
    });
    expect(result.current.error).toBe("Cart is empty");
    expect(result.current.loading).toBe(false);
  });

  it.each([
    [[PEDIDO], [PEDIDO]],
    [{ orders: [PEDIDO] }, [PEDIDO]],
  ])("loadOrders normaliza la respuesta %j", async (respuesta, esperado) => {
    ordersApi.listByUser.mockResolvedValue(respuesta);
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(() => result.current.loadOrders());
    expect(ordersApi.listByUser).toHaveBeenCalledWith("1", "tk");
    expect(result.current.orders).toEqual(esperado);
  });

  it("loadOrders guarda el error si falla", async () => {
    ordersApi.listByUser.mockRejectedValue(new Error("user_id must be an integer"));
    const { result } = renderHook(() => useOrders("tk", null));
    await act(() => result.current.loadOrders());
    expect(result.current.error).toBe("user_id must be an integer");
  });

  it("loadOrder consulta un pedido por id", async () => {
    ordersApi.getById.mockResolvedValue(PEDIDO);
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(() => result.current.loadOrder(1));
    expect(ordersApi.getById).toHaveBeenCalledWith(1, "tk");
    expect(result.current.order).toEqual(PEDIDO);
  });

  it("loadOrder guarda el error si no existe", async () => {
    ordersApi.getById.mockRejectedValue(new Error("Order not found"));
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(() => result.current.loadOrder(99));
    expect(result.current.error).toBe("Order not found");
  });

  it("updateStatus guarda el pedido actualizado", async () => {
    ordersApi.changeStatus.mockResolvedValue({ order: { ...PEDIDO, status: "paid" } });
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(() => result.current.updateStatus(1, "pay"));
    expect(ordersApi.changeStatus).toHaveBeenCalledWith(1, "pay", "tk");
    expect(result.current.order.status).toBe("paid");
  });

  it("updateStatus guarda el error y lo vuelve a lanzar", async () => {
    ordersApi.changeStatus.mockRejectedValue(new Error("Cannot ship an order in state pending"));
    const { result } = renderHook(() => useOrders("tk", "1"));
    await act(async () => {
      await expect(result.current.updateStatus(1, "ship")).rejects.toThrow("Cannot ship");
    });
    await waitFor(() => expect(result.current.error).toBe("Cannot ship an order in state pending"));
  });
});
