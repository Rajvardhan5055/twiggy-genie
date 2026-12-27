
from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI

from backend.routes.auth import router as auth_router
from backend.routes.restaurants import router as restaurants_router
from backend.routes.cart import router as cart_router
from backend.routes.orders import router as orders_router

from backend.database import check_connection
from backend.services.order_simulator import update_order_statuses
from backend.mcp_server.server import mcp


# Create the MCP HTTP application
mcp_http_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not check_connection():
        raise RuntimeError("MongoDB connection failed")

    # Start the MCP session manager
    async with mcp.session_manager.run():

        simulator_task = asyncio.create_task(
            update_order_statuses()
        )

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

# Keep this mount AFTER all FastAPI routes
app.mount("/", mcp_http_app)





















