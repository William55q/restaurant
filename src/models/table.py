"""
餐桌相关数据模型
Table-related data models
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime
from src.config.database import Base
import json


class Table(Base):
    """餐桌表"""
    __tablename__ = 'tables'

    id = Column(Integer, primary_key=True, autoincrement=True)
    table_number = Column(String(20), unique=True, nullable=False)
    x_coordinate = Column(Float, nullable=False)
    y_coordinate = Column(Float, nullable=False)
    capacity = Column(Integer, nullable=False)
    is_private_room = Column(Boolean, default=False)
    status = Column(String(20), default='idle')
    current_guest_count = Column(Integer, default=0)
    current_guest_id = Column(Integer)
    pending_dishes_json = Column(Text, default='[]')
    created_at = Column(DateTime, default=datetime.now)
    
    @property
    def pending_dishes(self):
        """获取待上菜菜品列表"""
        if self.pending_dishes_json:
            try:
                return json.loads(self.pending_dishes_json)
            except:
                return []
        return []
    
    @pending_dishes.setter
    def pending_dishes(self, value):
        """设置待上菜菜品列表"""
        self.pending_dishes_json = json.dumps(value) if value else '[]'
