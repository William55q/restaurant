"""
厨师相关数据模型
Chef-related data models
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.config.database import Base


class Chef(Base):
    """厨师表"""
    __tablename__ = 'chefs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    fatigue = Column(Integer, default=0)
    status = Column(String(20), default='idle')
    current_task_id = Column(Integer)
    current_process_type = Column(String(20))
    total_dishes_completed = Column(Integer, default=0)
    failed_dishes = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

    tasks = relationship("ChefTask", back_populates="chef")


class ChefTask(Base):
    """厨师任务表"""
    __tablename__ = 'chef_tasks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    chef_id = Column(Integer, ForeignKey('chefs.id'))
    order_id = Column(Integer, nullable=False)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    process_step = Column(Integer, default=1)
    process_type = Column(String(20))
    status = Column(String(20), default='pending')
    start_time = Column(DateTime)
    estimated_completion_time = Column(DateTime)

    chef = relationship("Chef", back_populates="tasks")
