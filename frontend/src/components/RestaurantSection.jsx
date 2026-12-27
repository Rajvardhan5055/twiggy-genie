import { formatMoney, formatSpice, getCuisineVisual } from "../data/cuisines";

export function RestaurantSection({
  restaurants,
  loading,
  filters,
  setFilters,
  onApplyFilters,
  onAddToCart,
  onOpenMenu,
}) {
  return (
    <section className="restaurants-section" aria-label="Restaurants">
      <div className="section-head">
        <div>
          <p className="eyebrow">CURATED FOR YOUR PROFILE</p>
          <h2>
            {filters.cuisine
              ? `${filters.cuisine} kitchens`
              : "Recommended restaurants"}
          </h2>
          <p className="muted-copy">
            Open restaurants with dishes matching your diet, allergen, and
            budget constraints.
          </p>
        </div>

        <div className="filter-bar">
          <select
            aria-label="Filter by spice level"
            value={filters.minSpice}
            onChange={(e) => {
              const next = { ...filters, minSpice: e.target.value };
              setFilters(next);
              onApplyFilters(next);
            }}
          >
            <option value="">Any spice</option>
            <option value="2">Medium+ (2+)</option>
            <option value="3">Spicy (3+)</option>
            <option value="4">Extra hot (4+)</option>
          </select>

          <select
            aria-label="Filter by prep time"
            value={filters.maxPrep}
            onChange={(e) => {
              const next = { ...filters, maxPrep: e.target.value };
              setFilters(next);
              onApplyFilters(next);
            }}
          >
            <option value="">Any speed</option>
            <option value="15">Quick (≤ 15 min)</option>
            <option value="20">Fast (≤ 20 min)</option>
            <option value="30">Under 30 min</option>
          </select>

          <button
            type="button"
            className="btn-soft"
            onClick={() => onApplyFilters(filters)}
            disabled={loading}
          >
            {loading ? "Loading..." : "↻ Refresh"}
          </button>
        </div>
      </div>

      {loading && restaurants.length === 0 ? (
        <div className="restaurant-grid">
          {[1, 2, 3, 4].map((skeleton) => (
            <div key={skeleton} className="restaurant-card skeleton-card" />
          ))}
        </div>
      ) : restaurants.length === 0 ? (
        <div className="empty-box">
          <h3>No matching restaurants found</h3>
          <p>
            Try clearing your search query, choosing another cuisine, or raising
            your dish budget in Preferences.
          </p>
          <button
            type="button"
            className="btn-primary"
            onClick={() => {
              const reset = { cuisine: "", minSpice: "", maxPrep: "" };
              setFilters(reset);
              onApplyFilters(reset, "");
            }}
          >
            Reset all filters
          </button>
        </div>
      ) : (
        <div className="restaurant-grid">
          {restaurants.map((restaurant) => {
            const visual = getCuisineVisual(restaurant.cuisine);
            const dishes = restaurant.dishes || [];
            return (
              <article
                className="restaurant-card"
                key={restaurant.restaurant_id}
              >
                <div
                  className="restaurant-banner"
                  style={{ background: visual.gradient }}
                >
                  <img
                    src={visual.image}
                    alt={restaurant.cuisine || restaurant.name}
                    loading="lazy"
                    onError={(e) => {
                      e.currentTarget.style.display = "none";
                    }}
                  />
                  <div className="banner-badges">
                    <span className="badge-rating">
                      ★ {restaurant.rating ?? "4.2"}
                    </span>
                    <span className="badge-id">{restaurant.restaurant_id}</span>
                  </div>
                </div>

                <div className="restaurant-body">
                  <div className="restaurant-title-row">
                    <div>
                      <h3>{restaurant.name}</h3>
                      <p className="muted-copy">
                        {restaurant.cuisine} · {restaurant.city}
                        {restaurant.open_hours
                          ? ` · ${restaurant.open_hours}`
                          : ""}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn-outline-sm"
                      onClick={() => onOpenMenu(restaurant)}
                    >
                      Full menu ({dishes.length})
                    </button>
                  </div>

                  <div className="dish-preview-list">
                    {dishes.slice(0, 3).map((dish) => (
                      <div className="dish-row" key={dish.id}>
                        <div className="dish-info">
                          <div className="dish-name-line">
                            <span
                              className={`diet-dot diet-${dish.veg_type}`}
                              title={dish.veg_type}
                            />
                            <strong>{dish.name}</strong>
                            {dish.jain_friendly && (
                              <span className="tag-jain">Jain</span>
                            )}
                          </div>
                          <p className="dish-meta">
                            <span>{formatMoney(dish.price)}</span>
                            {dish.prep_minutes && (
                              <span>· {dish.prep_minutes} min</span>
                            )}
                            {dish.spice_level && (
                              <span>· {formatSpice(dish.spice_level)}</span>
                            )}
                            {dish.rating && <span>· ★ {dish.rating}</span>}
                          </p>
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
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
