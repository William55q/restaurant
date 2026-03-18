"""
管理器测试
Tests for managers module
"""

import pytest
from src.config.database import DatabaseConfig
from src.managers.dish_manager import DishManager
from src.managers.guest_manager import GuestManager


@pytest.fixture
def db_session():
    """数据库会话fixture"""
    db_config = DatabaseConfig('sqlite:///test.db')
    db_config.create_tables()
    session = db_config.get_session()
    yield session
    session.close()
    db_config.drop_tables()


@pytest.fixture
def dish_manager(db_session):
    """菜品管理器fixture"""
    return DishManager(db_session)


@pytest.fixture
def guest_manager(db_session):
    """客人管理器fixture"""
    return GuestManager(db_session)


def test_add_dish(dish_manager):
    """测试添加菜品"""
    dish_data = {
        'name': '西红柿炒鸡蛋',
        'price': 28.00,
        'profit_rate': 0.6,
        'avg_prep_time': 15,
        'status': 'active',
        'ingredients': [],
        'processes': []
    }

    dish_id = dish_manager.add_dish(dish_data)
    assert dish_id > 0

    dish = dish_manager.get_dish(dish_id)
    assert dish is not None
    assert dish.name == '西红柿炒鸡蛋'


def test_get_available_dishes(dish_manager):
    """测试获取可用菜品"""
    dish_data = {
        'name': '宫保鸡丁',
        'price': 35.00,
        'status': 'active',
        'ingredients': [],
        'processes': []
    }

    dish_manager.add_dish(dish_data)

    dishes = dish_manager.get_available_dishes()
    assert len(dishes) >= 1


def test_create_guest(guest_manager):
    """测试创建客人"""
    guest_data = {
        'name': '张三',
        'gender': '男',
        'table_id': 1
    }

    guest = guest_manager.create_guest(guest_data)
    assert guest is not None
    assert guest.id > 0
    assert guest.name == '张三'


def test_place_order(guest_manager):
    """测试客人点餐"""
    guest = guest_manager.create_guest({'table_id': 1})
    order_ids = guest_manager.place_order(guest.id, [1, 2])
    assert len(order_ids) == 2


def test_update_satisfaction(guest_manager):
    """测试更新满意度"""
    guest = guest_manager.create_guest({'table_id': 1})
    result = guest_manager.update_satisfaction(guest.id, -20)
    assert result is True
    assert guest.satisfaction == 80
