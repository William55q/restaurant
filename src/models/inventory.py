"""
库存相关数据模型
Inventory-related data models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from datetime import datetime
from src.config.database import Base


class Ingredient(Base):
    """食材表"""
    __tablename__ = 'ingredients'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    stock = Column(Float, default=0)
    unit = Column(String(20))
    shelf_life = Column(Integer)
    restock_cycle = Column(Integer)
    last_restock_date = Column(DateTime)
    status = Column(String(20), default='normal')
    created_at = Column(DateTime, default=datetime.now)


class IngredientPurchase(Base):
    """食材采购记录表"""
    __tablename__ = 'ingredient_purchases'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ingredient_id = Column(Integer, ForeignKey('ingredients.id'), nullable=False)
    amount = Column(Float, nullable=False)
    cost = Column(Float, nullable=False)
    purchase_date = Column(DateTime, default=datetime.now)


class IngredientUsage(Base):
    """食材使用记录表"""
    __tablename__ = 'ingredient_usage'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ingredient_id = Column(Integer, ForeignKey('ingredients.id'), nullable=False)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    amount = Column(Float, nullable=False)
    usage_time = Column(DateTime, default=datetime.now)
