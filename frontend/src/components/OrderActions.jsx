
import "./OrderActions.css";

const actionsByStatus = {
  pending: ["pay", "cancel"],
  paid: ["ship"],
  shipped: ["deliver"],
  delivered: [],
  cancelled: [],
};

const actionLabels = {
  pay: "Pagar",
  cancel: "Cancelar",
  ship: "Enviar",
  deliver: "Entregar",
};

export default function OrderActions({ status, onAction }) {
  const actions = actionsByStatus[status] ?? [];

  if (actions.length === 0) {
    return (
      <p className="order-actions-empty">
        No hay acciones disponibles para este pedido.
      </p>
    );
  }

  return (
    <div className="order-actions">
      {actions.map((action) => (
        <button
          className={`order-action-button ${
            action === "cancel" ? "order-action-button-danger" : ""
          }`}
          key={action}
          onClick={() => onAction(action)}
        >
          {actionLabels[action]}
        </button>
      ))}
    </div>
  );
}
