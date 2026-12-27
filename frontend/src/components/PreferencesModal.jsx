import { useState } from "react";
import { ALLERGEN_OPTIONS, CITIES, DIET_OPTIONS } from "../data/cuisines";

export function PreferencesModal({ profile, onClose, onSave }) {
  const [draft, setDraft] = useState(profile);
  const [saving, setSaving] = useState(false);

  const selectedAllergens = (draft.allergens || "")
    .split(",")
    .map((a) => a.trim().toLowerCase())
    .filter(Boolean);

  function toggleAllergen(item) {
    const next = selectedAllergens.includes(item)
      ? selectedAllergens.filter((a) => a !== item)
      : [...selectedAllergens, item];
    setDraft({ ...draft, allergens: next.join(", ") });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await onSave(draft);
      onClose();
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">FOOD GUARDRAILS</p>
            <h2>Your Preferences</h2>
          </div>
          <button
            type="button"
            className="icon-close"
            onClick={onClose}
            aria-label="Close preferences"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="modal-body auth-form">
          <div className="field-row">
            <label className="field">
              <span>City</span>
              <input
                type="text"
                list="pref-cities"
                value={draft.city}
                onChange={(e) => setDraft({ ...draft, city: e.target.value })}
                required
              />
              <datalist id="pref-cities">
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
                value={draft.budget}
                onChange={(e) => setDraft({ ...draft, budget: e.target.value })}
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
                    draft.diet === opt.value ? "active" : ""
                  }`}
                  onClick={() => setDraft({ ...draft, diet: opt.value })}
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

          <button type="submit" className="btn-primary btn-full" disabled={saving}>
            {saving ? "Saving preferences..." : "Save & Update Feed"}
          </button>
        </form>
      </div>
    </div>
  );
}
