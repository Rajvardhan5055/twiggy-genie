
import json
from pathlib import Path
from pymongo import ReplaceOne

from backend.database import (
    restaurants_collection,
    dishes_collection,
    db
)

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = BASE_DIR / "dataset" / "twiggy_genie_v1"


def load_json(filename):
    file_path = DATASET_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def import_restaurants():
    restaurants = load_json("restaurants.json")

    operations = [
        ReplaceOne(
            {"id": restaurant["id"]},
            restaurant,
            upsert=True
        )
        for restaurant in restaurants
    ]

    if operations:
        restaurants_collection.bulk_write(operations)

    print(f"Restaurants imported: {len(restaurants)}")


def import_dishes():
    dishes = load_json("dishes.json")

    operations = [
        ReplaceOne(
            {"id": dish["id"]},
            dish,
            upsert=True
        )
        for dish in dishes
    ]

    if operations:
        dishes_collection.bulk_write(operations)

    print(f"Dishes imported: {len(dishes)}")


def create_indexes():
    restaurants_collection.create_index("id", unique=True)
    restaurants_collection.create_index("city")

    dishes_collection.create_index("id", unique=True)
    dishes_collection.create_index("restaurant_id")
    dishes_collection.create_index(
        [("restaurant_id", 1), ("price", 1)]
    )

    print("Database indexes created successfully!")


if __name__ == "__main__":
    import_restaurants()
    import_dishes()
    create_indexes()

    print("\nDataset import completed!")
    print("Total restaurants:", restaurants_collection.count_documents({}))
    print("Total dishes:", dishes_collection.count_documents({}))

