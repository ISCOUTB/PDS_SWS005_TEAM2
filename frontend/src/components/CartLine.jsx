export default function CartLine({ item, onRemove }) {
  // el backend marca available=false cuando el producto ya no existe en el
  // catalogo: no hay nombre ni precios, solo se ofrece quitarlo
  if (item.available === false) {
    return (
      <article>
        <h3>Producto no disponible</h3>

        <p>
          Este producto ya no está en el catálogo
          (id {item.product_id}, cantidad {item.quantity}).
        </p>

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