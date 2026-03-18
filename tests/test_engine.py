"""
仿真引擎测试
Tests for simulation engine module
"""

import pytest
from src.config.database import DatabaseConfig
from src.config.settings import RestaurantConfig, SimulationConfig
from src.engine.simulation_engine import SimulationEngine


@pytest.fixture
def simulation_engine():
    """仿真引擎fixture"""
    db_config = DatabaseConfig('sqlite:///test.db')
    db_config.create_tables()

    restaurant_config = RestaurantConfig()
    simulation_config = SimulationConfig(total_duration=10)

    engine = SimulationEngine({
        'db_session': db_config.get_session(),
        'restaurant_config': restaurant_config,
        'simulation_config': simulation_config,
        'floor_plan': None
    })

    yield engine

    db_config.drop_tables()


def test_engine_initialization(simulation_engine):
    """测试引擎初始化"""
    assert simulation_engine is not None
    assert simulation_engine.running is False


def test_engine_start(simulation_engine):
    """测试引擎启动"""
    simulation_engine.start(10)
    assert simulation_engine.running is False


def test_get_statistics(simulation_engine):
    """测试获取统计信息"""
    stats = simulation_engine.get_statistics()
    assert 'current_time' in stats
    assert 'guest_stats' in stats
    assert 'waiter_stats' in stats
    assert 'chef_stats' in stats
    assert 'financial_stats' in stats
