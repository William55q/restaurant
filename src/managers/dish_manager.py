"""
菜品管理器
Dish manager for Restaurant Simulation System
"""

from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from src.models.dish import Dish, DishIngredient, DishProcess


class DishManager:
    """菜品管理器"""

    def __init__(self, db_session: Session):
        """
        初始化菜品管理器

        Args:
            db_session: 数据库会话
        """
        self.db = db_session

    def add_dish(self, dish_data: Dict) -> int:
        """
        添加新菜品

        Args:
            dish_data: 菜品数据字典

        Returns:
            菜品ID
        """
        dish = Dish(
            name=dish_data['name'],
            price=dish_data['price'],
            profit_rate=dish_data.get('profit_rate', 0.0),
            avg_prep_time=dish_data.get('avg_prep_time', 0),
            status=dish_data.get('status', 'active'),
            sales_count=0
        )
        self.db.add(dish)
        self.db.flush()

        for ingredient_data in dish_data.get('ingredients', []):
            ingredient = DishIngredient(
                dish_id=dish.id,
                ingredient_id=ingredient_data['ingredient_id'],
                amount=ingredient_data['amount'],
                unit=ingredient_data.get('unit', 'g')
            )
            self.db.add(ingredient)

        for process_data in dish_data.get('processes', []):
            process = DishProcess(
                dish_id=dish.id,
                step_order=process_data['step_order'],
                process_type=process_data['process_type'],
                duration=process_data['duration']
            )
            self.db.add(process)

        self.db.commit()
        return dish.id

    def get_dish(self, dish_id: int) -> Optional[Dish]:
        """
        获取菜品信息

        Args:
            dish_id: 菜品ID

        Returns:
            菜品对象
        """
        return self.db.query(Dish).filter(Dish.id == dish_id).first()

    def get_available_dishes(self) -> List[Dish]:
        """
        获取可用菜品列表

        Returns:
            可用菜品列表
        """
        return self.db.query(Dish).filter(
            Dish.status == 'active'
        ).order_by(Dish.sales_count.desc()).all()

    def update_dish_status(self, dish_id: int, status: str) -> bool:
        """
        更新菜品状态

        Args:
            dish_id: 菜品ID
            status: 新状态

        Returns:
            是否成功
        """
        dish = self.db.query(Dish).filter(Dish.id == dish_id).first()
        if dish:
            dish.status = status
            self.db.commit()
            return True
        return False

    def check_ingredient_availability(self, dish_id: int) -> bool:
        """
        检查菜品食材是否充足

        Args:
            dish_id: 菜品ID

        Returns:
            是否充足
        """
        from src.models.inventory import Ingredient

        dish = self.db.query(Dish).filter(Dish.id == dish_id).first()
        if not dish:
            return False

        self.db.refresh(dish)
        
        for ingredient in dish.ingredients:
            ing = self.db.query(Ingredient).filter(
                Ingredient.id == ingredient.ingredient_id
            ).first()
            if ing:
                self.db.refresh(ing)
            if not ing or ing.stock < ingredient.amount:
                return False
        return True

    def auto_unavailable_dishes(self):
        """自动下架食材不足的菜品"""
        dishes = self.get_available_dishes()
        for dish in dishes:
            if not self.check_ingredient_availability(dish.id):
                self.update_dish_status(dish.id, 'inactive')

    def increment_sales_count(self, dish_id: int):
        """
        增加菜品销量

        Args:
            dish_id: 菜品ID
        """
        dish = self.db.query(Dish).filter(Dish.id == dish_id).first()
        if dish:
            dish.sales_count += 1
            self.db.commit()
