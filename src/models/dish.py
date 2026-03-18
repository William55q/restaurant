"""
菜品相关数据模型
Dish-related data models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from src.config.database import Base


class Dish(Base):
    """菜品表"""
    __tablename__ = 'dishes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    price = Column(Float, nullable=False)
    profit_rate = Column(Float)
    avg_prep_time = Column(Integer)
    status = Column(String(20), default='active')
    sales_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

    ingredients = relationship("DishIngredient", back_populates="dish")
    processes = relationship("DishProcess", back_populates="dish")


class DishIngredient(Base):
    """菜品食材关系表"""
    __tablename__ = 'dish_ingredients'

    id = Column(Integer, primary_key=True, autoincrement=True)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    ingredient_id = Column(Integer, ForeignKey('ingredients.id'), nullable=False)
    amount = Column(Float, nullable=False)
    unit = Column(String(20))

    dish = relationship("Dish", back_populates="ingredients")


class DishProcess(Base):
    """菜品制作工序表"""
    __tablename__ = 'dish_processes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    step_order = Column(Integer, nullable=False)
    process_type = Column(String(20), nullable=False)
    duration = Column(Integer, nullable=False)

    dish = relationship("Dish", back_populates="processes")
