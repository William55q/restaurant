"""
数据库配置
Database configuration for Restaurant Simulation System
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class DatabaseConfig:
    """数据库配置类"""

    def __init__(self, db_url: str = 'sqlite:///restaurant.db'):
        """
        初始化数据库配置

        Args:
            db_url: 数据库连接URL，默认使用SQLite
        """
        self.engine = create_engine(
            db_url,
            echo=False,
            pool_pre_ping=True,
            pool_recycle=3600
        )
        self.SessionLocal = sessionmaker(
            bind=self.engine,
            autocommit=False,
            autoflush=False
        )

    def create_tables(self):
        """创建所有数据库表"""
        from src.models import (
            Dish, DishIngredient, DishProcess,
            Table, Guest, GuestOrder, Complaint,
            Waiter, WaiterTask,
            Chef, ChefTask,
            Ingredient, IngredientPurchase, IngredientUsage,
            FinancialRecord, TrafficPattern
        )
        Base.metadata.create_all(self.engine)

    def drop_tables(self):
        """删除所有数据库表"""
        Base.metadata.drop_all(self.engine)

    def get_session(self):
        """获取数据库会话"""
        return self.SessionLocal()

    def close(self):
        """关闭数据库连接"""
        self.engine.dispose()
