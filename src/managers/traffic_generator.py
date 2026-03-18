"""
客流生成器
Traffic generator for Restaurant Simulation System
"""

import numpy as np
from typing import Dict, List
from sqlalchemy.orm import Session
from src.models.traffic import TrafficPattern


class TrafficGenerator:
    """客流生成器"""

    def __init__(self, db_session: Session):
        self.db = db_session
        self.traffic_patterns = self._load_traffic_patterns()
        self.disturbance_factor = 0.0

    def _load_traffic_patterns(self) -> Dict[int, List[int]]:
        """加载客流模式"""
        patterns = {}
        for day in range(7):
            day_patterns = self.db.query(TrafficPattern).filter(
                TrafficPattern.day_of_week == day
            ).order_by(TrafficPattern.time_slot).all()

            traffic_array = [0] * 1440
            for pattern in day_patterns:
                if 0 <= pattern.time_slot < 1440:
                    traffic_array[pattern.time_slot] = pattern.guest_count

            patterns[day] = traffic_array

        return patterns

    def get_guests_for_minute(self, day_of_week: int, minute: int) -> int:
        """获取指定分钟的客流量"""
        if minute >= 1440 or minute < 0:
            return 0

        base_count = self.traffic_patterns.get(day_of_week, [0] * 1440)[minute]

        if self.disturbance_factor > 0:
            noise = np.random.normal(0, self.disturbance_factor)
            disturbed_count = base_count + noise
            return max(0, int(round(disturbed_count)))

        return base_count

    def set_traffic_pattern(self, day_of_week: int, time_slot: int, guest_count: int) -> bool:
        """设置客流模式"""
        if time_slot < 0 or time_slot >= 1440:
            return False

        pattern = self.db.query(TrafficPattern).filter(
            TrafficPattern.day_of_week == day_of_week,
            TrafficPattern.time_slot == time_slot
        ).first()

        if pattern:
            pattern.guest_count = guest_count
        else:
            pattern = TrafficPattern(
                day_of_week=day_of_week,
                time_slot=time_slot,
                guest_count=guest_count
            )
            self.db.add(pattern)

        self.db.commit()
        self._reload_patterns()
        return True

    def _reload_patterns(self):
        """重新加载客流模式"""
        self.traffic_patterns = self._load_traffic_patterns()
