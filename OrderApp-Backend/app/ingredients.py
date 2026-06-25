from collections import defaultdict

from sqlalchemy.orm import Session

from . import models

def serialize_fridge_item(item: models.FridgeItem):
    return {
        "id": item.id,
        "name": item.name,
        "unit": item.unit,
        "quantity": item.quantity,
        "remark": item.remark or "",
        "updatedAt": item.updated_at.strftime("%Y-%m-%d %H:%M:%S") if item.updated_at else "",
    }


def serialize_product_ingredient(ingredient: models.ProductIngredient):
    return {
        "id": ingredient.id,
        "name": ingredient.name,
        "unit": ingredient.unit,
        "quantity": ingredient.quantity,
    }


def calculate_order_ingredient_shortages(db: Session, order: models.Order):
    if not order or not order.items:
        return []

    product_ids = {item.product_id for item in order.items if item.product_id}
    if not product_ids:
        return []

    ingredients = (
        db.query(models.ProductIngredient)
        .filter(models.ProductIngredient.product_id.in_(product_ids))
        .all()
    )
    ingredients_by_product = defaultdict(list)
    for ingredient in ingredients:
        ingredients_by_product[ingredient.product_id].append(ingredient)

    required = defaultdict(int)
    for order_item in order.items:
        for ingredient in ingredients_by_product.get(order_item.product_id, []):
            key = (ingredient.name, ingredient.unit)
            required[key] += ingredient.quantity * order_item.quantity

    if not required:
        return []

    fridge_items = db.query(models.FridgeItem).all()
    available = defaultdict(int)
    for item in fridge_items:
        available[(item.name, item.unit)] += item.quantity

    shortages = []
    for (name, unit), required_quantity in sorted(required.items()):
        available_quantity = available.get((name, unit), 0)
        shortage_quantity = max(required_quantity - available_quantity, 0)
        if shortage_quantity <= 0:
            continue

        shortages.append({
            "name": name,
            "unit": unit,
            "requiredQuantity": required_quantity,
            "availableQuantity": available_quantity,
            "shortageQuantity": shortage_quantity,
        })

    return shortages


def build_fridge_product_recommendations(db: Session, serialize_product, ingredient_name: str | None = None):
    selected_ingredient = (ingredient_name or "").strip()
    ingredients = db.query(models.ProductIngredient).all()
    if not ingredients:
        return {"canCook": [], "almostCook": []}

    product_ids_with_recipes = {ingredient.product_id for ingredient in ingredients}
    if selected_ingredient:
        product_ids_with_recipes = {
            ingredient.product_id
            for ingredient in ingredients
            if ingredient.name == selected_ingredient
        }
    if not product_ids_with_recipes:
        return {"canCook": [], "almostCook": []}

    ingredients_by_product = defaultdict(list)
    for ingredient in ingredients:
        if ingredient.product_id in product_ids_with_recipes:
            ingredients_by_product[ingredient.product_id].append(ingredient)

    fridge_items = db.query(models.FridgeItem).all()
    available = defaultdict(int)
    for item in fridge_items:
        available[(item.name, item.unit)] += item.quantity

    products = (
        db.query(models.Product)
        .filter(models.Product.id.in_(product_ids_with_recipes))
        .order_by(models.Product.id)
        .all()
    )

    can_cook = []
    almost_cook = []
    for product in products:
        shortages = []
        for ingredient in ingredients_by_product.get(product.id, []):
            available_quantity = available.get((ingredient.name, ingredient.unit), 0)
            shortage_quantity = max(ingredient.quantity - available_quantity, 0)
            if shortage_quantity <= 0:
                continue
            shortages.append({
                "name": ingredient.name,
                "unit": ingredient.unit,
                "requiredQuantity": ingredient.quantity,
                "availableQuantity": available_quantity,
                "shortageQuantity": shortage_quantity,
            })

        recommendation = {
            "product": serialize_product(product),
            "shortages": shortages,
            "matchedIngredient": selected_ingredient,
        }
        if not shortages:
            can_cook.append(recommendation)
        elif len(shortages) <= 2:
            almost_cook.append(recommendation)

    return {
        "canCook": can_cook,
        "almostCook": almost_cook,
    }
