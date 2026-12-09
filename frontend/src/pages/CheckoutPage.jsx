
import { useState } from "react";
import { useAuth } from "../context/useAuth";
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
  // el exito y el error van por separado: el exito no se pinta como alerta
  const [success, setSuccess] = useState("");
  const [localError, setLocalError] = useState("");

  async function handleCheckout() {
    setSuccess("");
    setLocalError("");

    if (!userId) {
      setLocalError("No se ha podido identificar al usuario.");
      return;
    }

    try {
      const result = await createOrder({
        user_id: Number(userId),
        pricing: selectedPricing,
      });

      setSuccess(result.message || "Pedido creado correctamente.");
    } catch {
      // useOrders ya guarda el mensaje en `error`; repetirlo aca lo
      // mostraria dos veces
    }
  }

  return (
    <main className="checkout-page">
      <header className="checkout-header">
        <h1>Finalizar compra</h1>
        <p>Selecciona la modalidad de precio para continuar.</p>
      </header>

      <section className="checkout-card">
        <ErrorMessage message={localError || error} />

        {success && <p role="status">{success}</p>}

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
