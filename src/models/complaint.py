"""
投诉相关数据模型
Complaint-related data models
"""

from sqlalchemy import Column, Integer, String, DateTime, Text
from datetime import datetime
from src.config.database import Base


class Complaint(Base):
    """客人投诉记录表"""
    __tablename__ = 'complaints'

    id = Column(Integer, primary_key=True, autoincrement=True)
    guest_id = Column(Integer, nullable=False)
    complaint_type = Column(String(50))
    complaint_time = Column(DateTime, default=datetime.now)
    description = Column(Text)
    satisfaction_before = Column(Integer)
    satisfaction_after = Column(Integer)
