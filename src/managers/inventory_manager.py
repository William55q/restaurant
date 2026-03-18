"""
库存管理器
Inventory manager for Restaurant Simulation System
"""

from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from src.models.inventory import Ingredient, IngredientPurchase, IngredientUsage
from src.models.dish import Dish, DishIngredient


class InventoryManager:
    """库存管理器"""

    def __init__(self, db_session: Session):
        self.db = db_session

    def add_ingredient(self, ingredient_data: Dict) -> int:
        """添加食材"""
        ingredient = Ingredient(
            name=ingredient_data['name'],
            stock=ingredient_data.get('stock', 0),
            unit=ingredient_data.get('unit', 'g'),
            shelf_life=ingredient_data.get('shelf_life', 7),
            restock_cycle=ingredient_data.get('restock_cycle', 3),
            last_restock_date=datetime.now(),
            status='normal'
        )
        self.db.add(ingredient)
        self.db.commit()
        return ingredient.id

    def consume_ingredients(self, dish_id: int) -> bool:
        """消耗食材"""
        dish = self.db.query(Dish).filter(Dish.id == dish_id).first()
        if not dish:
            return False

        for ingredient in dish.ingredients:
            ing = self.db.query(Ingredient).filter(
                Ingredient.id == ingredient.ingredient_id
            ).first()

            if ing:
                ing.stock -= ingredient.amount
                if ing.stock < 0:
                    ing.stock = 0
                    ing.status = 'out_of_stock'
                elif ing.stock < 100:
                    ing.status = 'low'
                else:
                    ing.status = 'normal'

                usage = IngredientUsage(
                    ingredient_id=ingredient.ingredient_id,
                    dish_id=dish_id,
                    amount=ingredient.amount
                )
                self.db.add(usage)

        self.db.commit()
        return True

    def restock_ingredient(self, ingredient_id: int, amount: float, cost: float) -> bool:
        """补货"""
        ingredient = self.db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
        if ingredient:
            ingredient.stock += amount
            ingredient.last_restock_date = datetime.now()
            ingredient.status = 'normal'

            purchase = IngredientPurchase(
                ingredient_id=ingredient_id,
                amount=amount,
                cost=cost
            )
            self.db.add(purchase)
            self.db.commit()
            return True
        return False

    def check_restock_needed(self) -> List[int]:
        """检查需要补货的食材"""
        ingredients = self.db.query(Ingredient).filter(
            Ingredient.status.in_(['low', 'out_of_stock'])
        ).all()
        return [ing.id for ing in ingredients]
