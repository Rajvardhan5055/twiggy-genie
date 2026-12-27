export const CITIES = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
];

export const DIET_OPTIONS = [
  { value: "veg", label: "Vegetarian", short: "Veg" },
  { value: "vegan", label: "Vegan", short: "Vegan" },
  { value: "jain", label: "Jain", short: "Jain" },
  { value: "eggetarian", label: "Eggetarian", short: "Egg" },
  { value: "nonveg", label: "Non-vegetarian", short: "Non-veg" },
];

export const ALLERGEN_OPTIONS = [
  "peanut",
  "dairy",
  "gluten",
  "tree_nut",
  "soy",
  "egg",
  "shellfish",
];

export const CUISINES = [
  {
    name: "South Indian",
    tagline: "Crisp dosas & filter coffee",
    image:
      "https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #f59e0b 0%, #d97706 100%)",
  },
  {
    name: "North Indian",
    tagline: "Rich curries & tandoor",
    image:
      "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #ea580c 0%, #b91c1c 100%)",
  },
  {
    name: "Biryani",
    tagline: "Fragrant saffron & spice",
    image:
      "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #d97706 0%, #92400e 100%)",
  },
  {
    name: "Chinese",
    tagline: "Wok-tossed noodles & bowls",
    image:
      "https://images.unsplash.com/photo-1552611052-33e04de081de?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #dc2626 0%, #7f1d1d 100%)",
  },
  {
    name: "Healthy",
    tagline: "Fresh salads & light plates",
    image:
      "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #16a34a 0%, #065f46 100%)",
  },
  {
    name: "Street Food",
    tagline: "Tangy chaat & snacks",
    image:
      "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #f97316 0%, #c2410c 100%)",
  },
  {
    name: "Desserts",
    tagline: "Sweets & artisan treats",
    image:
      "https://images.unsplash.com/photo-1551024601-bec78aea704b?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #ec4899 0%, #9d174d 100%)",
  },
  {
    name: "Seafood",
    tagline: "Coastal grills & curries",
    image:
      "https://images.unsplash.com/photo-1559847844-5315695dadae?auto=format&fit=crop&w=800&q=80",
    gradient: "linear-gradient(135deg, #0284c7 0%, #1e3a8a 100%)",
  },
];

export const HERO_IMAGE =
  "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1400&q=85";

export const AI_STARTER_PROMPTS = [
  "Suggest something healthy under ₹250",
  "I want spicy vegetarian food in my city",
  "Find Jain-friendly dinner options",
  "Suggest something similar to my last order",
  "Show my cart and preview my order",
];

export function getCuisineVisual(cuisineName) {
  return (
    CUISINES.find(
      (c) => c.name.toLowerCase() === (cuisineName || "").toLowerCase()
    ) || CUISINES[0]
  );
}

export function formatMoney(value) {
  return `₹${Number(value || 0).toFixed(0)}`;
}

export function formatSpice(level) {
  if (!level) return "Mild";
  if (level >= 4) return "Hot";
  if (level === 3) return "Spicy";
  if (level === 2) return "Medium";
  return "Mild";
}
