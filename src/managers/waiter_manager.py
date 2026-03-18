"""
服务员管理器
Waiter manager for Restaurant Simulation System
"""

import networkx as nx
from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from src.models.waiter import Waiter, WaiterTask
from src.config.settings import WaiterStatus, TaskType
import random
from datetime import datetime


class WaiterManager:
    """服务员管理器"""

    def __init__(self, db_session: Session, floor_plan):
        self.db = db_session
        self.floor_plan = floor_plan
        self.graph = self._build_path_graph()

    def _build_path_graph(self) -> nx.Graph:
        """构建路径图"""
        G = nx.Graph()
        if self.floor_plan and hasattr(self.floor_plan, 'tables'):
            for table in self.floor_plan.tables:
                G.add_node(table.id, pos=(table.x_coordinate, table.y_coordinate))

            for i in range(len(self.floor_plan.tables)):
                for j in range(i + 1, len(self.floor_plan.tables)):
                    table1 = self.floor_plan.tables[i]
                    table2 = self.floor_plan.tables[j]
                    distance = ((table1.x_coordinate - table2.x_coordinate) ** 2 +
                               (table1.y_coordinate - table2.y_coordinate) ** 2) ** 0.5
                    G.add_edge(table1.id, table2.id, weight=distance)
        return G

    def add_waiter(self, waiter_data: Dict) -> int:
        """添加服务员"""
        waiter = Waiter(
            name=waiter_data['name'],
            x_coordinate=waiter_data.get('x', 0),
            y_coordinate=waiter_data.get('y', 0),
            fatigue=0,
            status=WaiterStatus.IDLE.value,
            current_task_id=None,
            total_tasks_completed=0,
            failed_tasks=0
        )
        self.db.add(waiter)
        self.db.commit()
        return waiter.id

    def get_idle_waiters(self) -> List[Waiter]:
        """获取空闲服务员"""
        return self.db.query(Waiter).filter(
            Waiter.status == WaiterStatus.IDLE.value
        ).all()

    def assign_task(self, waiter_id: int, task: WaiterTask) -> bool:
        """分配任务"""
        waiter = self.db.query(Waiter).filter(Waiter.id == waiter_id).first()
        if waiter:
            waiter.current_task_id = task.id
            waiter.status = WaiterStatus.BUSY.value
            task.status = 'in_progress'
            self.db.commit()
            return True
        return False

    def complete_task(self, waiter_id: int, task_id: int) -> bool:
        """完成任务"""
        waiter = self.db.query(Waiter).filter(Waiter.id == waiter_id).first()
        task = self.db.query(WaiterTask).filter(WaiterTask.id == task_id).first()
        
        if waiter and task:
            waiter.current_task_id = None
            waiter.status = WaiterStatus.IDLE.value
            waiter.total_tasks_completed += 1
            waiter.x_coordinate = task.target_x
            waiter.y_coordinate = task.target_y
            
            task.status = 'completed'
            task.completed_time = datetime.now()
            
            # 更新疲劳度
            self._update_fatigue(waiter)
            
            self.db.commit()
            return True
        return False
    
    def _update_fatigue(self, waiter: Waiter):
        """更新疲劳度"""
        waiter.fatigue += 30
        print(f"[疲劳度] 服务员 {waiter.name} 完成任务，疲劳度更新: {waiter.fatigue}")
    
    def check_task_failure(self, waiter_id: int) -> bool:
        """检查任务是否失败"""
        waiter = self.db.query(Waiter).filter(Waiter.id == waiter_id).first()
        if waiter and waiter.fatigue > 100:
            return random.random() < (waiter.fatigue - 100) / 100
        return False
    
    def rest_waiter(self, waiter_id: int, duration: int) -> bool:
        """让服务员休息"""
        waiter = self.db.query(Waiter).filter(Waiter.id == waiter_id).first()
        if waiter:
            waiter.status = WaiterStatus.RESTING.value
            # 休息时疲劳度减少
            waiter.fatigue = max(0, waiter.fatigue - duration * 5)
            self.db.commit()
            return True
        return False
