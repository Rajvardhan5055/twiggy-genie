import { formatMoney, formatSpice } from "../data/cuisines";

export function MenuModal({ restaurant, menuData, loading, onClose, onAddToCart }) {
  if (!restaurant) return null;

  const dishes = menuData?.menu || restaurant.dishes || [];

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <div className="modal-card modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">
              {restaurant.cuisine} · {restaurant.restaurant_id}
            </p>
            <h2>{menuData?.restaurant || restaurant.name}</h2>
            <p className="muted-copy">
              ★ {menuData?.rating ?? restaurant.rating ?? "—"} · Showing{" "}
              {dishes.length} eligible dishes for your profile
            </p>
          </div>
          <button
            type="button"
            className="icon-close"
            onClick={onClose}
            aria-label="Close menu"
          >
            ✕
          </button>
        </div>

        <div className="modal-body">
          {loading ? (
            <p className="muted-copy">Loading verified menu...</p>
          ) : dishes.length === 0 ? (
            <p className="muted-copy">
              No dishes on this menu match your saved dietary, allergen, and
              budget settings.
            </p>
          ) : (
            <div className="menu-list">
              {dishes.map((dish) => (
                <div className="menu-item" key={dish.id}>
                  <div>
                    <div className="dish-name-line">
                      <span className={`diet-dot diet-${dish.veg_type}`} />
                      <strong>{dish.name}</strong>
                      <code className="id-tag">{dish.id}</code>
                      {dish.jain_friendly && (
                        <span className="tag-jain">Jain</span>
                      )}
                    </div>
                    <p className="dish-meta">
                      <strong>{formatMoney(dish.price)}</strong>
                      {dish.prep_minutes && (
                        <span> · {dish.prep_minutes} min prep</span>
                      )}
                      {dish.spice_level && (
                        <span>
                          {" "}
                          · {formatSpice(dish.spice_level)} ({dish.spice_level}
                          /5)
                        </span>
                      )}
                      {dish.rating && <span> · ★ {dish.rating}</span>}
                    </p>
                    {dish.allergens && dish.allergens.length > 0 && (
                      <p className="allergen-note">
                        Contains: {dish.allergens.join(", ")}
                      </p>
                    )}
                  </div>

                  <button
                    type="button"
                    className="btn-add"
                    onClick={() => onAddToCart(dish.id)}
                  >
                    + Add
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
