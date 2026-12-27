
import { useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function App() {
  const [profile, setProfile] = useState({
    diet: "veg",
    allergens: "",
    city: "",
    budget: 500,
  });

  const [token, setToken] = useState("");
  const [authMode, setAuthMode] = useState("register");

  const [authForm, setAuthForm] = useState({
    name: "",
    email: "",
    password: "",
  });

  const [restaurants, setRestaurants] = useState([]);
  const [cart, setCart] = useState(null);
  const [preview, setPreview] = useState(null);
  const [orderId, setOrderId] = useState("");
  const [order, setOrder] = useState(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  // AI chat state
  const [chatInput, setChatInput] = useState("");
  const [chatMessages, setChatMessages] = useState([]);
  const [chatLoading, setChatLoading] = useState(false);

  async function request(path, method = "GET", body = null) {
    const response = await fetch(`${API}${path}`, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      ...(body !== null ? { body: JSON.stringify(body) } : {}),
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || data.message || "Request failed");
    }

    return data;
  }

  // REGISTER / LOGIN
  async function createSession(e) {
    e.preventDefault();
    setLoading(true);
    setMessage("");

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

      const endpoint = isRegister
        ? "/api/auth/register"
        : "/api/auth/login";

      const response = await fetch(`${API}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Authentication failed");
      }

      const accessToken = result.access_token;

      if (!accessToken) {
        throw new Error("Authentication succeeded but no token was returned.");
      }

      if (!isRegister) {
        const profileResponse = await fetch(`${API}/api/me`, {
          headers: {
            Authorization: `Bearer ${accessToken}`,
          },
        });

        const userData = await profileResponse.json();

        if (!profileResponse.ok) {
          throw new Error(userData.detail || "Could not load profile");
        }

        setProfile({
          ...userData.profile,
          allergens: (userData.profile.allergens || []).join(", "),
        });
      }

      const restaurantResponse = await fetch(
        `${API}/api/restaurants/search?limit=10`,
        {
          headers: {
            Authorization: `Bearer ${accessToken}`,
          },
        }
      );

      const restaurantsData = await restaurantResponse.json();

      if (!restaurantResponse.ok) {
        throw new Error(
          restaurantsData.detail || "Restaurant search failed"
        );
      }

      setToken(accessToken);
      setRestaurants(restaurantsData.restaurants || []);
      setMessage(
        `Welcome! Found ${restaurantsData.total_restaurants} restaurants.`
      );

      setAuthForm({
        name: "",
        email: "",
        password: "",
      });
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function searchRestaurants() {
    try {
      setLoading(true);
      const data = await request("/api/restaurants/search?limit=20");
      setRestaurants(data.restaurants || []);
      setMessage(`Found ${data.total_restaurants} restaurants.`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function addToCart(dishId) {
    try {
      const data = await request("/api/cart/add", "POST", {
        dish_id: dishId,
        quantity: 1,
      });

      setCart(data.cart);
      setMessage(data.message || "Dish added to cart.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function viewCart() {
    try {
      const data = await request("/api/cart");
      setCart(data);
      setMessage(data.message || "Cart loaded.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function clearCart() {
    try {
      const data = await request("/api/cart", "DELETE");
      setCart({ items: [], total: 0 });
      setPreview(null);
      setMessage(data.message || "Cart cleared successfully.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function checkout() {
    try {
      const data = await request("/api/order/preview", "POST");
      setPreview(data);
      setMessage(data.message || "Review your order before confirming.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function placeOrder() {
    if (!preview?.confirmation_id) return;

    try {
      const data = await request("/api/order/place", "POST", {
        confirmation_id: preview.confirmation_id,
        confirmed: true,
        high_value_confirmed: Number(preview.total) > 2000,
      });

      setOrderId(data.order_id);
      setOrder(data);
      setPreview(null);
      setCart(null);
      setMessage(data.message || "Order placed successfully!");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function trackOrder() {
    if (!orderId.trim()) {
      setMessage("Enter an order ID first.");
      return;
    }

    try {
      const data = await request(
        `/api/order/${encodeURIComponent(orderId.trim())}/track`
      );

      setOrder(data);
      setMessage("Order details loaded.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  async function cancelOrder() {
    if (!orderId.trim()) return;

    try {
      const data = await request(
        `/api/order/${encodeURIComponent(orderId.trim())}/cancel`,
        "POST"
      );

      setOrder(data);
      setMessage(data.message || "Order cancelled.");
    } catch (error) {
      setMessage(error.message);
    }
  }

  // AI chat
  async function sendChat(e) {
    e.preventDefault();

    const messageText = chatInput.trim();

    if (!messageText || chatLoading) return;

    setChatMessages((prev) => [
      ...prev,
      { role: "user", content: messageText },
    ]);

    setChatInput("");
    setChatLoading(true);

    try {
      const data = await request("/api/ai/chat", "POST", {
        message: messageText,
      });

      setChatMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply },
      ]);
    } catch (error) {
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Error: ${error.message}`,
        },
      ]);
    } finally {
      setChatLoading(false);
    }
  }

  const money = (value) => `₹${Number(value || 0).toFixed(2)}`;

  return (
    <div className="app">
      <header className="navbar">
        <div className="brand">
          <span className="brand-icon">🍽️</span>
          <span>Twiggy <b>Genie</b></span>
        </div>

        <span className={`connection ${token ? "connected" : ""}`}>
          {token ? "● Session active" : "● Not connected"}
        </span>
      </header>

      <main className="container">
        <section className="hero">
          <div>
            <p className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</p>
            <h1>
              Good food.<br />
              <span>Made simple.</span>
            </h1>
            <p className="hero-text">
              Discover restaurants, find dishes that match your preferences,
              and order with confidence.
            </p>
          </div>

          <div className="hero-art">🥗</div>
        </section>

        {message && (
          <div className="notice" role="status">
            {message}
          </div>
        )}

        {/* LOGIN AND REGISTRATION */}
        {!token ? (
          <section className="panel profile-panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">WELCOME TO TWIGGY GENIE</p>

                <h2>
                  {authMode === "register"
                    ? "Create your account"
                    : "Welcome back"}
                </h2>

                <p>
                  {authMode === "register"
                    ? "Register to start ordering smarter."
                    : "Login to continue to your food assistant."}
                </p>
              </div>

              <span className="heading-icon">👤</span>
            </div>

            <div className="auth-tabs">
              <button
                type="button"
                className={
                  authMode === "login"
                    ? "primary-button"
                    : "secondary-button"
                }
                onClick={() => {
                  setAuthMode("login");
                  setMessage("");
                }}
              >
                Login
              </button>

              <button
                type="button"
                className={
                  authMode === "register"
                    ? "primary-button"
                    : "secondary-button"
                }
                onClick={() => {
                  setAuthMode("register");
                  setMessage("");
                }}
              >
                Register
              </button>
            </div>

            <form onSubmit={createSession} className="profile-form">
              {authMode === "register" && (
                <label>
                  Full Name
                  <input
                    type="text"
                    placeholder="Enter your name"
                    value={authForm.name}
                    onChange={(e) =>
                      setAuthForm({
                        ...authForm,
                        name: e.target.value,
                      })
                    }
                    required
                  />
                </label>
              )}

              <label>
                Email
                <input
                  type="email"
                  placeholder="Enter your email"
                  value={authForm.email}
                  onChange={(e) =>
                    setAuthForm({
                      ...authForm,
                      email: e.target.value,
                    })
                  }
                  required
                />
              </label>

              <label>
                Password
                <input
                  type="password"
                  placeholder="Minimum 8 characters"
                  minLength={8}
                  value={authForm.password}
                  onChange={(e) =>
                    setAuthForm({
                      ...authForm,
                      password: e.target.value,
                    })
                  }
                  required
                />
              </label>

              {authMode === "register" && (
                <>
                  <label>
                    Your city
                    <input
                      type="text"
                      placeholder="e.g. Bengaluru"
                      value={profile.city}
                      onChange={(e) =>
                        setProfile({
                          ...profile,
                          city: e.target.value,
                        })
                      }
                      required
                    />
                  </label>

                  <label>
                    Food preference
                    <select
                      value={profile.diet}
                      onChange={(e) =>
                        setProfile({
                          ...profile,
                          diet: e.target.value,
                        })
                      }
                    >
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>

                  <label>
                    Allergens to avoid
                    <input
                      placeholder="e.g. peanut, tree_nut"
                      value={profile.allergens}
                      onChange={(e) =>
                        setProfile({
                          ...profile,
                          allergens: e.target.value,
                        })
                      }
                    />
                    <small>Separate multiple allergens with commas.</small>
                  </label>

                  <label>
                    Maximum dish budget (₹)
                    <input
                      type="number"
                      min="1"
                      required
                      value={profile.budget}
                      onChange={(e) =>
                        setProfile({
                          ...profile,
                          budget: e.target.value,
                        })
                      }
                    />
                  </label>
                </>
              )}

              <button
                type="submit"
                className="primary-button"
                disabled={loading}
              >
                {loading
                  ? "Please wait..."
                  : authMode === "register"
                  ? "Create Account →"
                  : "Login →"}
              </button>
            </form>
          </section>
        ) : (
          <>
            {/* RESTAURANTS */}
            <section className="section-block">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">EXPLORE</p>
                  <h2>Restaurants for you</h2>
                  <p>Filtered using your food preferences and budget.</p>
                </div>

                <button
                  className="secondary-button"
                  onClick={searchRestaurants}
                >
                  ↻ Refresh
                </button>
              </div>

              <div className="restaurant-grid">
                {restaurants.map((restaurant) => (
                  <article
                    className="restaurant-card"
                    key={restaurant.restaurant_id}
                  >
                    <div className="restaurant-top">
                      <span className="restaurant-emoji">🍛</span>
                      <span className="rating">
                        ★ {restaurant.rating ?? "—"}
                      </span>
                    </div>

                    <h3>{restaurant.name}</h3>

                    <p className="muted">
                      {restaurant.cuisine || "Restaurant"} · {restaurant.city}
                    </p>

                    <div className="dish-list">
                      {(restaurant.dishes || []).map((dish) => (
                        <div className="dish" key={dish.id}>
                          <div>
                            <strong>{dish.name}</strong>
                            <p>{money(dish.price)} · {dish.veg_type}</p>
                          </div>

                          <button
                            className="add-button"
                            onClick={() => addToCart(dish.id)}
                          >
                            + Add
                          </button>
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>

              {restaurants.length === 0 && (
                <div className="empty-state">
                  No restaurants found. Try refreshing.
                </div>
              )}
            </section>

            {/* CART AND ORDER MANAGEMENT */}
            <section className="section-block two-column">
              <div className="panel">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">YOUR SELECTION</p>
                    <h2>Shopping cart</h2>
                  </div>

                  <span className="heading-icon">🛒</span>
                </div>

                <div className="cart-actions">
                  <button className="primary-button" onClick={viewCart}>
                    View my cart
                  </button>

                  <button className="secondary-button" onClick={clearCart}>
                    Clear cart
                  </button>
                </div>

                {cart && (
                  <div className="result-box">
                    <p>
                      <strong>{cart.restaurant_name || "Your cart"}</strong>
                    </p>

                    {(cart.items || []).map((item, index) => (
                      <div
                        className="result-row"
                        key={item.dish_id || index}
                      >
                        <span>
                          {item.name} × {item.quantity}
                        </span>

                        <strong>
                          {money(
                            item.subtotal ??
                              Number(item.price) * Number(item.quantity || 1)
                          )}
                        </strong>
                      </div>
                    ))}

                    <div className="total-row">
                      <span>Total</span>
                      <strong>{money(cart.total)}</strong>
                    </div>

                    <button className="primary-button" onClick={checkout}>
                      Preview checkout →
                    </button>
                  </div>
                )}
              </div>

              <div className="panel">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">ORDER MANAGEMENT</p>
                    <h2>Track your order</h2>
                  </div>

                  <span className="heading-icon">📦</span>
                </div>

                <label>
                  Order ID
                  <input
                    placeholder="Enter your order ID"
                    value={orderId}
                    onChange={(e) => setOrderId(e.target.value)}
                  />
                </label>

                <button className="primary-button" onClick={trackOrder}>
                  Track order
                </button>

                {order && (
                  <div className="result-box">
                    <p>
                      <strong>Order:</strong> {order.order_id || orderId}
                    </p>

                    <p>
                      <strong>Status:</strong> {order.status}
                    </p>

                    {order.restaurant && (
                      <p>
                        <strong>Restaurant:</strong> {order.restaurant}
                      </p>
                    )}

                    {order.total !== undefined && (
                      <p>
                        <strong>Total:</strong> {money(order.total)}
                      </p>
                    )}

                    <button className="danger-button" onClick={cancelOrder}>
                      Cancel order
                    </button>
                  </div>
                )}
              </div>
            </section>

            {/* CHECKOUT */}
            {preview && (
              <section className="panel checkout-panel">
                <p className="eyebrow">FINAL REVIEW</p>
                <h2>Confirm your order</h2>
                <p>{preview.restaurant}</p>

                {(preview.items || []).map((item, index) => (
                  <div
                    className="result-row"
                    key={item.dish_id || index}
                  >
                    <span>
                      {item.name} × {item.quantity}
                    </span>

                    <strong>{money(item.subtotal)}</strong>
                  </div>
                ))}

                <div className="total-row">
                  <span>Order total</span>
                  <strong>{money(preview.total)}</strong>
                </div>

                {Number(preview.total) > 2000 && (
                  <p className="warning">
                    This order exceeds ₹2,000 and requires additional
                    confirmation.
                  </p>
                )}

                <button className="primary-button" onClick={placeOrder}>
                  Confirm and place order
                </button>
              </section>
            )}

            {/* AI CHAT */}
            <section className="panel section-block">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">AI FOOD ASSISTANT</p>
                  <h2>Chat with Twiggy Genie</h2>
                  <p>
                    Find restaurants, explore menus and manage your orders.
                  </p>
                </div>

                <span className="heading-icon">🤖</span>
              </div>

              <div
                style={{
                  minHeight: "180px",
                  maxHeight: "350px",
                  overflowY: "auto",
                  padding: "15px",
                  background: "#fffaf4",
                  borderRadius: "12px",
                  marginBottom: "15px",
                }}
              >
                {chatMessages.length === 0 && (
                  <p className="muted">
                    Try: "Find restaurants for me."
                  </p>
                )}

                {chatMessages.map((item, index) => (
                  <div
                    key={index}
                    style={{
                      marginBottom: "14px",
                      textAlign: item.role === "user" ? "right" : "left",
                    }}
                  >
                    <strong>
                      {item.role === "user" ? "You" : "Twiggy Genie"}
                    </strong>

                    <p
                      style={{
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                      }}
                    >
                      {item.content}
                    </p>
                  </div>
                ))}

                {chatLoading && <p>Twiggy Genie is thinking...</p>}
              </div>

              <form
                onSubmit={sendChat}
                style={{ display: "flex", gap: "10px" }}
              >
                <input
                  type="text"
                  placeholder="Ask me about food or your order..."
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  disabled={chatLoading}
                  style={{ flex: 1 }}
                />

                <button
                  type="submit"
                  className="primary-button"
                  disabled={chatLoading || !chatInput.trim()}
                >
                  Send →
                </button>
              </form>
            </section>
          </>
        )}
      </main>

      <footer>
        Twiggy Genie · Food ordering powered by AI and MCP
      </footer>
    </div>
  );
}

export default App;
