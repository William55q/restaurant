"""
客人相关数据模型
Guest-related data models
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from src.config.database import Base


class Guest(Base):
    """客人表"""
    __tablename__ = 'guests'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100))
    gender = Column(String(10))
    personality_type = Column(String(20))
    cuisine_preference = Column(String(50))
    taste_preference = Column(String(50))
    satisfaction = Column(Integer, default=100)
    arrival_time = Column(DateTime, default=datetime.now)
    departure_time = Column(DateTime)
    table_id = Column(Integer, ForeignKey('tables.id'))
    created_at = Column(DateTime, default=datetime.now)

    orders = relationship("GuestOrder", back_populates="guest")


class GuestOrder(Base):
    """客人点餐记录表"""
    __tablename__ = 'guest_orders'

    id = Column(Integer, primary_key=True, autoincrement=True)
    guest_id = Column(Integer, ForeignKey('guests.id'), nullable=False)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    order_time = Column(DateTime, default=datetime.now)
    serve_time = Column(DateTime)
    wait_time = Column(Integer)
    status = Column(String(20), default='pending')

    guest = relationship("Guest", back_populates="orders")
