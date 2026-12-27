# Twiggy Genie — System Architecture

## 1. Project Overview

Twiggy Genie is a food-ordering system built using FastAPI, MongoDB, and the Model Context Protocol (MCP).

It allows authenticated users to discover restaurants, browse menus, manage carts, and place, track, and cancel orders.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[User] --> B[AI Agent]
    B --> C[Tool Selection and Routing]
    C --> D[Authenticated MCP Client]
    D --> E[MCP Server]
    E --> F[Token Verification]
    F --> G[User Context]
    G --> H[Restaurant Tools]
    G --> I[Cart Tools]
    G --> J[Order Tools]
    H --> K[(MongoDB)]
    I --> K
    J --> K
    J --> L[Order Status Simulator]
```

## 3. Main Components

### A. FastAPI Backend

FastAPI handles REST API requests, authentication, restaurant discovery, cart operations, and order management.

Main routes:

- `auth.py` — user authentication and token generation.
- `restaurants.py` — restaurant search and menu retrieval.
- `cart.py` — adding and viewing cart items.
- `orders.py` — order preview, placement, tracking, and cancellation.

### B. MongoDB Database

MongoDB stores the application's data, including:

- User profiles and authentication token hashes.
- Restaurant information.
- Dish information.
- Shopping carts.
- Orders and order confirmations.

### C. MCP Server

The MCP server exposes backend functionality as tools that an AI agent can call.

It provides eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

### D. Authentication

The application uses bearer-token authentication.

1. The user requests an evaluation token.
2. The backend creates a user and generates an access token.
3. The token hash is stored in MongoDB.
4. The MCP client sends the token in the Authorization header.
5. The MCP token verifier checks the token.
6. The server retrieves the authenticated user's context.

MCP tools use the authenticated user context instead of accepting a user ID directly from the agent.

### E. AI Agent

The agent receives natural-language food-ordering requests and selects the appropriate MCP tool using its tool-selection and routing logic.

The current implementation uses deterministic keyword-based routing and extracts required parameters from user messages.

The agent maintains order confirmation state and handles multi-step ordering operations.

## 4. Order Lifecycle

```mermaid
flowchart TD
    A[User Request] --> B[Restaurant Search]
    B --> C[Menu Selection]
    C --> D[Add Items to Cart]
    D --> E[Preview Order]
    E --> F{User Confirms?}
    F -->|No| G[Wait for Confirmation]
    F -->|Yes| H{Total Above ₹2,000?}
    H -->|Yes| I[Request Additional Confirmation]
    H -->|No| J[Place Order]
    I --> J
    J --> K[Order Status: PLACED]
    K --> L[Track or Cancel Order]
```

The backend validates cart items, restaurant availability, user ownership, and confirmation details before processing orders.

## 5. Safety and Business Rules

- Dietary preferences are checked before dishes are returned or added to the cart.
- Allergen restrictions are enforced.
- Closed restaurants cannot accept new orders.
- Cart items are validated again during checkout.
- Orders require explicit confirmation.
- Orders above