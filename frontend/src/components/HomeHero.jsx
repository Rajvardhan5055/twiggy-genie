import { useState } from "react";
import { AI_STARTER_PROMPTS, CUISINES, HERO_IMAGE } from "../data/cuisines";

export function HomeHero({
  profile,
  searchQuery,
  setSearchQuery,
  selectedCuisine,
  onSelectCuisine,
  onSearchSubmit,
  onOpenAiWithPrompt,
}) {
  const [failedImages, setFailedImages] = useState({});

  return (
    <div id="top" className="home-top">
      <section className="hero-banner">
        <div className="hero-content">
          <span className="eyebrow-pill">
            PERSONALIZED FOR {profile.city?.toUpperCase() || "YOU"}
          </span>
          <h1>
            Discover great food.
            <br />
            <span>Guided by Genie.</span>
          </h1>
          <p className="hero-subtitle">
            Every restaurant and dish below is automatically verified against
            your <strong>{profile.diet}</strong> preference
            {profile.allergens ? `, excluding ${profile.allergens}` : ""}, within
            ₹{profile.budget} per dish.
          </p>

          <form className="hero-search" onSubmit={onSearchSubmit}>
            <span className="search-icon" aria-hidden="true">
              🔍
            </span>
            <input
              type="search"
              placeholder="Search dosa, paneer, biryani, or restaurant name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searchQuery && (
              <button
                type="button"
                className="search-clear"
                onClick={() => {
                  setSearchQuery("");
                  onSearchSubmit(null, "");
                }}
              >
                Clear
              </button>
            )}
            <button type="submit" className="btn-primary">
              Search
            </button>
          </form>

          <div className="prompt-strip">
            <span className="prompt-label">Try asking AI:</span>
            {AI_STARTER_PROMPTS.slice(0, 3).map((prompt) => (
              <button
                type="button"
                key={prompt}
                className="prompt-chip"
                onClick={() => onOpenAiWithPrompt(prompt)}
              >
                ✨ {prompt}
              </button>
            ))}
          </div>
        </div>

        <div className="hero-visual">
          <div className="hero-photo-card">
            <img src={HERO_IMAGE} alt="Fresh plated dishes" />
            <div className="hero-floating-card">
              <div className="ai-avatar">🤖</div>
              <div>
                <p className="eyebrow">AI CONCIERGE</p>
                <strong>Twiggy Genie Assistant</strong>
                <p className="muted-copy">
                  Ask for natural-language picks, restaurant comparisons, or
                  order previews backed by live MCP tools.
                </p>
                <button
                  type="button"
                  className="btn-link"
                  onClick={() => onOpenAiWithPrompt("")}
                >
                  Open AI Assistant →
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="cuisines-section" aria-label="Popular cuisines">
        <div className="section-head">
          <div>
            <p className="eyebrow">BROWSE BY MOOD</p>
            <h2>Popular cuisines in {profile.city || "your city"}</h2>
          </div>
          {selectedCuisine && (
            <button
              type="button"
              className="btn-soft"
              onClick={() => onSelectCuisine("")}
            >
              Show all cuisines
            </button>
          )}
        </div>

        <div className="cuisine-strip">
          {CUISINES.map((cuisine) => {
            const isSelected = selectedCuisine === cuisine.name;
            return (
              <button
                type="button"
                key={cuisine.name}
                className={`cuisine-card ${isSelected ? "selected" : ""}`}
                onClick={() =>
                  onSelectCuisine(isSelected ? "" : cuisine.name)
                }
              >
                <div
                  className="cuisine-thumb"
                  style={{ background: cuisine.gradient }}
                >
                  {!failedImages[cuisine.name] && (
                    <img
                      src={cuisine.image}
                      alt={cuisine.name}
                      loading="lazy"
                      onError={() =>
                        setFailedImages((prev) => ({
                          ...prev,
                          [cuisine.name]: true,
                        }))
                      }
                    />
                  )}
                </div>
                <div className="cuisine-meta">
                  <strong>{cuisine.name}</strong>
                  <span>{cuisine.tagline}</span>
                </div>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}
