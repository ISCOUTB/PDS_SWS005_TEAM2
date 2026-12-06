export default function CartLine({ item, onRemove }) {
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