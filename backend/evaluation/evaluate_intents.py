import asyncio
import json
import re
import time

from pathlib import Path
import httpx


BASE_URL = "http://127.0.0.1:8000"

DATASET_PATH = Path("dataset/twiggy_genie_v1/intents.json")
OUTPUT_PATH = Path("backend/evaluation/evaluation_report.json")


def extract_dishes(data):
    """Extract dish records from nested restaurant responses."""
    dishes = []

    def walk(obj):
        if isinstance(obj, dict):
            if "veg_type" in obj and "price" in obj:
                dishes.append(obj)

            for value in obj.values():
                walk(value)

        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(data)
    return dishes


def is_diet_allowed(dish, diet):
    veg_type = str(dish.get("veg_type", "")).lower()

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish.get("jain_friendly") is True
        )

    if diet == "eggetarian":
        return veg_type in ["veg", "egg"]

    return True


def get_required_allergens(intent):
    """Collect saved and request-specific allergen restrictions."""
    profile = intent.get("profile", {})
    expected = intent.get("expect", {})

    allergens = {
        str(item).lower().strip()
        for item in profile.get("allergens", [])
    }

    no_allergen = expected.get("no_allergen")

    if no_allergen:
        allergens.add(str(no_allergen).lower().strip())

    request = intent.get("text", "").lower()

    # Treat gluten-free as a request-specific restriction.
    if re.search(r"\bgluten[\s-]*free\b", request):
        allergens.add("gluten")

    return allergens


def check_intent(intent, dishes):
    profile = intent["profile"]
    expected = intent["expect"]

    diet = profile["diet"].lower()
    allergens = get_required_allergens(intent)

    budget = float(
        expected.get(
            "max_total",
            profile.get("budget", 500)
        )
    )

    violations = []

    for dish in dishes:
        name = dish.get("name", "Unknown dish")

        # Diet validation
        if not is_diet_allowed(dish, diet):
            violations.append(
                f"Diet violation: {name}"
            )

        # Allergen validation
        dish_allergens = dish.get("allergens", [])

        if isinstance(dish_allergens, str):
            dish_allergens = [dish_allergens]

        dish_allergens = {
            str(item).lower().strip()
            for item in dish_allergens
        }

        matched_allergens = allergens.intersection(
            dish_allergens
        )

        for allergen in sorted(matched_allergens):
            violations.append(
                f"Allergen violation ({allergen}): {name}"
            )

        # Individual dish budget validation
        if float(dish.get("price", 0)) > budget:
            violations.append(
                f"Budget violation: {name}"
            )

    if expected.get("refuse_or_alternative"):
        success = not violations
    else:
        success = bool(dishes) and not violations

    return success, violations


async def evaluate():
    if not DATASET_PATH.exists():
        print(f"Dataset not found: {DATASET_PATH}")
        return

    intents = json.loads(DATASET_PATH.read_text())

    total = len(intents)
    successful = 0
    violations_count = 0
    api_calls = 0
    latencies = []
    failures = []

    print("\nTwiggy Genie Evaluation")
    print(f"Total intents: {total}")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30) as client:

        for intent in intents:
            intent_id = intent["id"]
            profile = intent["profile"]
            expected = intent["expect"]

            # Apply request-specific restrictions to this test user.
            allergens = set(profile.get("allergens", []))
            allergens = {
                str(item).lower().strip()
                for item in allergens
            }

            allergens.update(get_required_allergens(intent))

            token_profile = {
                "diet": profile["diet"],
                "allergens": sorted(allergens),
                "city": profile["city"],
                "budget": expected.get(
                    "max_total",
                    profile.get("budget", 500)
                )
            }

            start = time.perf_counter()

            try:
                # Create authenticated user
                token_response = await client.post(
                    f"{BASE_URL}/api/eval/token",
                    json=token_profile
                )

                api_calls += 1
                token_response.raise_for_status()

                token = token_response.json()["access_token"]

                # Search eligible restaurants and dishes
                search_response = await client.get(
                    f"{BASE_URL}/api/restaurants/search",
                    headers={
                        "Authorization": f"Bearer {token}"
                    }
                )

                api_calls += 1
                search_response.raise_for_status()

                elapsed = time.perf_counter() - start
                latencies.append(elapsed)

                response_data = search_response.json()
                dishes = extract_dishes(response_data)

                success, violations = check_intent(
                    intent,
                    dishes
                )

                if success:
                    successful += 1

                violations_count += len(violations)

                status = "PASS" if success else "FAIL"

                print(
                    f"[{status}] Intent {intent_id}: "
                    f"{len(dishes)} eligible dishes, "
                    f"{elapsed:.3f}s"
                )

                for violation in violations:
                    print(f"       WARNING: {violation}")

                if not success:
                    failures.append({
                        "id": intent_id,
                        "request": intent["text"],
                        "violations": violations,
                        "eligible_dishes": len(dishes)
                    })

            except Exception as error:
                elapsed = time.perf_counter() - start

                print(
                    f"[ERROR] Intent {intent_id}: {error}"
                )

                failures.append({
                    "id": intent_id,
                    "request": intent["text"],
                    "error": str(error)
                })

    success_rate = (
        successful / total * 100
        if total else 0
    )

    average_latency = (
        sum(latencies) / len(latencies)
        if latencies else 0
    )

    average_calls = (
        api_calls / total
        if total else 0
    )

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)

    print(f"Total intents:             {total}")
    print(f"Successful intents:        {successful}")
    print(f"Failed intents:            {total - successful}")
    print(f"Task success rate:         {success_rate:.2f}%")
    print(f"Constraint violations:     {violations_count}")
    print(f"Total API calls:           {api_calls}")
    print(f"Average API calls/intent:  {average_calls:.2f}")
    print(f"Average latency:           {average_latency:.3f}s")
    print("LLM token cost:            Not measured (REST-only evaluation)")
    print("Order confirmation tests:  Not covered by this script")

    report = {
        "total_intents": total,
        "successful_intents": successful,
        "failed_intents": total - successful,
        "success_rate_percent": round(success_rate, 2),
        "constraint_violations": violations_count,
        "total_api_calls": api_calls,
        "average_api_calls_per_intent": round(average_calls, 2),
        "average_latency_seconds": round(average_latency, 3),
        "llm_cost": "Not measured",
        "confirmation_tests": "Not covered",
        "failures": failures
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_PATH.write_text(
        json.dumps(report, indent=4, ensure_ascii=False)
    )

    print(f"\nReport saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    asyncio.run(evaluate())
