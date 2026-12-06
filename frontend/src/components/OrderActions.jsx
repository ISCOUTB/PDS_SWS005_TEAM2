const actionsByStatus = {
  pending: ["pay", "cancel"],
  paid: ["ship"],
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