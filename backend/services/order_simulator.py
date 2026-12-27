import asyncio
from datetime import datetime, timezone

from backend.database import orders_collection


ORDER_STATUSES = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
]


async def update_order_statuses():
    while True:
        active_orders = orders_collection.find({
            "status": {"$ne": "DELIVERED"}
        })

        for order in active_orders:
            current_status = order["status"]

            if current_status not in ORDER_STATUSES:
                continue

            current_index = ORDER_STATUSES.index(current_status)

            if current_index < len(ORDER_STATUSES) - 1:
                next_status = ORDER_STATUSES[current_index + 1]

                orders_collection.update_one(
                    {"order_id": order["order_id"]},
                    {
                        "$set": {
                            "status": next_status,
                            "updated_at": datetime.now(timezone.utc)
                        }
                    }
                )

                print(
                    f"Order {order['order_id']}: "
                    f"{current_status} -> {next_status}"
                )

        await asyncio.sleep(30)
