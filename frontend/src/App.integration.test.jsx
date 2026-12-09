/**
 * Pruebas de integracion de la app completa:
 * rutas -> paginas -> hooks -> api -> client -> backend falso (fetch).
 *
 * El backend falso (src/test/fakeBackend.js) aplica las mismas reglas que
 * el Flask. Las pruebas con prefijo F1, F2, F4 y F5 son de regresion de
 * hallazgos ya corregidos (ver frontend/PRUEBAS.md).
 */
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { DEFAULT_USER_ID } from "./config";
import { AuthProvider } from "./context/AuthContext";
import { AuthContext } from "./context/useAuth";
import CartPage from "./pages/CartPage";
import CheckoutPage from "./pages/CheckoutPage";
import { installFakeBackend, startSession, TOKEN } from "./test/fakeBackend";

function renderApp(ruta = "/") {
  window.history.pushState({}, "", ruta);
  return render(
    <AuthProvider>
      <App />
    </AuthProvider>
  );
}

const CARRITO_CON_TSHIRT = { carts: [{ user_id: 1, product_id: 1, quantity: 2 }] };

/** Pagina suelta con un contexto de sesion sin userId (caso defensivo). */
function renderSinUsuario(pagina) {
  return render(
    <AuthContext.Provider value={{ token: TOKEN, userId: null, isAuthenticated: true }}>
      {pagina}
    </AuthContext.Provider>
  );
}

// ------------------------------------------------------------ Rutas y sesion

describe("rutas privadas y sesion", () => {
  it.each(["/", "/cart", "/checkout", "/orders"])(
    "sin sesion, %s redirige al login",
    (ruta) => {
      installFakeBackend();
      renderApp(ruta);
      expect(screen.getByRole("heading", { name: "Tienda Online" })).toBeInTheDocument();
      expect(window.location.pathname).toBe("/login");
    }
  );

  it("con sesion muestra el menu y el catalogo", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/");
    expect(screen.getByRole("link", { name: "Carrito" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
  });

  it("cerrar sesion limpia la sesion y vuelve al login", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/");
    await userEvent.click(screen.getByRole("button", { name: "Cerrar sesión" }));
    expect(await screen.findByRole("heading", { name: "Tienda Online" })).toBeInTheDocument();
    expect(sessionStorage.getItem("token")).toBeNull();
  });
});

// -------------------------------------------------------------------- Login

describe("LoginPage", () => {
  it("con credenciales correctas guarda el token y navega al inicio", async () => {
    const backend = installFakeBackend();
    // jsdom no implementa la navegacion de window.location.href y lo reporta por consola
    vi.spyOn(console, "error").mockImplementation(() => {});
    renderApp("/login");
    await userEvent.type(screen.getByLabelText("Usuario"), "student");
    await userEvent.type(screen.getByLabelText("Contraseña"), "desingp");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));
    await waitFor(() => expect(sessionStorage.getItem("token")).toBe(TOKEN));
    expect(sessionStorage.getItem("user_id")).toBe(DEFAULT_USER_ID);
    expect(backend.calls[0]).toEqual({
      method: "POST", path: "/auth", body: { username: "student", password: "desingp" },
    });
  });

  it("con credenciales incorrectas muestra el error y no guarda sesion", async () => {
    installFakeBackend();
    renderApp("/login");
    await userEvent.type(screen.getByLabelText("Usuario"), "student");
    await userEvent.type(screen.getByLabelText("Contraseña"), "mala");
    await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("unauthorized");
    expect(sessionStorage.getItem("token")).toBeNull();
    expect(screen.getByRole("button", { name: "Ingresar" })).toBeEnabled();
  });

  it("los campos son obligatorios", () => {
    installFakeBackend();
    renderApp("/login");
    expect(screen.getByLabelText("Usuario")).toBeRequired();
    expect(screen.getByLabelText("Contraseña")).toBeRequired();
  });
});

// ----------------------------------------------------------------- Catalogo

describe("CatalogPage", () => {
  it("lista los productos del backend", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/");
    expect(await screen.findByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Socks" })).toBeInTheDocument();
  });

  it("muestra el error si el token no es valido", async () => {
    installFakeBackend();
    sessionStorage.setItem("token", "vencido");
    renderApp("/");
    expect(await screen.findByRole("alert")).toHaveTextContent("Unauthorized");
  });

  // F2 (corregido): antes CatalogPage no enviaba user_id y el backend respondia
  // 400 "user_id must be an integer".
  it("F2: agregar al carrito envia user_id y muestra la confirmacion", async () => {
    const backend = installFakeBackend();
    startSession({ userId: 1 });
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    renderApp("/");
    const tarjeta = (await screen.findByRole("heading", { name: "T-Shirt" })).closest("article");
    await userEvent.click(within(tarjeta).getByRole("button", { name: "Agregar al carrito" }));
    await waitFor(() => expect(alertSpy).toHaveBeenCalled());
    expect(alertSpy).toHaveBeenCalledWith("Producto agregado al carrito.");
    expect(backend.state.carts).toEqual([{ user_id: 1, product_id: 1, quantity: 1 }]);
  });

  it("si agregar falla muestra el error en un alert", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    renderApp("/");
    const tarjeta = (await screen.findByRole("heading", { name: "T-Shirt" })).closest("article");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await userEvent.click(within(tarjeta).getByRole("button", { name: "Agregar al carrito" }));
    await waitFor(() => expect(alertSpy).toHaveBeenCalledWith("Failed to fetch"));
  });
});

// ------------------------------------------------------------------ Carrito

describe("CartPage", () => {
  it("muestra las lineas del carrito del usuario", async () => {
    installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    renderApp("/cart");
    expect(await screen.findByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
    expect(screen.getByText("Total de la línea: $41.98")).toBeInTheDocument();
  });

  it("con el carrito vacio lo indica", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/cart");
    expect(await screen.findByText("Tu carrito está vacío.")).toBeInTheDocument();
  });

  it("eliminar quita la linea en el backend y en pantalla", async () => {
    const backend = installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    renderApp("/cart");
    await userEvent.click(await screen.findByRole("button", { name: "Eliminar" }));
    expect(await screen.findByText("Tu carrito está vacío.")).toBeInTheDocument();
    expect(backend.calls.at(-1)).toEqual({
      method: "DELETE", path: "/cart/items", body: { user_id: 1, product_id: 1 },
    });
  });

  it("(defensivo) sin userId en el contexto avisa y no consulta el carrito", () => {
    const backend = installFakeBackend(CARRITO_CON_TSHIRT);
    renderSinUsuario(<CartPage />);
    expect(screen.getByText("No se ha podido identificar al usuario.")).toBeInTheDocument();
    expect(backend.calls.filter((c) => c.path.startsWith("/cart"))).toEqual([]);
  });

  it("si eliminar falla muestra el error del backend en un alert", async () => {
    const backend = installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    renderApp("/cart");
    const boton = await screen.findByRole("button", { name: "Eliminar" });
    backend.state.carts = []; // otra pestana ya lo quito
    await userEvent.click(boton);
    await waitFor(() => expect(alertSpy).toHaveBeenCalledWith("Product not in cart"));
  });
});

// ----------------------------------------------------------------- Checkout

describe("CheckoutPage", () => {
  it("carga las modalidades de precio al pedirlas", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/checkout");
    expect(screen.queryAllByRole("option")).toHaveLength(0);
    await userEvent.click(screen.getByRole("button", { name: "Cargar modalidades de precio" }));
    expect(await screen.findByRole("option", { name: "Precio normal" })).toBeInTheDocument();
  });

  it("confirma el pedido con el pricing elegido y vacia el carrito", async () => {
    const backend = installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    renderApp("/checkout");
    await userEvent.click(screen.getByRole("button", { name: "Cargar modalidades de precio" }));
    await userEvent.selectOptions(
      await screen.findByLabelText("Tipo de precio:"),
      await screen.findByRole("option", { name: /10% de descuento/ })
    );
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    expect(await screen.findByText("Order created")).toBeInTheDocument();
    expect(backend.state.orders[0]).toMatchObject({
      user_id: 1, pricing: "PERCENT10", subtotal: 41.98, discount: 4.2, total: 37.78,
    });
    expect(backend.state.carts).toEqual([]);
  });

  it("muestra el error del backend si el carrito esta vacio", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/checkout");
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    const alertas = await screen.findAllByRole("alert");
    expect(alertas.map((a) => a.textContent)).toContain("Cart is empty");
  });

  it("(defensivo) sin userId en el contexto no llama al backend y avisa", async () => {
    const backend = installFakeBackend(CARRITO_CON_TSHIRT);
    renderSinUsuario(<CheckoutPage />);
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    expect(screen.getByText("No se ha podido identificar al usuario.")).toBeInTheDocument();
    expect(backend.calls.filter((c) => c.path === "/orders")).toEqual([]);
  });

  // F5 (corregido): antes el exito se pintaba con ErrorMessage (rojo, role="alert").
  it("F5: el mensaje de pedido creado se muestra como estado, no como error", async () => {
    installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    renderApp("/checkout");
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Order created");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("F5: un error del backend se muestra una sola vez", async () => {
    installFakeBackend();
    startSession({ userId: 1 });
    renderApp("/checkout");
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Cart is empty");
    expect(screen.getAllByText("Cart is empty")).toHaveLength(1);
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("F5: un nuevo intento borra el mensaje de exito anterior", async () => {
    installFakeBackend(CARRITO_CON_TSHIRT);
    startSession({ userId: 1 });
    renderApp("/checkout");
    const confirmar = screen.getByRole("button", { name: "Confirmar pedido" });
    await userEvent.click(confirmar);
    expect(await screen.findByRole("status")).toBeInTheDocument();
    await userEvent.click(confirmar); // el carrito ya quedo vacio
    expect(await screen.findByRole("alert")).toHaveTextContent("Cart is empty");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });
});

// ------------------------------------------------------------------ Pedidos

describe("OrdersPage", () => {
  const CON_PEDIDO = {
    orders: [{
      id: 1, user_id: 1, items: [], pricing: "REGULAR", subtotal: 41.98,
      discount: 0, total: 41.98, status: "pending", created_at: "2026-12-08T10:00:00",
    }],
  };

  it("lista los pedidos del usuario con estado, total y descuento", async () => {
    installFakeBackend(CON_PEDIDO);
    startSession({ userId: 1 });
    renderApp("/orders");
    expect(await screen.findByRole("heading", { name: "Pedido #1" })).toBeInTheDocument();
    expect(screen.getByText("Estado: pending")).toBeInTheDocument();
    expect(screen.getByText("Total: $41.98")).toBeInTheDocument();
  });

  it("recorre el ciclo pay -> ship -> deliver desde los botones", async () => {
    const backend = installFakeBackend(CON_PEDIDO);
    startSession({ userId: 1 });
    renderApp("/orders");
    for (const [accion, estado] of [["Pagar", "paid"], ["Enviar", "shipped"], ["Entregar", "delivered"]]) {
      await userEvent.click(await screen.findByRole("button", { name: accion }));
      expect(await screen.findByText(`Estado: ${estado}`)).toBeInTheDocument();
    }
    expect(screen.getByText("No hay acciones disponibles para este pedido.")).toBeInTheDocument();
    expect(backend.state.orders[0].status).toBe("delivered");
  });

  it("F4: cancelar un pedido pagado desde los botones", async () => {
    const backend = installFakeBackend(CON_PEDIDO);
    startSession({ userId: 1 });
    renderApp("/orders");
    await userEvent.click(await screen.findByRole("button", { name: "Pagar" }));
    expect(await screen.findByText("Estado: paid")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(await screen.findByText("Estado: cancelled")).toBeInTheDocument();
    expect(backend.state.orders[0].status).toBe("cancelled");
  });

  it("cancelar un pedido pendiente", async () => {
    installFakeBackend(CON_PEDIDO);
    startSession({ userId: 1 });
    renderApp("/orders");
    await userEvent.click(await screen.findByRole("button", { name: "Cancelar" }));
    expect(await screen.findByText("Estado: cancelled")).toBeInTheDocument();
  });

  it("si la transicion ya no es valida muestra el 409 del backend en un alert", async () => {
    const backend = installFakeBackend(CON_PEDIDO);
    startSession({ userId: 1 });
    const alertSpy = vi.spyOn(window, "alert").mockImplementation(() => {});
    renderApp("/orders");
    const boton = await screen.findByRole("button", { name: "Pagar" });
    backend.state.orders[0].status = "cancelled"; // lo cancelaron desde otra pestana
    await userEvent.click(boton);
    await waitFor(() =>
      expect(alertSpy).toHaveBeenCalledWith("Cannot pay an order in state cancelled")
    );
  });
});

// ------------------------------------------------- Flujo completo (F1 + F2)

describe("flujo de compra completo desde la interfaz", () => {
  // F1 (corregido): antes, tras un login real no habia userId y el carrito
  // decia que no identificaba al usuario.
  it("F1: tras iniciar sesion, el carrito identifica al usuario por defecto", async () => {
    installFakeBackend({
      carts: [{ user_id: Number(DEFAULT_USER_ID), product_id: 1, quantity: 2 }],
    });
    sessionStorage.setItem("token", TOKEN); // exactamente lo que deja el login actual
    renderApp("/cart");
    expect(screen.queryByText("No se ha podido identificar al usuario.")).not.toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
  });

  // F1 + F2: login -> agregar -> carrito -> checkout -> pedidos, sin datos sembrados.
  it("F1/F2: un usuario puede comprar de punta a punta", async () => {
    const backend = installFakeBackend();
    sessionStorage.setItem("token", TOKEN);
    vi.spyOn(window, "alert").mockImplementation(() => {});
    renderApp("/");

    const tarjeta = (await screen.findByRole("heading", { name: "T-Shirt" })).closest("article");
    await userEvent.click(within(tarjeta).getByRole("button", { name: "Agregar al carrito" }));
    await waitFor(() => expect(backend.state.carts).toHaveLength(1));

    await userEvent.click(screen.getByRole("link", { name: "Finalizar compra" }));
    await userEvent.click(screen.getByRole("button", { name: "Confirmar pedido" }));
    expect(await screen.findByText("Order created")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("link", { name: "Mis pedidos" }));
    expect(await screen.findByRole("heading", { name: "Pedido #1" })).toBeInTheDocument();
    expect(backend.state.orders[0].user_id).toBe(Number(DEFAULT_USER_ID));
  });
});
