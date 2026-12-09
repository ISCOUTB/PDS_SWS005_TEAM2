/**
 * Pruebas unitarias de los componentes de presentacion.
 *
 * Las pruebas con prefijo F4 y F6 son de regresion de hallazgos ya
 * corregidos (ver frontend/PRUEBAS.md).
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import CartLine from "./CartLine";
import ErrorMessage from "./ErrorMessage";
import OrderActions from "./OrderActions";
import PricingSelect from "./PricingSelect";
import ProductCard from "./ProductCard";

const PRODUCTO = { id: 1, name: "T-Shirt", price: 20.99, category: "men" };

const LINEA = {
  product_id: 1, name: "T-Shirt", category: "men", unit_price: 20.99,
  quantity: 2, line_total: 41.98, available: true,
};

const LINEA_NO_DISPONIBLE = {
  product_id: 999, name: null, category: null, unit_price: null,
  quantity: 2, line_total: null, available: false,
};

describe("ProductCard", () => {
  it("muestra nombre, categoria y precio", () => {
    render(<ProductCard product={PRODUCTO} onAdd={() => {}} />);
    expect(screen.getByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
    expect(screen.getByText("men")).toBeInTheDocument();
    expect(screen.getByText("$20.99")).toBeInTheDocument();
  });

  it("llama a onAdd con el producto al hacer clic en agregar", async () => {
    const onAdd = vi.fn();
    render(<ProductCard product={PRODUCTO} onAdd={onAdd} />);
    await userEvent.click(screen.getByRole("button", { name: "Agregar al carrito" }));
    expect(onAdd).toHaveBeenCalledWith(PRODUCTO);
  });
});

describe("CartLine", () => {
  it("muestra los datos de la linea", () => {
    render(<CartLine item={LINEA} onRemove={() => {}} />);
    expect(screen.getByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
    expect(screen.getByText("Cantidad: 2")).toBeInTheDocument();
    expect(screen.getByText("Precio unitario: $20.99")).toBeInTheDocument();
    expect(screen.getByText("Total de la línea: $41.98")).toBeInTheDocument();
  });

  it("llama a onRemove con la linea al hacer clic en eliminar", async () => {
    const onRemove = vi.fn();
    render(<CartLine item={LINEA} onRemove={onRemove} />);
    await userEvent.click(screen.getByRole("button", { name: "Eliminar" }));
    expect(onRemove).toHaveBeenCalledWith(LINEA);
  });

  it("una linea no disponible se puede eliminar", async () => {
    const onRemove = vi.fn();
    render(<CartLine item={LINEA_NO_DISPONIBLE} onRemove={onRemove} />);
    await userEvent.click(screen.getByRole("button", { name: "Eliminar" }));
    expect(onRemove).toHaveBeenCalledWith(LINEA_NO_DISPONIBLE);
  });

  // F6 (corregido): antes la linea se pintaba sin nombre y con "$" vacio.
  it("F6: una linea no disponible lo indica y no muestra montos vacios", () => {
    render(<CartLine item={LINEA_NO_DISPONIBLE} onRemove={() => {}} />);
    expect(screen.getByRole("heading", { name: "Producto no disponible" })).toBeInTheDocument();
    expect(screen.getByText(/ya no está en el catálogo/)).toBeInTheDocument();
    expect(screen.getByText("Cantidad: 2")).toBeInTheDocument();
    expect(screen.queryByText(/\$/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Categoría|Precio unitario|Total de la línea/)).not.toBeInTheDocument();
  });

  it("una linea sin el campo available se muestra normal", () => {
    const sinCampo = { ...LINEA };
    delete sinCampo.available;
    render(<CartLine item={sinCampo} onRemove={() => {}} />);
    expect(screen.getByRole("heading", { name: "T-Shirt" })).toBeInTheDocument();
  });
});

describe("ErrorMessage", () => {
  it("no renderiza nada sin mensaje", () => {
    const { container } = render(<ErrorMessage message="" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("muestra el mensaje como alerta", () => {
    render(<ErrorMessage message="Cart is empty" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Cart is empty");
  });
});

describe("OrderActions", () => {
  it.each([
    ["pending", ["Pagar", "Cancelar"]],
    ["shipped", ["Entregar"]],
  ])("en estado %s ofrece %j", (status, acciones) => {
    render(<OrderActions status={status} onAction={() => {}} />);
    const botones = screen.getAllByRole("button").map((b) => b.textContent);
    expect(botones).toEqual(acciones);
  });

  // F4 (corregido): el backend permite paid -> cancel (orders/states.py) y
  // antes la UI solo ofrecia ship.
  it("F4: en estado paid ofrece ship y cancel, como permite el backend", () => {
    render(<OrderActions status="paid" onAction={() => {}} />);
    const botones = screen.getAllByRole("button").map((b) => b.textContent);
    expect(botones).toEqual(["Enviar", "Cancelar"]);
  });

  it.each(["delivered", "cancelled", "desconocido"])(
    "en estado %s no ofrece acciones",
    (status) => {
      render(<OrderActions status={status} onAction={() => {}} />);
      expect(screen.queryByRole("button")).not.toBeInTheDocument();
      expect(screen.getByText("No hay acciones disponibles para este pedido.")).toBeInTheDocument();
    }
  );

  it("llama a onAction con la accion elegida", async () => {
    const onAction = vi.fn();
    render(<OrderActions status="pending" onAction={onAction} />);
    await userEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(onAction).toHaveBeenCalledWith("cancel");
  });
});

describe("PricingSelect", () => {
  const OPCIONES = [
    { code: "REGULAR", description: "Precio normal" },
    { code: "PERCENT10", description: "10% de descuento" },
  ];

  it("lista las opciones con su descripcion y marca la seleccionada", () => {
    render(<PricingSelect pricing={OPCIONES} selectedPricing="PERCENT10" onChange={() => {}} />);
    const select = screen.getByLabelText("Tipo de precio:");
    expect(screen.getAllByRole("option").map((o) => o.textContent))
      .toEqual(["Precio normal", "10% de descuento"]);
    expect(select).toHaveValue("PERCENT10");
  });

  it("llama a onChange con el codigo elegido", async () => {
    const onChange = vi.fn();
    render(<PricingSelect pricing={OPCIONES} selectedPricing="REGULAR" onChange={onChange} />);
    await userEvent.selectOptions(screen.getByLabelText("Tipo de precio:"), "PERCENT10");
    expect(onChange).toHaveBeenCalledWith("PERCENT10");
  });

  it("sin opciones el select queda vacio", () => {
    render(<PricingSelect pricing={[]} selectedPricing="REGULAR" onChange={() => {}} />);
    expect(screen.queryAllByRole("option")).toHaveLength(0);
  });
});
