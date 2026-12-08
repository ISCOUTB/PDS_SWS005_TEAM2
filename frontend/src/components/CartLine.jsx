export default function CartLine({ item, onRemove }) {
  if (item.available === false) {
    return (
      <article>
        <h3>Producto no disponible</h3>

        <p>
          Este producto ya no está en el catálogo. Elimínalo del carrito para
          poder confirmar la compra.
        </p>

        <p>Cantidad: {item.quantity}</p>

        <button onClick={() => onRemove(item)}>
          Eliminar
        </button>
      </article>
    );
  }

  return (
    <article>
      <h3>{item.name}</h3>

      <p>Categoría: {item.category}</p>

      <p>Cantidad: {item.quantity}</p>

      <p>Precio unitario: ${item.unit_price}</p>

      <p>Total de la línea: ${item.line_total}</p>

      <button onClick={() => onRemove(item)}>
        Eliminar
      </button>
    </article>
  );
}
