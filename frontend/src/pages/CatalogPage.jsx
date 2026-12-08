import { useEffect } from "react";
import { useProducts } from "../hooks/useProducts";
import { useCart } from "../hooks/useCart";
import { useAuth } from "../context/useAuth";
import ProductCard from "../components/ProductCard";
import ErrorMessage from "../components/ErrorMessage";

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
    <main>
      <h1>Catálogo de productos</h1>

      <ErrorMessage message={error} />

      {loading && <p>Cargando productos...</p>}

      <section>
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