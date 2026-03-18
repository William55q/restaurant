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
        self.db.flush()
        self._update_status(ingredient)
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

    def get_ingredient(self, ingredient_id: int) -> Optional[Ingredient]:
        """获取单个食材"""
        return self.db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()

    def get_all_ingredients(self) -> List[Ingredient]:
        """获取所有食材"""
        return self.db.query(Ingredient).all()

    def update_stock(self, ingredient_id: int, amount: float) -> bool:
        """更新库存"""
        ingredient = self.db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()
        if ingredient:
            ingredient.stock = amount
            self._update_status(ingredient)
            self.db.commit()
            return True
        return False

    def _update_status(self, ingredient: Ingredient):
        """更新食材状态"""
        if ingredient.stock <= 0:
            ingredient.status = 'out_of_stock'
        elif ingredient.stock < 100:
            ingredient.status = 'low'
        else:
            ingredient.status = 'normal'

    def get_ingredient_usage_stats(self, ingredient_id: int, days: int = 7) -> Dict:
        """获取食材使用统计"""
        start_date = datetime.now() - timedelta(days=days)

        purchases = self.db.query(func.sum(IngredientPurchase.amount)).filter(
            IngredientPurchase.ingredient_id == ingredient_id,
            IngredientPurchase.purchase_date >= start_date
        ).scalar() or 0

        usage = self.db.query(func.sum(IngredientUsage.amount)).filter(
            IngredientUsage.ingredient_id == ingredient_id,
            IngredientUsage.usage_time >= start_date
        ).scalar() or 0

        ingredient = self.db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()

        if not ingredient:
            return {}

        daily_usage = usage / days if days > 0 else 0
        days_until_empty = ingredient.stock / daily_usage if daily_usage > 0 else float('inf')

        return {
            'ingredient_name': ingredient.name,
            'current_stock': ingredient.stock,
            'purchased_last_7_days': purchases,
            'used_last_7_days': usage,
            'daily_usage': round(daily_usage, 2),
            'days_until_empty': round(days_until_empty, 2),
            'status': ingredient.status
        }

    def get_low_stock_alerts(self) -> List[Dict]:
        """获取低库存预警"""
        ingredients = self.db.query(Ingredient).filter(
            Ingredient.status.in_(['low', 'out_of_stock'])
        ).all()

        alerts = []
        for ing in ingredients:
            stats = self.get_ingredient_usage_stats(ing.id)
            alerts.append({
                'ingredient_id': ing.id,
                'ingredient_name': ing.name,
                'current_stock': ing.stock,
                'unit': ing.unit,
                'status': ing.status,
                'days_until_empty': stats.get('days_until_empty', 0)
            })

        return alerts

    def get_inventory_summary(self) -> Dict:
        """获取库存汇总"""
        ingredients = self.get_all_ingredients()

        total_stock = 0
        status_counts = {
            'normal': 0,
            'low': 0,
            'out_of_stock': 0
        }

        for ing in ingredients:
            total_stock += ing.stock
            status_counts[ing.status] = status_counts.get(ing.status, 0) + 1

        return {
            'total_ingredients': len(ingredients),
            'total_stock': round(total_stock, 2),
            'status_counts': status_counts,
            'low_stock_count': status_counts.get('low', 0) + status_counts.get('out_of_stock', 0)
        }

    def auto_restock(self):
        """自动补货"""
        low_stock_ingredients = self.check_restock_needed()

        for ingredient_id in low_stock_ingredients:
            ingredient = self.db.query(Ingredient).filter(Ingredient.id == ingredient_id).first()

            if ingredient:
                restock_amount = ingredient.restock_cycle * 100
                cost = restock_amount * 0.5

                self.restock_ingredient(ingredient_id, restock_amount, cost)

    def get_waste_report(self, days: int = 30) -> Dict:
        """获取浪费报告"""
        start_date = datetime.now() - timedelta(days=days)

        wasted_ingredients = self.db.query(Ingredient).filter(
            Ingredient.last_restock_date < start_date,
            Ingredient.stock > 0
        ).all()

        total_waste = 0
        waste_details = []

        for ing in wasted_ingredients:
            waste_details.append({
                'ingredient_id': ing.id,
                'ingredient_name': ing.name,
                'wasted_amount': ing.stock,
                'unit': ing.unit,
                'last_restock_date': ing.last_restock_date
            })
            total_waste += ing.stock

        return {
            'total_waste': round(total_waste, 2),
            'waste_count': len(waste_details),
            'waste_details': waste_details
        }
