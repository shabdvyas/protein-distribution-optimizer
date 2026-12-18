"""Protein distribution optimizer.

Calculates a daily protein target from body mass and goal, then spreads
it across meals so each meal reaches a useful per-meal amount instead of
loading everything into dinner.
"""
from dataclasses import dataclass

GOAL_FACTORS = {"maintain": 1.2, "build_muscle": 1.8, "lose_fat": 2.0,
                "endurance": 1.6, "teen_athlete": 1.7}

FOODS = [  # name, protein grams per serving, vegetarian
    ("Greek yogurt (200 g)", 18, True), ("Paneer (100 g)", 18, True),
    ("Dal, cooked (1 cup)", 12, True), ("Soya chunks (50 g dry)", 26, True),
    ("Milk (250 ml)", 8, True), ("Peanut butter (2 tbsp)", 8, True),
    ("Eggs (2)", 12, False), ("Chicken breast (100 g)", 31, False),
    ("Fish (100 g)", 22, False), ("Whey scoop", 24, True),
]


@dataclass
class MealPlan:
    meal: str
    target_g: float
    suggestions: list


def daily_target(weight_kg, goal):
    if goal not in GOAL_FACTORS:
        raise ValueError(f"goal must be one of {sorted(GOAL_FACTORS)}")
    if not 25 <= weight_kg <= 250:
        raise ValueError("weight_kg looks unrealistic")
    return weight_kg * GOAL_FACTORS[goal]


def distribute(total_g, meals=("Breakfast", "Lunch", "Snack", "Dinner")):
    """Weighted split; snacks get less, main meals reach ~0.4 g/kg each."""
    weights = {"Breakfast": 0.27, "Lunch": 0.30, "Snack": 0.13,
               "Dinner": 0.30}
    plans = []
    for meal in meals:
        share = weights.get(meal, 1 / len(meals))
        plans.append(MealPlan(meal, round(total_g * share, 1), []))
    drift = round(total_g - sum(p.target_g for p in plans), 1)
    plans[-1].target_g = round(plans[-1].target_g + drift, 1)
    return plans


def suggest_foods(target_g, vegetarian=False, limit=3):
    """Greedy combo of foods that reaches the target with few items."""
    pool = [f for f in FOODS if not vegetarian or f[2]]
    pool.sort(key=lambda f: -f[1])
    chosen, total = [], 0
    for name, grams, _ in pool:
        if total >= target_g or len(chosen) >= limit:
            break
        if total + grams <= target_g + 12:
            chosen.append((name, grams))
            total += grams
    return chosen, total


def analyse_current_intake(meals_g, target_g):
    total = sum(meals_g.values())
    weak = [meal for meal, grams in meals_g.items() if grams < 20]
    return {
        "total_g": total,
        "percent_of_target": round(100 * total / target_g),
        "weak_meals_under_20g": weak,
        "evenness": "good" if not weak else "skewed - spread protein out",
    }


def format_plan(weight_kg, goal, vegetarian=False):
    total = daily_target(weight_kg, goal)
    lines = [f"Daily protein target: {total:.0f} g "
             f"({GOAL_FACTORS[goal]} g/kg, goal: {goal})"]
    for plan in distribute(total):
        foods, grams = suggest_foods(plan.target_g, vegetarian)
        food_text = " + ".join(f"{n} [{g}g]" for n, g in foods)
        lines.append(f"  {plan.meal:10s} target {plan.target_g:5.1f} g"
                     f"  -> {food_text} = {grams} g")
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_plan(58, "teen_athlete", vegetarian=True))
    print(analyse_current_intake(
        {"Breakfast": 10, "Lunch": 28, "Snack": 6, "Dinner": 40},
        daily_target(58, "teen_athlete")))
