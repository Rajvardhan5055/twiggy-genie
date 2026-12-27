# Twiggy Genie — AI-Powered Food Ordering Agent

Twiggy Genie is a food-ordering project that allows users to discover restaurants, explore menus, manage carts, and place, track, or cancel orders through an authenticated Model Context Protocol (MCP) server.

## Key Features

- Restaurant discovery and menu browsing.
- Dietary preference and allergen filtering.
- Cart management and order summaries.
- Explicit confirmation before placing orders.
- Additional confirmation for orders above ₹2,000.
- Order tracking and cancellation.
- Automated order status simulation.
- Authenticated MCP tools for food-commerce operations.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| FastAPI | REST API backend |
| MongoDB | Database |
| MCP | Tool integration |
| LangChain MCP Adapters | MCP client integration |
| HTTPX | HTTP communication |
| Groq / LangChain | LLM experimentation |
| Git & GitHub | Version control |

## Architecture

```mermaid
flowchart TD
    A[User] --> B[Twiggy Genie Agent]
    B --> C[Tool Selection and Routing]
    C --> D[Authenticated MCP Client]
    D --> E[MCP Server]
    E --> F[Authentication and User Context]
    F --> G[Restaurant Tools]
    F --> H[Cart Tools]
    F --> I[Order Tools]
    G --> J[MongoDB]
    H --> J
    I --> J
    I --> K[Order Status Simulator]
```

## MCP Tools

The authenticated MCP server exposes eight tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## Order Workflow

1. Authenticate the user.
2. Discover restaurants and eligible dishes.
3. Add selected dishes to the cart.
4. Preview the order and calculate the total.
5. Ask for explicit user confirmation.
6. Place the order.
7. Track or cancel the order when permitted.

## Safety and Validation

- Enforces dietary and allergen restrictions.
- Checks restaurant availability before ordering.
- Validates cart items again during checkout.
- Uses authenticated user context for MCP operations.
- Checks order ownership before tracking or cancellation.
- Requires explicit confirmation before placing orders.
- Requires additional confirmation for orders above ₹2,000.

## Evaluation

The project includes a dataset of 120 restaurants, 3,000 dishes, and 40 sample user intents.

| Metric | Result |
|---|---:|
| Sample intents | 40 |
| Successful evaluations | 40 |
| Failed evaluations | 0 |
| Task success rate | 100% |
| Reported constraint violations | 0 |
| Average API calls | 2 |
| Average evaluation latency | 0.012 seconds |

The evaluation measures the REST API workflow and dietary/allergen constraints. It is not an independent benchmark of LLM reasoning or MCP performance. MCP tools and the complete order workflow were tested separately.

## Project Structure

```text
twiggy-genie/
├── backend/
│   ├── ai_agent/
│   ├── evaluation/
│   ├── mcp_server/
│   ├── routes/
│   ├── services/
│   ├── database.py
│   └── main.py
├── dataset/
│   └── twiggy_genie_v1/
├── README.md
└── requirements.txt
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Rajvardhan5055/twiggy-genie.git
cd twiggy-genie
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file:

```env
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=twiggy_genie
GROQ_API_KEY=your_groq_api_key
```

Keep your actual API keys private. Never commit `.env` to GitHub.

### 5. Start MongoDB

Make sure MongoDB is running locally.

### 6. Start the backend

```bash
python -m uvicorn backend.main:app --reload
```

## API and MCP Endpoints

- REST API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- MCP endpoint: `http://127.0.0.1:8000/mcp`

## Testing

```bash
python -m backend.evaluation.evaluate_intents
python -m backend.ai_agent.test_agent
python -m backend.mcp_server.test_http
```

## Future Improvements

- LLM-driven natural-language reasoning and tool selection.
- Improved conversational memory.
- Semantic restaurant and dish search.
- Streaming agent responses.
- Expanded evaluation and monitoring.

## Author

Rajvardhan Singh Thakur  
B.Tech Computer Science Engineering  
GitHub: [Rajvardhan5055](https://github.com/Rajvardhan5055)