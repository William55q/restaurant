"""
概率计算工具
Probability calculation utilities for Restaurant Simulation System
"""

import random
from typing import List, Dict
import numpy as np


class ProbabilityCalculator:
    """概率计算器"""

    @staticmethod
    def calculate_complaint_probability(satisfaction: int) -> float:
        """
        计算投诉概率

        Args:
            satisfaction: 满意度(0-100)

        Returns:
            投诉概率(0-100)
        """
        return max(0, 100 - satisfaction)

    @staticmethod
    def check_complaint(satisfaction: int) -> bool:
        """
        检查是否投诉

        Args:
            satisfaction: 满意度(0-100)

        Returns:
            是否投诉
        """
        probability = ProbabilityCalculator.calculate_complaint_probability(satisfaction)
        return random.random() * 100 < probability

    @staticmethod
    def calculate_task_failure_probability(fatigue: int) -> float:
        """
        计算任务失败概率

        Args:
            fatigue: 疲劳值

        Returns:
            失败概率(0-100)
        """
        if fatigue <= 100:
            return 0.0
        return max(0, min(100, fatigue - 100))

    @staticmethod
    def check_task_failure(fatigue: int) -> bool:
        """
        检查任务是否失败

        Args:
            fatigue: 疲劳值

        Returns:
            是否失败
        """
        probability = ProbabilityCalculator.calculate_task_failure_probability(fatigue)
        return random.random() * 100 < probability

    @staticmethod
    def generate_poisson_distribution(lambda_param: float, count: int = 1) -> List[int]:
        """
        生成泊松分布

        Args:
            lambda_param: 泊松分布参数
            count: 生成数量

        Returns:
            随机数列表
        """
        return np.random.poisson(lambda_param, count).tolist()

    @staticmethod
    def generate_normal_distribution(mean: float, std: float, count: int = 1) -> List[float]:
        """
        生成正态分布

        Args:
            mean: 均值
            std: 标准差
            count: 生成数量

        Returns:
            随机数列表
        """
        return np.random.normal(mean, std, count).tolist()

    @staticmethod
    def select_weighted_random(choices: List[Dict]) -> Dict:
        """
        根据权重随机选择

        Args:
            choices: 选择项列表，每项包含'choice'和'weight'键

        Returns:
            选中的项
        """
        total_weight = sum(item['weight'] for item in choices)
        random_value = random.random() * total_weight

        current_weight = 0
        for item in choices:
            current_weight += item['weight']
            if random_value <= current_weight:
                return item

        return choices[-1]

    @staticmethod
    def calculate_satisfaction_impact(
        base_satisfaction: int,
        impact_type: str,
        severity: str = 'normal'
    ) -> int:
        """
        计算满意度影响

        Args:
            base_satisfaction: 基础满意度
            impact_type: 影响类型
            severity: 严重程度(mild/normal/severe)

        Returns:
            影响后的满意度
        """
        impact_map = {
            'dish_timeout': {'mild': -10, 'normal': -20, 'severe': -30},
            'service_timeout': {'mild': -5, 'normal': -10, 'severe': -15},
            'complaint': {'mild': -20, 'normal': -30, 'severe': -40}
        }

        impact = impact_map.get(impact_type, {}).get(severity, 0)
        return max(0, min(100, base_satisfaction + impact))
