import { useCallback, useEffect, useState } from "react";
import "./App.css";
import { AiChatDrawer } from "./components/AiChatDrawer";
import { AuthView } from "./components/AuthView";
import { CartCheckoutDrawer } from "./components/CartCheckoutDrawer";
import { HomeHero } from "./components/HomeHero";
import { MenuModal } from "./components/MenuModal";
import { Navbar } from "./components/Navbar";
import { OrdersPanel } from "./components/OrdersPanel";
import { PreferencesModal } from "./components/PreferencesModal";
import { RestaurantSection } from "./components/RestaurantSection";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const TOKEN_STORAGE_KEY = "twiggy_genie_token";

function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem(TOKEN_STORAGE_KEY) || ""
  );
  const [userName, setUserName] = useState("");
  const [profile, setProfile] = useState({
    diet: "veg",
    allergens: "",
    city: "Bengaluru",
    budget: 500,
  });

  const [authMode, setAuthMode] = useState("register");
  const [authForm, setAuthForm] = useState({
    name: "",
    email: "",
    password: "",
  });

  const [restaurants, setRestaurants] = useState([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [filters, setFilters] = useState({
    cuisine: "",
    minSpice: "",
    maxPrep: "",
  });

  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [menuData, setMenuData] = useState(null);
  const [menuLoading, setMenuLoading] = useState(false);

  const [cart, setCart] = useState(null);
  const [preview, setPreview] = useState(null);
  const [cartOpen, setCartOpen] = useState(false);

  const [orderId, setOrderId] = useState("");
  const [order, setOrder] = useState(null);
  const [ordersHistory, setOrdersHistory] = useState([]);
  const [ordersOpen, setOrdersOpen] = useState(false);

  const [prefsOpen, setPrefsOpen] = useState(false);
  const [aiOpen, setAiOpen] = useState(false);
  const [chatInput, setChatInput] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);

  const [toast, setToast] = useState(null);
  const [loading, setLoading] = useState(false);

  const showToast = useCallback((text, tone = "info") => {
    setToast({ text, tone });
  }, []);

  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(timer);
  }, [toast]);

  const apiRequest = useCallback(
    async (path, method = "GET", body = null, overrideToken = null) => {
      const activeToken = overrideToken ?? token;
      const response = await fetch(`${API}${path}`, {
        method,
        headers: {
          "Content-Type": "application/json",
          ...(activeToken ? { Authorization: `Bearer ${activeToken}` } : {}),
        },
        ...(body !== null ? { body: JSON.stringify(body) } : {}),
      });

      const data = await response.json();
      if (!response.ok) {
        if (response.status === 401 && activeToken) {
          localStorage.removeItem(TOKEN_STORAGE_KEY);
          setToken("");
        }
        throw new Error(data.detail || data.message || "Request failed");
      }
      return data;
    },
    [token]
  );

  const loadRestaurants = useCallback(
    async (
      nextFilters = filters,
      overrideQuery = searchQuery,
      overrideToken = null
    ) => {
      setLoading(true);
      try {
        const params = new URLSearchParams({ limit: "24" });
        if (overrideQuery.trim()) params.set("q", overrideQuery.trim());
        if (nextFilters.cuisine) params.set("cuisine", nextFilters.cuisine);
        if (nextFilters.minSpice) params.set("min_spice", nextFilters.minSpice);
        if (nextFilters.maxPrep)
          params.set("max_prep_minutes", nextFilters.maxPrep);

        const data = await apiRequest(
          `/api/restaurants/search?${params.toString()}`,
          "GET",
          null,
          overrideToken
        );
        setRestaurants(data.restaurants || []);
      } catch (err) {
        showToast(err.message, "error");
      } finally {
        setLoading(false);
      }
    },
    [apiRequest, filters, searchQuery, showToast]
  );

  const loadCart = useCallback(
    async (overrideToken = null) => {
      try {
        const data = await apiRequest("/api/cart", "GET", null, overrideToken);
        setCart(data);
      } catch {
        // Ignore silent background cart load errors
      }
    },
    [apiRequest]
  );

  const loadOrdersHistory = useCallback(
    async (overrideToken = null) => {
      try {
        const data = await apiRequest(
          "/api/orders",
          "GET",
          null,
          overrideToken
        );
        setOrdersHistory(data.orders || []);
      } catch {
        // Ignore silent history errors
      }
    },
    [apiRequest]
  );

  useEffect(() => {
    if (!token) return;
    let cancelled = false;

    async function hydrateSession() {
      try {
        const me = await apiRequest("/api/me");
        if (cancelled) return;
        setUserName(me.name || "");
        setProfile({
          ...me.profile,
          allergens: (me.profile.allergens || []).join(", "),
        });
        await Promise.all([
          loadRestaurants({ cuisine: "", minSpice: "", maxPrep: "" }, ""),
          loadCart(),
          loadOrdersHistory(),
        ]);
      } catch {
        if (!cancelled) {
          localStorage.removeItem(TOKEN_STORAGE_KEY);
          setToken("");
        }
      }
    }

    hydrateSession();
    return () => {
      cancelled = true;
    };
    // Hydrate once on initial token mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  async function handleAuthSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setToast(null);

    try {
      const isRegister = authMode === "register";
      const body = isRegister
        ? {
            ...authForm,
            profile: {
              ...profile,
              budget: Number(profile.budget),
              allergens: profile.allergens
                .split(",")
                .map((item) => item.trim().toLowerCase())
                .filter(Boolean),
            },
          }
        : {
            email: authForm.email,
            password: authForm.password,
          };

      const endpoint = isRegister ? "/api/auth/register" : "/api/auth/login";
      const result = await apiRequest(endpoint, "POST", body, "");
      const accessToken = result.access_token;
      if (!accessToken) {
        throw new Error("Authentication succeeded without a token.");
      }

      localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
      setToken(accessToken);
      setAuthForm({ name: "", email: "", password: "" });
      showToast("Welcome to Twiggy Genie!", "success");
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken("");
    setUserName("");
    setRestaurants([]);
    setCart(null);
    setPreview(null);
    setOrder(null);
    setOrdersHistory([]);
    setChatMessages([]);
    setCartOpen(false);
    setOrdersOpen(false);
    setAiOpen(false);
    showToast("Signed out.", "info");
  }

  async function handleSavePreferences(updated) {
    try {
      const payload = {
        diet: updated.diet,
        city: updated.city.trim(),
        budget: Number(updated.budget),
        allergens: (updated.allergens || "")
          .split(",")
          .map((a) => a.trim().toLowerCase())
          .filter(Boolean),
      };
      const res = await apiRequest("/api/me/profile", "PUT", payload);
      setProfile({
        ...res.profile,
        allergens: (res.profile.allergens || []).join(", "),
      });
      await loadRestaurants(filters, searchQuery);
      showToast("Preferences updated and feed refreshed.", "success");
    } catch (err) {
      showToast(err.message, "error");
      throw err;
    }
  }

  async function handleOpenMenu(restaurant) {
    setSelectedRestaurant(restaurant);
    setMenuData(null);
    setMenuLoading(true);
    try {
      const data = await apiRequest(
        `/api/restaurants/${encodeURIComponent(restaurant.restaurant_id)}/menu`
      );
      setMenuData(data);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setMenuLoading(false);
    }
  }

  async function handleAddToCart(dishId) {
    try {
      const data = await apiRequest("/api/cart/add", "POST", {
        dish_id: dishId,
        quantity: 1,
      });
      setCart(data.cart);
      setPreview(null);
      showToast("Added to your cart.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleUpdateQty(dishId, quantity) {
    try {
      const data = await apiRequest("/api/cart/item", "PATCH", {
        dish_id: dishId,
        quantity,
      });
      setCart(data.cart);
      setPreview(null);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleClearCart() {
    try {
      await apiRequest("/api/cart", "DELETE");
      setCart({ items: [], total: 0 });
      setPreview(null);
      showToast("Cart cleared.", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handlePreviewOrder() {
    try {
      const data = await apiRequest("/api/order/preview", "POST");
      setPreview(data);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handlePlaceOrder(highValueConfirmed = false) {
    if (!preview?.confirmation_id) return;
    try {
      const data = await apiRequest("/api/order/place", "POST", {
        confirmation_id: preview.confirmation_id,
        confirmed: true,
        high_value_confirmed: highValueConfirmed,
      });
      setOrderId(data.order_id);
      setOrder(data);
      setPreview(null);
      setCart({ items: [], total: 0 });
      setCartOpen(false);
      setOrdersOpen(true);
      await loadOrdersHistory();
      showToast(`Order ${data.order_id} placed!`, "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleTrackOrder(targetId = orderId) {
    const cleanId = (targetId || "").trim();
    if (!cleanId) {
      showToast("Enter an order ID first.", "error");
      return;
    }
    try {
      const data = await apiRequest(
        `/api/order/${encodeURIComponent(cleanId)}/track`
      );
      setOrder(data);
      setOrderId(data.order_id);
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleCancelOrder(targetId) {
    try {
      const data = await apiRequest(
        `/api/order/${encodeURIComponent(targetId)}/cancel`,
        "POST"
      );
      setOrder((prev) => ({ ...(prev || {}), ...data }));
      await loadOrdersHistory();
      showToast("Order cancelled.", "info");
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  async function handleSendAiMessage(rawText) {
    const messageText = (rawText ?? chatInput).trim();
    if (!messageText || chatLoading) return;

    setChatMessages((prev) => [
      ...prev,
      { role: "user", content: messageText },
    ]);
    if (rawText === undefined || rawText === chatInput) {
      setChatInput("");
    }
    setChatLoading(true);

    try {
      const data = await apiRequest("/api/ai/chat", "POST", {
        message: messageText,
      });

      const tools = data.tools_used || [];
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.reply,
          tools,
        },
      ]);

      // Sync UI cart/orders if the AI performed cart or order mutations
      if (
        tools.some((t) =>
          ["add_to_cart", "clear_cart", "place_order"].includes(t)
        )
      ) {
        await loadCart();
      }
      if (
        tools.some((t) => ["place_order", "cancel_order"].includes(t)) ||
        data.last_order_id
      ) {
        if (data.last_order_id) {
          setOrderId(data.last_order_id);
        }
        await loadOrdersHistory();
      }
    } catch (err) {
      setChatMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err.message}` },
      ]);
    } finally {
      setChatLoading(false);
    }
  }

  async function handleResetChat() {
    try {
      await apiRequest("/api/ai/reset", "POST");
    } catch {
      // Ignore reset network errors and clear local history
    }
    setChatMessages([]);
  }

  const cartCount = (cart?.items || []).reduce(
    (sum, item) => sum + Number(item.quantity || 0),
    0
  );

  return (
    <div className="app-shell">
      <Navbar
        token={token}
        profile={profile}
        userName={userName}
        cartCount={cartCount}
        onOpenCart={() => setCartOpen(true)}
        onOpenOrders={() => {
          loadOrdersHistory();
          setOrdersOpen(true);
        }}
        onOpenPreferences={() => setPrefsOpen(true)}
        onOpenAi={() => setAiOpen(true)}
        onLogout={handleLogout}
      />

      {toast && (
        <div className={`toast toast-${toast.tone}`} role="status">
          <span>{toast.text}</span>
          <button
            type="button"
            className="toast-close"
            onClick={() => setToast(null)}
            aria-label="Dismiss notification"
          >
            ✕
          </button>
        </div>
      )}

      <main className="page-container">
        {!token ? (
          <AuthView
            authMode={authMode}
            setAuthMode={setAuthMode}
            authForm={authForm}
            setAuthForm={setAuthForm}
            profile={profile}
            setProfile={setProfile}
            onSubmit={handleAuthSubmit}
            loading={loading}
            message={toast?.text}
            clearMessage={() => setToast(null)}
          />
        ) : (
          <>
            <HomeHero
              profile={profile}
              searchQuery={searchQuery}
              setSearchQuery={setSearchQuery}
              selectedCuisine={filters.cuisine}
              onSelectCuisine={(cuisine) => {
                const next = { ...filters, cuisine };
                setFilters(next);
                loadRestaurants(next, searchQuery);
              }}
              onSearchSubmit={(e, overrideQ = null) => {
                if (e) e.preventDefault();
                loadRestaurants(
                  filters,
                  overrideQ !== null ? overrideQ : searchQuery
                );
              }}
              onOpenAiWithPrompt={(prompt) => {
                setAiOpen(true);
                if (prompt) {
                  handleSendAiMessage(prompt);
                }
              }}
            />

            <RestaurantSection
              restaurants={restaurants}
              loading={loading}
              filters={filters}
              setFilters={setFilters}
              onApplyFilters={(nextFilters, overrideQ = null) =>
                loadRestaurants(
                  nextFilters,
                  overrideQ !== null ? overrideQ : searchQuery
                )
              }
              onAddToCart={handleAddToCart}
              onOpenMenu={handleOpenMenu}
            />
          </>
        )}
      </main>

      {token && (
        <button
          type="button"
          className="fab-ai"
          onClick={() => setAiOpen(true)}
        >
          <span>✨</span> Ask Twiggy Genie
        </button>
      )}

      <MenuModal
        restaurant={selectedRestaurant}
        menuData={menuData}
        loading={menuLoading}
        onClose={() => setSelectedRestaurant(null)}
        onAddToCart={handleAddToCart}
      />

      <CartCheckoutDrawer
        open={cartOpen}
        cart={cart}
        preview={preview}
        onClose={() => setCartOpen(false)}
        onUpdateQty={handleUpdateQty}
        onClearCart={handleClearCart}
        onPreviewOrder={handlePreviewOrder}
        onPlaceOrder={handlePlaceOrder}
        onCancelPreview={() => setPreview(null)}
      />

      <OrdersPanel
        open={ordersOpen}
        onClose={() => setOrdersOpen(false)}
        orderId={orderId}
        setOrderId={setOrderId}
        order={order}
        ordersHistory={ordersHistory}
        onTrackOrder={handleTrackOrder}
        onCancelOrder={handleCancelOrder}
        onRefreshHistory={() => loadOrdersHistory()}
      />

      {prefsOpen && (
        <PreferencesModal
          profile={profile}
          onClose={() => setPrefsOpen(false)}
          onSave={handleSavePreferences}
        />
      )}

      <AiChatDrawer
        open={aiOpen}
        onClose={() => setAiOpen(false)}
        chatInput={chatInput}
        setChatInput={setChatInput}
        chatMessages={chatMessages}
        chatLoading={chatLoading}
        onSendMessage={handleSendAiMessage}
        onResetChat={handleResetChat}
      />

      <footer className="site-footer">
        <p>
          <strong>Twiggy Genie</strong> · Dietary-safe AI food discovery &amp;
          ordering powered by FastAPI, MongoDB, LangChain &amp; MCP
        </p>
      </footer>
    </div>
  );
}

export default App;
