
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "twiggy_genie")

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)

db = client[DATABASE_NAME]

# Collections
users_collection = db["users"]
restaurants_collection = db["restaurants"]
dishes_collection = db["dishes"]
carts_collection = db["carts"]
orders_collection = db["orders"]
confirmations_collection = db["confirmations"]


def check_connection():
    try:
        client.admin.command("ping")
        print("MongoDB connected successfully!")
        return True
    except Exception as error:
        print(f"MongoDB connection failed: {error}")
        return False

