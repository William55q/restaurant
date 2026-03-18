"""
厨师管理器
Chef manager for Restaurant Simulation System
"""

from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from datetime import datetime
from src.models.chef import Chef, ChefTask
from src.config.settings import ChefStatus, ProcessType
import random


class ChefManager:
    """厨师管理器"""

    def __init__(self, db_session: Session):
        self.db = db_session
        self.process_locks = {
            ProcessType.FRY: None,
            ProcessType.BOIL: None,
            ProcessType.PAN_FRY: None
        }

    def add_chef(self, chef_data: Dict) -> int:
        """添加厨师"""
        chef = Chef(
            name=chef_data['name'],
            fatigue=0,
            status=ChefStatus.IDLE.value,
            current_task_id=None,
            current_process_type=None,
            total_dishes_completed=0,
            failed_dishes=0
        )
        self.db.add(chef)
        self.db.commit()
        return chef.id

    def get_idle_chefs(self) -> List[Chef]:
        """获取空闲厨师（不过滤疲劳度，允许高疲劳厨师工作但有失败概率）"""
        return self.db.query(Chef).filter(
            Chef.status == ChefStatus.IDLE.value
        ).all()

    def assign_cooking_task(self, chef_id: int, task: ChefTask) -> bool:
        """分配烹饪任务"""
        chef = self.db.query(Chef).filter(Chef.id == chef_id).first()
        if chef:
            chef.current_task_id = task.id
            chef.status = ChefStatus.BUSY.value
            task.status = 'in_progress'
            task.start_time = datetime.now()
            self.db.commit()
            return True
        return False

    def complete_process_step(self, chef_id: int, task_id: int) -> bool:
        """完成工序步骤"""
        chef = self.db.query(Chef).filter(Chef.id == chef_id).first()
        task = self.db.query(ChefTask).filter(ChefTask.id == task_id).first()

        if not chef or not task:
            return False

        task.status = 'completed'
        task.estimated_completion_time = datetime.now()
        chef.current_task_id = None
        chef.status = ChefStatus.IDLE.value
        chef.current_process_type = None
        chef.total_dishes_completed += 1
        chef.fatigue += 30
        print(f"[疲劳度] 厨师 {chef.name} 完成菜品，疲劳度更新: {chef.fatigue}")

        self.db.commit()
        return True
    
    def check_fatigue_failure(self, chef: Chef) -> bool:
        """检查厨师是否因疲劳失败"""
        if chef.fatigue >= 100:
            failure_probability = (chef.fatigue - 100) / 100
            if random.random() < failure_probability:
                return True
        return False
    
    def handle_fatigue_failure(self, chef: Chef, task: ChefTask):
        """处理厨师疲劳失败"""
        chef.failed_dishes += 1
        chef.fatigue = max(0, chef.fatigue - 30)
        task.status = 'failed'
        task.estimated_completion_time = datetime.now()
        self.db.commit()
        print(f"[疲劳失败] 厨师 {chef.name} 疲劳度({chef.fatigue + 30})过高，制作失败")
