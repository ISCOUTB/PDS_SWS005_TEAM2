const actionsByStatus = {
  pending: ["pay", "cancel"],
  // mismas transiciones que el backend (orders/states.py): un pedido pagado
  // todavia se puede cancelar mientras no se haya enviado
  paid: ["ship", "cancel"],
  shipped: ["deliver"],
  delivered: [],
  cancelled: [],
};

export default function OrderActions({ status, onAction }) {
  const actions = actionsByStatus[status] ?? [];

  if (actions.length === 0) {
    return <p>No hay acciones disponibles para este pedido.</p>;
  }

  return (
    <div>
      {actions.map((action) => (
        <button
          key={action}
          onClick={() => onAction(action)}
        >
          {action}
        </button>
      ))}
    </div>
  );
}