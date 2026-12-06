import "./ProductCard.css";

export default function ProductCard({ product, onAdd }) {
  return (
    <article className="product-card">
      <div>
        <h3>{product.name}</h3>

        <span className="product-category">
          {product.category}
        </span>

        <p className="product-price">
          ${Number(product.price).toFixed(2)}
        </p>
      </div>

      <button
        className="product-add-button"
        onClick={() => onAdd(product)}
      >
        Agregar al carrito
      </button>
    </article>
  );
}
