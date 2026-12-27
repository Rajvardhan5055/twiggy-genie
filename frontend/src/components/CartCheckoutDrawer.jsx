import { useState } from "react";
import { formatMoney } from "../data/cuisines";

export function CartCheckoutDrawer({
  open,
  cart,
  preview,
  onClose,
  onUpdateQty,
  onClearCart,
  onPreviewOrder,
  onPlaceOrder,
  onCancelPreview,
}) {
  const [highValueAck, setHighValueAck] = useState(false);

  if (!open) return null;

  const items = cart?.items || [];
  const requiresExtra = Number(preview?.total || 0) > 2000;

  return (
    <div className="drawer-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <aside className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <p className="eyebrow">YOUR BASKET</p>
            <h2>Shopping Cart</h2>
          </div>
          <button
            type="button"
            className="icon-close"
            onClick={onClose}
            aria-label="Close cart"
          >
            ✕
          </button>
        </div>

        <div className="drawer-body">
          {preview ? (
            <div className="checkout-review">
              <div className="review-banner">
                <span className="eyebrow">ORDER CONFIRMATION</span>
                <h3>{preview.restaurant}</h3>
                <p className="muted-copy">
                  Prices &amp; availability verified · Confirmation expires in{" "}
                  {preview.expires_in_minutes || 10} min
                </p>
              </div>

              <div className="review-items">
                {(preview.items || []).map((item) => (
                  <div className="review-row" key={item.dish_id}>
                    <span>
                      {item.name} × {item.quantity}
                    </span>
                    <strong>{formatMoney(item.subtotal)}</strong>
                  </div>
                ))}
                <div className="review-total">
                  <span>Total payable</span>
                  <strong>{formatMoney(preview.total)}</strong>
                </div>
              </div>

              {requiresExtra && (
                <label className="high-value-box">
                  <input
                    type="checkbox"
                    checked={highValueAck}
                    onChange={(e) => setHighValueAck(e.target.checked)}
                  />
                  <span>
                    This order exceeds ₹2,000. I explicitly confirm placing this
                    high-value order.
                  </span>
                </label>
              )}

              <div className="drawer-actions-col">
                <button
                  type="button"
                  className="btn-primary btn-full"
                  disabled={requiresExtra && !highValueAck}
                  onClick={() => {
                    onPlaceOrder(requiresExtra ? highValueAck : false);
                    setHighValueAck(false);
                  }}
                >
                  Confirm &amp; Place Order →
                </button>
                <button
                  type="button"
                  className="btn-soft btn-full"
                  onClick={() => {
                    setHighValueAck(false);
                    onCancelPreview();
                  }}
                >
                  Back to Cart
                </button>
              </div>
            </div>
          ) : items.length === 0 ? (
            <div className="empty-drawer">
              <span className="empty-emoji" aria-hidden="true">
                🛒
              </span>
              <h3>Your cart is empty</h3>
              <p>
                Add dishes from a restaurant card or ask Twiggy Genie to build a
                cart for you.
              </p>
            </div>
          ) : (
            <>
              <div className="cart-restaurant-bar">
                <div>
                  <span className="eyebrow">ORDERING FROM</span>
                  <strong>{cart.restaurant_name || cart.restaurant}</strong>
                </div>
                <button
                  type="button"
                  className="btn-text-danger"
                  onClick={onClearCart}
                >
                  Clear all
                </button>
              </div>

              <div className="cart-items">
                {items.map((item) => (
                  <div className="cart-item-row" key={item.dish_id}>
                    <div>
                      <strong>{item.name}</strong>
                      <p className="muted-copy">
                        {formatMoney(item.price)} each
                      </p>
                    </div>

                    <div className="qty-stepper">
                      <button
                        type="button"
                        aria-label={`Decrease quantity of ${item.name}`}
                        onClick={() =>
                          onUpdateQty(item.dish_id, item.quantity - 1)
                        }
                      >
                        −
                      </button>
                      <span>{item.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Increase quantity of ${item.name}`}
                        onClick={() =>
                          onUpdateQty(item.dish_id, item.quantity + 1)
                        }
                      >
                        +
                      </button>
                    </div>
                  </div>
                ))}
              </div>

              <div className="cart-summary">
                <div className="review-total">
                  <span>Subtotal</span>
                  <strong>{formatMoney(cart.total)}</strong>
                </div>
                <button
                  type="button"
                  className="btn-primary btn-full"
                  onClick={onPreviewOrder}
                >
                  Preview Order &amp; Checkout →
                </button>
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
