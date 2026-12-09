
import { useEffect } from "react";
import { useProducts } from "../hooks/useProducts";
import { useCart } from "../hooks/useCart";
import { useAuth } from "../context/useAuth";
import ProductCard from "../components/ProductCard";
import ErrorMessage from "../components/ErrorMessage";
import "./CatalogPage.css";

export default function CatalogPage() {
  const { token, userId } = useAuth();
  const { products, loading, error, loadProducts } = useProducts(token);
  const { addToCart } = useCart(token, userId);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  async function handleAdd(product) {
    try {
      await addToCart({
        user_id: Number(userId),
        product_id: product.id,
        quantity: 1,
      });

      alert("Producto agregado al carrito.");
    } catch (err) {
      alert(err.message || "No fue posible agregar el producto.");
    }
  }

  return (
    <main className="catalog-page">
      <header className="catalog-header">
        <h1>Catálogo de productos</h1>
        <p>Explora nuestros productos y encuentra lo que necesitas.</p>
      </header>

      <ErrorMessage message={error} />

      {loading && (
        <p className="catalog-loading">Cargando productos...</p>
      )}

      {!loading && !error && products.length === 0 && (
        <p>No hay productos disponibles.</p>
      )}

      <section className="catalog-grid">
        {products.map((product) => (
          <ProductCard
            key={product.id}
            product={product}
            onAdd={handleAdd}
          />
        ))}
      </section>
    </main>
  );
}
