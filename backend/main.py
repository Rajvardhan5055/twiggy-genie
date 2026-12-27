from backend.routes.ai import router as ai_router
from contextlib import asynccontextmanager
import asyncio
from backend.routes.ai import router as ai_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes.auth import router as auth_router
from backend.routes.restaurants import router as restaurants_router
from backend.routes.cart import router as cart_router
from backend.routes.orders import router as orders_router

from backend.database import check_connection
from backend.services.order_simulator import update_order_statuses
from backend.mcp_server.server import mcp


mcp_http_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not check_connection():
        raise RuntimeError("MongoDB connection failed")

    async with mcp.session_manager.run():
        simulator_task = asyncio.create_task(update_order_statuses())

        try:
            yield
        finally:
            simulator_task.cancel()
            try:
                await simulator_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="Twiggy Genie API",
    description="Food commerce backend for Twiggy Genie",
    version="1.0.0",
    lifespan=lifespan
)


# Enable frontend-to-backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
	"https://twiggy-genie-rose-eta.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


app.include_router(auth_router)
app.include_router(restaurants_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(ai_router)
app.include_router(ai_router)
# Keep MCP mounted after the API routes
app.mount("/", mcp_http_app)



















