"""
路径规划工具
Path planning utilities for Restaurant Simulation System
"""

import networkx as nx
from typing import List, Dict, Optional, Tuple
import math


class PathPlanner:
    """路径规划器"""

    def __init__(self, graph: nx.Graph):
        """
        初始化路径规划器

        Args:
            graph: 路径图
        """
        self.graph = graph

    def calculate_path(self, start_id: int, end_id: int) -> List[int]:
        """
        计算最短路径

        Args:
            start_id: 起点ID
            end_id: 终点ID

        Returns:
            路径节点ID列表
        """
        try:
            path = nx.shortest_path(self.graph, start_id, end_id)
            return path
        except nx.NetworkXNoPath:
            return []

    def calculate_path_distance(self, start_id: int, end_id: int) -> float:
        """
        计算路径距离

        Args:
            start_id: 起点ID
            end_id: 终点ID

        Returns:
            路径距离
        """
        try:
            distance = nx.shortest_path_length(self.graph, start_id, end_id, weight='weight')
            return distance
        except nx.NetworkXNoPath:
            return float('inf')

    def calculate_distance(self, x1: float, y1: float, x2: float, y2: float) -> float:
        """
        计算两点间距离

        Args:
            x1, y1: 第一个点坐标
            x2, y2: 第二个点坐标

        Returns:
            欧几里得距离
        """
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    def optimize_multi_point_path(self, start_id: int, target_ids: List[int]) -> List[int]:
        """
        优化多点路径(旅行商问题简化版)

        Args:
            start_id: 起点ID
            target_ids: 目标点ID列表

        Returns:
            优化后的路径节点ID列表
        """
        if not target_ids:
            return []

        best_path = []
        min_total_distance = float('inf')

        from itertools import permutations

        for permutation in permutations(target_ids):
            current_path = [start_id] + list(permutation)
            total_distance = 0

            for i in range(len(current_path) - 1):
                distance = self.calculate_path_distance(
                    current_path[i], current_path[i + 1]
                )
                total_distance += distance

            if total_distance < min_total_distance:
                min_total_distance = total_distance
                best_path = current_path

        return best_path

    def find_nearest_node(self, x: float, y: float, node_ids: List[int]) -> Optional[int]:
        """
        查找最近的节点

        Args:
            x, y: 查询点坐标
            node_ids: 候选节点ID列表

        Returns:
            最近节点ID
        """
        if not node_ids:
            return None

        nearest_node = None
        min_distance = float('inf')

        for node_id in node_ids:
            if node_id in self.graph.nodes:
                node_data = self.graph.nodes[node_id]
                node_x, node_y = node_data.get('pos', (0, 0))
                distance = self.calculate_distance(x, y, node_x, node_y)

                if distance < min_distance:
                    min_distance = distance
                    nearest_node = node_id

        return nearest_node
