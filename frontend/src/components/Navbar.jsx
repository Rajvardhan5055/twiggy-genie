import { DIET_OPTIONS } from "../data/cuisines";

export function Navbar({
  token,
  profile,
  userName,
  cartCount,
  onOpenCart,
  onOpenOrders,
  onOpenPreferences,
  onOpenAi,
  onLogout,
}) {
  const dietLabel =
    DIET_OPTIONS.find((d) => d.value === profile?.diet)?.short || "Veg";

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <a href="#top" className="brand" aria-label="Twiggy Genie Home">
          <span className="brand-badge">TG</span>
          <span className="brand-text">
            Twiggy <b>Genie</b>
          </span>
        </a>

        {token ? (
          <nav className="nav-actions" aria-label="Primary">
            <button
              type="button"
              className="nav-pill"
              onClick={onOpenPreferences}
              title="Edit city, diet, allergens, and budget"
            >
              <span className="dot-live" aria-hidden="true" />
              <span>{profile.city || "City"}</span>
              <span className="pill-sep">·</span>
              <span>{dietLabel}</span>
              <span className="pill-sep">·</span>
              <span>≤ ₹{profile.budget}</span>
            </button>

            <button
              type="button"
              className="nav-btn"
              onClick={onOpenOrders}
            >
              Orders
            </button>

            <button
              type="button"
              className="nav-btn nav-btn-cart"
              onClick={onOpenCart}
            >
              Cart
              {cartCount > 0 && <span className="count-badge">{cartCount}</span>}
            </button>

            <button
              type="button"
              className="nav-btn nav-btn-ai"
              onClick={onOpenAi}
            >
              ✨ Ask Genie
            </button>

            <button
              type="button"
              className="nav-btn nav-btn-ghost"
              onClick={onLogout}
              title={userName ? `Signed in as ${userName}` : "Sign out"}
            >
              Sign out
            </button>
          </nav>
        ) : (
          <div className="nav-status">
            <span className="status-chip">AI-Powered Food Discovery · MCP</span>
          </div>
        )}
      </div>
    </header>
  );
}
