import { ALLERGEN_OPTIONS, CITIES, DIET_OPTIONS, HERO_IMAGE } from "../data/cuisines";

export function AuthView({
  authMode,
  setAuthMode,
  authForm,
  setAuthForm,
  profile,
  setProfile,
  onSubmit,
  loading,
  message,
  clearMessage,
}) {
  const selectedAllergens = profile.allergens
    .split(",")
    .map((a) => a.trim().toLowerCase())
    .filter(Boolean);

  function toggleAllergen(allergen) {
    const exists = selectedAllergens.includes(allergen);
    const updated = exists
      ? selectedAllergens.filter((a) => a !== allergen)
      : [...selectedAllergens, allergen];
    setProfile({ ...profile, allergens: updated.join(", ") });
  }

  return (
    <section className="auth-shell">
      <div className="auth-showcase">
        <div
          className="auth-photo"
          style={{ backgroundImage: `url(${HERO_IMAGE})` }}
        >
          <div className="auth-photo-overlay">
            <span className="eyebrow-pill">MEET TWIGGY GENIE</span>
            <h1>
              Craving-first discovery.
              <br />
              <span>Zero dietary guesswork.</span>
            </h1>
            <p>
              Tell Twiggy Genie what you feel like eating — spicy, vegan, Jain,
              nut-free, or under ₹250 — and get verified dishes from open
              restaurants in seconds.
            </p>
            <div className="auth-highlights">
              <div>
                <strong>120+</strong>
                <span>Curated kitchens</span>
              </div>
              <div>
                <strong>3,000</strong>
                <span>Allergen-checked dishes</span>
              </div>
              <div>
                <strong>2-step</strong>
                <span>Safe order confirmation</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="auth-card">
        <div className="auth-card-head">
          <p className="eyebrow">
            {authMode === "register" ? "GET STARTED" : "WELCOME BACK"}
          </p>
          <h2>
            {authMode === "register"
              ? "Create your food profile"
              : "Sign in to Twiggy Genie"}
          </h2>
          <p className="muted-copy">
            {authMode === "register"
              ? "Your dietary, allergy, and budget rules are enforced on every search and AI order."
              : "Continue browsing restaurants, carts, and AI recommendations."}
          </p>
        </div>

        <div className="segmented-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={authMode === "register"}
            className={authMode === "register" ? "seg-active" : ""}
            onClick={() => {
              setAuthMode("register");
              clearMessage();
            }}
          >
            Create Account
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={authMode === "login"}
            className={authMode === "login" ? "seg-active" : ""}
            onClick={() => {
              setAuthMode("login");
              clearMessage();
            }}
          >
            Sign In
          </button>
        </div>

        {message && (
          <div className="inline-alert" role="status">
            {message}
          </div>
        )}

        <form onSubmit={onSubmit} className="auth-form">
          {authMode === "register" && (
            <label className="field">
              <span>Full name</span>
              <input
                type="text"
                placeholder="e.g. Aarav Sharma"
                value={authForm.name}
                onChange={(e) =>
                  setAuthForm({ ...authForm, name: e.target.value })
                }
                required
              />
            </label>
          )}

          <div className="field-row">
            <label className="field">
              <span>Email</span>
              <input
                type="email"
                placeholder="you@example.com"
                value={authForm.email}
                onChange={(e) =>
                  setAuthForm({ ...authForm, email: e.target.value })
                }
                required
              />
            </label>

            <label className="field">
              <span>Password</span>
              <input
                type="password"
                placeholder="Min 8 characters"
                minLength={8}
                value={authForm.password}
                onChange={(e) =>
                  setAuthForm({ ...authForm, password: e.target.value })
                }
                required
              />
            </label>
          </div>

          {authMode === "register" && (
            <>
              <div className="field-row">
                <label className="field">
                  <span>City</span>
                  <input
                    type="text"
                    list="twiggy-cities"
                    placeholder="Select or type city"
                    value={profile.city}
                    onChange={(e) =>
                      setProfile({ ...profile, city: e.target.value })
                    }
                    required
                  />
                  <datalist id="twiggy-cities">
                    {CITIES.map((city) => (
                      <option key={city} value={city} />
                    ))}
                  </datalist>
                </label>

                <label className="field">
                  <span>Max dish budget (₹)</span>
                  <input
                    type="number"
                    min="50"
                    step="10"
                    value={profile.budget}
                    onChange={(e) =>
                      setProfile({ ...profile, budget: e.target.value })
                    }
                    required
                  />
                </label>
              </div>

              <div className="field">
                <span>Dietary preference</span>
                <div className="chip-grid">
                  {DIET_OPTIONS.map((opt) => (
                    <button
                      type="button"
                      key={opt.value}
                      className={`choice-chip ${
                        profile.diet === opt.value ? "active" : ""
                      }`}
                      onClick={() =>
                        setProfile({ ...profile, diet: opt.value })
                      }
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="field">
                <span>Allergens to exclude</span>
                <div className="chip-grid">
                  {ALLERGEN_OPTIONS.map((allergen) => (
                    <button
                      type="button"
                      key={allergen}
                      className={`choice-chip ${
                        selectedAllergens.includes(allergen) ? "active-danger" : ""
                      }`}
                      onClick={() => toggleAllergen(allergen)}
                    >
                      {allergen.replace("_", " ")}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          <button
            type="submit"
            className="btn-primary btn-full"
            disabled={loading}
          >
            {loading
              ? "Setting up your kitchen feed..."
              : authMode === "register"
              ? "Start Exploring Food →"
              : "Sign In →"}
          </button>
        </form>
      </div>
    </section>
  );
}
