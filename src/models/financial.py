"""
财务相关数据模型
Financial-related data models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime
from src.config.database import Base


class FinancialRecord(Base):
    """财务记录表"""
    __tablename__ = 'financial_records'

    id = Column(Integer, primary_key=True, autoincrement=True)
    record_type = Column(String(20), nullable=False)
    category = Column(String(50))
    amount = Column(Float, nullable=False)
    description = Column(Text)
    record_time = Column(DateTime, default=datetime.now)
    related_id = Column(Integer)
