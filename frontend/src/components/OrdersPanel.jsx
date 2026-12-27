import { formatMoney } from "../data/cuisines";

const ORDER_STEPS = [
  { key: "PLACED", label: "Placed" },
  { key: "ACCEPTED", label: "Accepted" },
  { key: "PREPARING", label: "Preparing" },
  { key: "OUT_FOR_DELIVERY", label: "On the way" },
  { key: "DELIVERED", label: "Delivered" },
];

export function OrdersPanel({
  open,
  onClose,
  orderId,
  setOrderId,
  order,
  ordersHistory,
  onTrackOrder,
  onCancelOrder,
  onRefreshHistory,
}) {
  if (!open) return null;

  const isCancelled = order?.status === "CANCELLED";
  const currentIdx = ORDER_STEPS.findIndex((s) => s.key === order?.status);
  const canCancel =
    order && (order.status === "PLACED" || order.status === "ACCEPTED");

  return (
    <div className="drawer-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <aside className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <p className="eyebrow">LIVE STATUS &amp; HISTORY</p>
            <h2>Your Orders</h2>
          </div>
          <button
            type="button"
            className="icon-close"
            onClick={onClose}
            aria-label="Close orders"
          >
            ✕
          </button>
        </div>

        <div className="drawer-body">
          <form
            className="track-form"
            onSubmit={(e) => {
              e.preventDefault();
              onTrackOrder(orderId);
            }}
          >
            <input
              type="text"
              placeholder="Paste order ID (e.g. a1b2c3...)"
              value={orderId}
              onChange={(e) => setOrderId(e.target.value)}
            />
            <button type="submit" className="btn-primary">
              Track
            </button>
          </form>

          {order && (
            <div className="order-live-card">
              <div className="order-card-top">
                <div>
                  <span className="eyebrow">ORDER #{order.order_id}</span>
                  <h3>{order.restaurant || "Restaurant"}</h3>
                </div>
                <span
                  className={`status-pill ${
                    isCancelled ? "status-cancelled" : "status-active"
                  }`}
                >
                  {order.status}
                </span>
              </div>

              {!isCancelled && (
                <div className="stepper" aria-label="Order progress">
                  {ORDER_STEPS.map((step, idx) => (
                    <div
                      key={step.key}
                      className={`step-item ${
                        idx <= currentIdx ? "done" : ""
                      }`}
                    >
                      <div className="step-dot" />
                      <span>{step.label}</span>
                    </div>
                  ))}
                </div>
              )}

              {order.items && order.items.length > 0 && (
                <div className="order-items-mini">
                  {order.items.map((item, idx) => (
                    <div key={item.dish_id || idx} className="review-row">
                      <span>
                        {item.name} × {item.quantity}
                      </span>
                      <span>
                        {formatMoney(
                          item.subtotal ?? item.price * item.quantity
                        )}
                      </span>
                    </div>
                  ))}
                </div>
              )}

              <div className="order-footer-row">
                <strong>Total: {formatMoney(order.total)}</strong>
                <div className="order-btn-group">
                  <button
                    type="button"
                    className="btn-soft"
                    onClick={() => onTrackOrder(order.order_id)}
                  >
                    Refresh
                  </button>
                  {canCancel && (
                    <button
                      type="button"
                      className="btn-danger"
                      onClick={() => onCancelOrder(order.order_id)}
                    >
                      Cancel order
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}

          <div className="history-section">
            <div className="section-head-mini">
              <h4>Recent Orders</h4>
              <button
                type="button"
                className="btn-link"
                onClick={onRefreshHistory}
              >
                Refresh list
              </button>
            </div>

            {ordersHistory.length === 0 ? (
              <p className="muted-copy">No past orders yet.</p>
            ) : (
              <div className="history-list">
                {ordersHistory.map((item) => (
                  <button
                    type="button"
                    key={item.order_id}
                    className="history-card"
                    onClick={() => {
                      setOrderId(item.order_id);
                      onTrackOrder(item.order_id);
                    }}
                  >
                    <div>
                      <strong>{item.restaurant || "Restaurant"}</strong>
                      <p className="muted-copy">
                        {item.items?.map((i) => i.name).slice(0, 2).join(", ")}
                      </p>
                    </div>
                    <div className="history-right">
                      <strong>{formatMoney(item.total)}</strong>
                      <span className="mini-status">{item.status}</span>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </aside>
    </div>
  );
}
