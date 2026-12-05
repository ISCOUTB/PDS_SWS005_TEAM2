export default function ProductCard({ product, onAdd }) {
  return (
    <article>
      <h3>{product.name}</h3>

      <p>Categoría: {product.category}</p>

      <p>Precio: ${product.price}</p>

      <button onClick={() => onAdd(product)}>
        Agregar al carrito
      </button>
    </article>
  );
}