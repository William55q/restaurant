"""
系统配置
System settings for Restaurant Simulation System
"""

from dataclasses import dataclass
from typing import Dict, List
from enum import Enum


class ProcessType(Enum):
    """制作工序类型"""
    FRY = "fry"
    BOIL = "boil"
    STEAM = "steam"
    PAN_FRY = "pan_fry"


class TaskType(Enum):
    """任务类型"""
    SEAT_GUEST = "seat_guest"
    TAKE_ORDER = "take_order"
    SERVE_DISH = "serve_dish"
    CLEAR_TABLE = "clear_table"
    FETCH_DISH = "fetch_dish"


class TableStatus(Enum):
    """餐桌状态"""
    IDLE = "idle"
    OCCUPIED = "occupied"
    CLEANING = "cleaning"


class WaiterStatus(Enum):
    """服务员状态"""
    IDLE = "idle"
    BUSY = "busy"
    RESTING = "resting"


class ChefStatus(Enum):
    """厨师状态"""
    IDLE = "idle"
    BUSY = "busy"
    RESTING = "resting"


class PersonalityType(Enum):
    """客人性格类型"""
    GENEROUS = "generous"
    PICKY = "picky"


@dataclass
class RestaurantConfig:
    """餐厅配置"""
    name: str = "示例餐厅"
    opening_hour: int = 10
    closing_hour: int = 22
    total_tables: int = 20
    total_waiters: int = 5
    total_chefs: int = 3

    @property
    def operating_minutes(self) -> int:
        """营业时长(分钟)"""
        return (self.closing_hour - self.opening_hour) * 60


@dataclass
class SimulationConfig:
    """仿真配置"""
    time_step: int = 1
    total_duration: int = 720
    disturbance_factor: float = 0.1
    traffic_patterns: Dict[int, List[int]] = None

    def __post_init__(self):
        if self.traffic_patterns is None:
            self.traffic_patterns = self._default_traffic_patterns()

    def _default_traffic_patterns(self) -> Dict[int, List[int]]:
        """默认客流模式"""
        return {day: [0] * 1440 for day in range(7)}
