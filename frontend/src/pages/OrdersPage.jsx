
import { useEffect } from "react";
import { useAuth } from "../context/useAuth";
import { useOrders } from "../hooks/useOrders";
import OrderActions from "../components/OrderActions";
import ErrorMessage from "../components/ErrorMessage";
import "./OrdersPage.css";

export default function OrdersPage() {
  const { token, userId } = useAuth();

  const {
    orders,
    loading,
    error,
    loadOrders,
    updateStatus,
  } = useOrders(token, userId);

  useEffect(() => {
    if (userId) {
      loadOrders();
    }
  }, [userId, loadOrders]);

  async function handleAction(orderId, action) {
    try {
      await updateStatus(orderId, action);
      await loadOrders();
    } catch (err) {
      alert(err.message || "No fue posible actualizar el pedido.");
    }
  }

  return (
    <main className="orders-page">
      <header className="orders-header">
        <h1>Mis pedidos</h1>
        <p>Consulta el estado y los detalles de tus pedidos.</p>
      </header>

      <ErrorMessage message={error} />

      {loading && (
        <p className="orders-loading">Cargando pedidos...</p>
      )}

      {!userId && (
        <p className="orders-no-user">
          No se ha podido identificar al usuario.
        </p>
      )}

      {userId && !loading && orders.length === 0 && (
        <p className="orders-empty">
          No tienes pedidos registrados.
        </p>
      )}

      <section className="orders-list">
        {orders.map((order) => (
          <article className="order-card" key={order.id}>
            <h2>Pedido #{order.id}</h2>

            <p>Estado: {order.status}</p>
            <p className="order-total">Total: ${order.total}</p>
            <p>Descuento: ${order.discount}</p>

            <OrderActions
              status={order.status}
              onAction={(action) => handleAction(order.id, action)}
            />
          </article>
        ))}
      </section>
    </main>
  );
}
