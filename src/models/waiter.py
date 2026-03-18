"""
服务员相关数据模型
Waiter-related data models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from src.config.database import Base


class Waiter(Base):
    """服务员表"""
    __tablename__ = 'waiters'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    x_coordinate = Column(Float, default=0)
    y_coordinate = Column(Float, default=0)
    fatigue = Column(Integer, default=0)
    status = Column(String(20), default='idle')
    current_task_id = Column(Integer)
    total_tasks_completed = Column(Integer, default=0)
    failed_tasks = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

    tasks = relationship("WaiterTask", back_populates="waiter")


class WaiterTask(Base):
    """服务员任务表"""
    __tablename__ = 'waiter_tasks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    waiter_id = Column(Integer, ForeignKey('waiters.id'))
    task_type = Column(String(50), nullable=False)
    priority = Column(Integer, default=1)
    target_table_id = Column(Integer, ForeignKey('tables.id'))
    target_x = Column(Float)
    target_y = Column(Float)
    status = Column(String(20), default='pending')
    created_time = Column(DateTime, default=datetime.now)
    completed_time = Column(DateTime)
    estimated_duration = Column(Integer)

    waiter = relationship("Waiter", back_populates="tasks")
