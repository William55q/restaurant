"""
客流相关数据模型
Traffic-related data models
"""

from sqlalchemy import Column, Integer, DateTime
from datetime import datetime
from src.config.database import Base


class TrafficPattern(Base):
    """客流配置表"""
    __tablename__ = 'traffic_patterns'

    id = Column(Integer, primary_key=True, autoincrement=True)
    day_of_week = Column(Integer, nullable=False)
    time_slot = Column(Integer, nullable=False)
    guest_count = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
