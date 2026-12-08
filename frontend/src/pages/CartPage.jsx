import { useEffect } from "react";
import { useCart } from "../hooks/useCart";
import { useAuth } from "../context/useAuth";
import CartLine from "../components/CartLine";
import ErrorMessage from "../components/ErrorMessage";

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
    <main>
      <h1>Mi carrito</h1>

      <ErrorMessage message={error} />

      {loading && <p>Cargando carrito...</p>}

      {!userId && (
        <p>No se ha podido identificar al usuario.</p>
      )}

      {cart?.items?.length === 0 && (
        <p>Tu carrito está vacío.</p>
      )}

      {cart?.items?.map((item) => (
        <CartLine
          key={item.product_id}
          item={item}
          onRemove={handleRemove}
        />
      ))}
    </main>
  );
}