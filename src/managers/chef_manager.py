"""
厨师管理器
Chef manager for Restaurant Simulation System
"""

from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from src.models.chef import Chef, ChefTask
from src.models.dish import Dish, DishProcess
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
        self.active_tasks = {}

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

    def create_task(self, task_data: Dict) -> int:
        """创建烹饪任务"""
        task = ChefTask(
            chef_id=None,
            order_id=task_data['order_id'],
            dish_id=task_data['dish_id'],
            process_step=1,
            process_type=None,
            status='pending',
            start_time=None,
            estimated_completion_time=None
        )
        self.db.add(task)
        self.db.commit()
        return task.id

    def can_start_process(self, process_type: ProcessType) -> bool:
        """
        检查是否可以开始指定工序
        
        根据设计文档：
        - 'steam' 和 'fry' 类工序可与其他菜品的任意工序并行执行
        - 'steam' 和 'fry' 两类工序之间也可以相互并行
        - 'pan_fry' 和 'boil' 类工序同一时间只允许一位厨师执行一个任务
        """
        if process_type in [ProcessType.STEAM, ProcessType.FRY]:
            return True

        if process_type in [ProcessType.BOIL, ProcessType.PAN_FRY]:
            return self.process_locks.get(process_type) is None

        return False

    def acquire_process_lock(self, process_type: ProcessType, chef_id: int):
        """获取工序锁"""
        if process_type in self.process_locks:
            self.process_locks[process_type] = chef_id

    def release_process_lock(self, process_type: ProcessType, chef_id: int):
        """释放工序锁"""
        if self.process_locks.get(process_type) == chef_id:
            self.process_locks[process_type] = None

    def get_dish_processes(self, dish_id: int) -> List[DishProcess]:
        """获取菜品的制作工序"""
        return self.db.query(DishProcess).filter(
            DishProcess.dish_id == dish_id
        ).order_by(DishProcess.step_order).all()

    def find_available_chef(self, task: ChefTask) -> Optional[Chef]:
        """为任务查找可用的厨师"""
        processes = self.get_dish_processes(task.dish_id)
        if not processes:
            return None

        first_process = processes[0]
        first_process_type = ProcessType(first_process.process_type)

        if not self.can_start_process(first_process_type):
            return None

        available_chefs = self.get_idle_chefs()

        return available_chefs[0] if available_chefs else None

    def assign_cooking_task(self, chef_id: int, task: ChefTask) -> bool:
        """分配烹饪任务"""
        chef = self.db.query(Chef).filter(Chef.id == chef_id).first()
        if not chef:
            return False

        processes = self.get_dish_processes(task.dish_id)
        if not processes:
            return False

        first_process = processes[0]
        first_process_type = ProcessType(first_process.process_type)

        if not self.can_start_process(first_process_type):
            return False

        chef.current_task_id = task.id
        chef.status = ChefStatus.BUSY.value
        chef.current_process_type = first_process_type.value
        task.chef_id = chef_id
        task.status = 'in_progress'
        task.process_type = first_process_type.value
        task.start_time = datetime.now()

        self.acquire_process_lock(first_process_type, chef_id)

        self.active_tasks[task.id] = {
            'chef_id': chef_id,
            'dish_id': task.dish_id,
            'current_step': 1,
            'total_steps': len(processes),
            'step_start_time': datetime.now()
        }

        self.db.commit()
        return True

    def complete_process_step(self, chef_id: int, task_id: int) -> bool:
        """完成工序步骤"""
        chef = self.db.query(Chef).filter(Chef.id == chef_id).first()
        task = self.db.query(ChefTask).filter(ChefTask.id == task_id).first()

        if not chef or not task:
            return False

        if task.status == 'completed':
            return True

        task_info = self.active_tasks.get(task_id)
        if not task_info:
            return False

        processes = self.get_dish_processes(task.dish_id)
        current_step = task_info['current_step']
        total_steps = task_info['total_steps']

        current_process_type = ProcessType(task.process_type)

        if current_step < total_steps:
            next_process = processes[current_step]
            next_process_type = ProcessType(next_process.process_type)

            step_start_time = task_info['step_start_time']
            elapsed_time = (datetime.now() - step_start_time).total_seconds() / 60

            if elapsed_time > 5:
                task.status = 'failed'
                chef.failed_dishes += 1
                self.release_process_lock(current_process_type, chef_id)
                self._reset_chef(chef)
                self.db.commit()
                print(f"[工序衔接超时] 任务 {task_id} 从 {current_process_type.value} 到 {next_process_type.value} 超时，制作失败")
                return False

            self.release_process_lock(current_process_type, chef_id)

            if self.can_start_process(next_process_type):
                task.process_step += 1
                task.process_type = next_process_type.value
                chef.current_process_type = next_process_type.value
                self.acquire_process_lock(next_process_type, chef_id)

                task_info['current_step'] = current_step + 1
                task_info['step_start_time'] = datetime.now()

                self.db.commit()
                print(f"[工序切换] 任务 {task_id} 从 {current_process_type.value} 切换到 {next_process_type.value}")
                return True
            else:
                task.status = 'failed'
                chef.failed_dishes += 1
                self._reset_chef(chef)
                self.db.commit()
                print(f"[工序冲突] 任务 {task_id} 无法切换到 {next_process_type.value}，制作失败")
                return False
        else:
            task.status = 'completed'
            task.estimated_completion_time = datetime.now()
            self.release_process_lock(current_process_type, chef_id)
            self._reset_chef(chef)
            chef.total_dishes_completed += 1
            chef.fatigue += 30
            print(f"[疲劳度] 厨师 {chef.name} 完成菜品，疲劳度更新: {chef.fatigue}")

            if task_id in self.active_tasks:
                del self.active_tasks[task_id]

            self.db.commit()
            return True

    def _reset_chef(self, chef: Chef):
        """重置厨师状态"""
        chef.current_task_id = None
        chef.status = ChefStatus.IDLE.value
        chef.current_process_type = None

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

        if task.process_type:
            current_process_type = ProcessType(task.process_type)
            self.release_process_lock(current_process_type, chef.id)

        self._reset_chef(chef)

        if task.id in self.active_tasks:
            del self.active_tasks[task.id]

        self.db.commit()
        print(f"[疲劳失败] 厨师 {chef.name} 疲劳度({chef.fatigue + 30})过高，制作失败")

    def auto_assign_tasks(self):
        """自动分配待处理的任务"""
        pending_tasks = self.db.query(ChefTask).filter(
            ChefTask.status == 'pending'
        ).all()

        for task in pending_tasks:
            if task.status == 'pending':
                chef = self.find_available_chef(task)
                if chef:
                    self.assign_cooking_task(chef.id, task)
                    print(f"[任务分配] 厨师 {chef.name} 接收任务 {task.id} (菜品ID: {task.dish_id})")

    def get_process_locks_status(self) -> Dict:
        """获取工序锁状态"""
        return {
            'fry': self.process_locks.get(ProcessType.FRY),
            'boil': self.process_locks.get(ProcessType.BOIL),
            'steam': 'available',
            'pan_fry': self.process_locks.get(ProcessType.PAN_FRY)
        }

    def get_chef_statistics(self, chef_id: int) -> Dict:
        """获取厨师统计信息"""
        chef = self.db.query(Chef).filter(Chef.id == chef_id).first()
        if not chef:
            return {}

        tasks = self.db.query(ChefTask).filter(
            ChefTask.chef_id == chef_id
        ).all()

        completed_tasks = [t for t in tasks if t.status == 'completed']
        failed_tasks = [t for t in tasks if t.status == 'failed']

        avg_duration = 0
        if completed_tasks:
            total_duration = sum(
                (t.estimated_completion_time - t.start_time).total_seconds() / 60
                for t in completed_tasks
                if t.start_time and t.estimated_completion_time
            )
            avg_duration = total_duration / len(completed_tasks)

        return {
            'chef_id': chef.id,
            'name': chef.name,
            'status': chef.status,
            'fatigue': chef.fatigue,
            'total_dishes_completed': chef.total_dishes_completed,
            'failed_dishes': chef.failed_dishes,
            'success_rate': round(
                (chef.total_dishes_completed / (chef.total_dishes_completed + chef.failed_dishes) * 100)
                if (chef.total_dishes_completed + chef.failed_dishes) > 0 else 0,
                2
            ),
            'average_cooking_time': round(avg_duration, 2)
        }

    def get_all_chefs_statistics(self) -> List[Dict]:
        """获取所有厨师统计信息"""
        chefs = self.db.query(Chef).all()
        return [self.get_chef_statistics(c.id) for c in chefs]

    def get_active_tasks(self) -> List[Dict]:
        """获取活动任务信息"""
        result = []
        for task_id, task_info in self.active_tasks.items():
            task = self.db.query(ChefTask).filter(ChefTask.id == task_id).first()
            if task:
                chef = self.db.query(Chef).filter(Chef.id == task_info['chef_id']).first()
                dish = self.db.query(Dish).filter(Dish.id == task_info['dish_id']).first()
                result.append({
                    'task_id': task_id,
                    'chef_name': chef.name if chef else 'Unknown',
                    'dish_name': dish.name if dish else 'Unknown',
                    'current_step': task_info['current_step'],
                    'total_steps': task_info['total_steps'],
                    'process_type': task.process_type,
                    'elapsed_time': (datetime.now() - task_info['step_start_time']).total_seconds() / 60
                })
        return result
