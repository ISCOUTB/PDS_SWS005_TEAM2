

import "./CartLine.css";

export default function CartLine({ item, onRemove }) {
  if (item.available === false) {
    return (
      <article className="cart-line cart-line-unavailable">
        <div>
          <h3>Producto no disponible</h3>

          <p>
            Este producto ya no está en el catálogo. Elimínalo del carrito
            para poder confirmar la compra.
          </p>

          <p>Cantidad: {item.quantity}</p>
        </div>

        <button
          className="cart-remove-button"
          onClick={() => onRemove(item)}
        >
          Eliminar
        </button>
      </article>
    );
  }

  return (
    <article className="cart-line">
      <div>
        <h3>{item.name}</h3>

        <p>Categoría: {item.category}</p>

        <p>Cantidad: {item.quantity}</p>

        <p>Precio unitario: ${item.unit_price}</p>

        <p className="cart-line-total">
          Total de la línea: ${item.line_total}
        </p>
      </div>

      <button
        className="cart-remove-button"
        onClick={() => onRemove(item)}
      >
        Eliminar
      </button>
    </article>
  );
}


