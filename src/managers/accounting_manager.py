"""
记账管理器
Accounting manager for Restaurant Simulation System
"""

from typing import Dict
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from src.models.financial import FinancialRecord


class AccountingManager:
    """记账管理器"""

    def __init__(self, db_session: Session):
        self.db = db_session

    def record_income(self, amount: float, category: str, order_id: int, description: str = None):
        """记录收入"""
        record = FinancialRecord(
            record_type='income',
            category=category,
            amount=amount,
            description=description or '订单收入',
            related_id=order_id
        )
        self.db.add(record)
        self.db.commit()

    def record_expense(self, amount: float, category: str, description: str, related_id: int = None):
        """记录支出"""
        record = FinancialRecord(
            record_type='expense',
            category=category,
            amount=amount,
            description=description,
            related_id=related_id
        )
        self.db.add(record)
        self.db.commit()

    def get_daily_revenue(self, date: datetime) -> float:
        """获取日营收"""
        records = self.db.query(func.sum(FinancialRecord.amount)).filter(
            FinancialRecord.record_type == 'income',
            func.date(FinancialRecord.record_time) == date
        ).scalar()
        return records or 0.0

    def get_profit(self, start_date: datetime, end_date: datetime) -> float:
        """获取利润"""
        income = self.db.query(func.sum(FinancialRecord.amount)).filter(
            FinancialRecord.record_type == 'income',
            FinancialRecord.record_time >= start_date,
            FinancialRecord.record_time <= end_date
        ).scalar() or 0.0

        expense = self.db.query(func.sum(FinancialRecord.amount)).filter(
            FinancialRecord.record_type == 'expense',
            FinancialRecord.record_time >= start_date,
            FinancialRecord.record_time <= end_date
        ).scalar() or 0.0

        return income - expense
