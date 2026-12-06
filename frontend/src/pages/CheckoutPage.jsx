
import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../hooks/useCart";
import { useOrders } from "../hooks/useOrders";
import PricingSelect from "../components/PricingSelect";
import ErrorMessage from "../components/ErrorMessage";
import "./CheckoutPage.css";

export default function CheckoutPage() {
  const { token, userId } = useAuth();
  const { pricing, loadPricing } = useCart(token, userId);
  const { createOrder, loading, error } = useOrders(token, userId);

  const [selectedPricing, setSelectedPricing] = useState("REGULAR");
  const [message, setMessage] = useState("");

  async function handleCheckout() {
    if (!userId) {
      setMessage("No se ha podido identificar al usuario.");
      return;
    }

    try {
      const result = await createOrder({
        user_id: Number(userId),
        pricing: selectedPricing,
      });

      setMessage(result.message || "Pedido creado correctamente.");
    } catch (err) {
      setMessage(err.message || "No fue posible crear el pedido.");
    }
  }

  return (
    <main className="checkout-page">
      <header className="checkout-header">
        <h1>Finalizar compra</h1>
        <p>Selecciona la modalidad de precio para continuar.</p>
      </header>

      <section className="checkout-card">
        <ErrorMessage message={error} />
        <ErrorMessage message={message} />

        <PricingSelect
          pricing={pricing}
          selectedPricing={selectedPricing}
          onChange={setSelectedPricing}
        />

        <div className="checkout-actions">
          <button
            className="checkout-button checkout-button-secondary"
            onClick={loadPricing}
          >
            Cargar modalidades de precio
          </button>

          <button
            className="checkout-button"
            onClick={handleCheckout}
            disabled={loading}
          >
            {loading ? "Procesando..." : "Confirmar pedido"}
          </button>
        </div>
      </section>
    </main>
  );
}
