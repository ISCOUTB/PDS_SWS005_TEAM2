
import { useEffect } from "react";
import { useCart } from "../hooks/useCart";
import { useAuth } from "../context/useAuth";
import CartLine from "../components/CartLine";
import ErrorMessage from "../components/ErrorMessage";
import "./CartPage.css";

export default function CartPage() {
  const { token, userId } = useAuth();

  const {
    cart,
    loading,
    error,
    loadCart,
    removeFromCart,
  } = useCart(token, userId);

  useEffect(() => {
    if (userId) {
      loadCart();
    }
  }, [userId, loadCart]);

  async function handleRemove(item) {
    try {
      await removeFromCart({
        user_id: Number(userId),
        product_id: item.product_id,
      });
    } catch (err) {
      alert(err.message || "No fue posible eliminar el producto.");
    }
  }

  return (
    <main className="cart-page">
      <header className="cart-header">
        <h1>Mi carrito</h1>
        <p>Revisa los productos que has seleccionado.</p>
      </header>

      <ErrorMessage message={error} />

      {loading && (
        <p className="cart-loading">Cargando carrito...</p>
      )}

      {!userId && (
        <p className="cart-no-user">
          No se ha podido identificar al usuario.
        </p>
      )}

      {userId && !loading && cart?.items?.length === 0 && (
        <p className="cart-empty">
          Tu carrito está vacío.
        </p>
      )}

      <section className="cart-items">
        {cart?.items?.map((item) => (
          <CartLine
            key={item.product_id}
            item={item}
            onRemove={handleRemove}
          />
        ))}
      </section>
    </main>
  );
}
