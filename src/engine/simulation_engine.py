"""
仿真引擎核心
Simulation engine core for Restaurant Simulation System
"""

import simpy
import random
from typing import Dict, List
from datetime import datetime, timedelta
from src.config.database import Base
from src.config.settings import RestaurantConfig, SimulationConfig
from src.managers import (
    DishManager, AccountingManager, TableManager, ComplaintMonitor,
    TrafficGenerator, GuestManager, InventoryManager,
    WaiterManager, ChefManager
)


class SimulationEngine:
    """仿真引擎"""

    def __init__(self, config: Dict):
        """
        初始化仿真引擎

        Args:
            config: 配置字典
        """
        self.env = simpy.Environment()
        self.config = config

        self.current_time = datetime.now()
        self.time_step = 1

        self.modules = {}
        self.event_handlers = {}
        self.running = False

        self._initialize_modules()
        self._register_event_handlers()

    def _initialize_modules(self):
        """初始化所有模块"""
        self.modules['dish_manager'] = DishManager(self.config['db_session'])
        self.modules['accounting'] = AccountingManager(self.config['db_session'])
        self.modules['table_manager'] = TableManager(self.config['db_session'])
        self.modules['complaint_monitor'] = ComplaintMonitor(self.config['db_session'])
        self.modules['traffic_generator'] = TrafficGenerator(self.config['db_session'])
        self.modules['guest_manager'] = GuestManager(self.config['db_session'])
        self.modules['inventory_manager'] = InventoryManager(self.config['db_session'])
        self.modules['waiter_manager'] = WaiterManager(
            self.config['db_session'],
            self.config['floor_plan']
        )
        self.modules['chef_manager'] = ChefManager(self.config['db_session'])

    def _register_event_handlers(self):
        """注册事件处理器"""
        self.event_handlers['guest_arrival'] = self._handle_guest_arrival
        self.event_handlers['guest_order'] = self._handle_guest_order
        self.event_handlers['dish_ready'] = self._handle_dish_ready
        self.event_handlers['waiter_task_complete'] = self._handle_waiter_task_complete
        self.event_handlers['chef_process_complete'] = self._handle_chef_process_complete

    def start(self, duration: int):
        """
        启动仿真

        Args:
            duration: 仿真时长(分钟)
        """
        self.running = True

        self.env.process(self._main_loop(duration))
        self.env.process(self._monitor_loop(duration))
        self.env.run()

        self.running = False

    def _monitor_loop(self, duration: int):
        """
        监控循环，定期打印系统状态

        Args:
            duration: 仿真时长(分钟)
        """
        for minute in range(duration):
            yield self.env.timeout(1)
            
            if minute % 10 == 0 or minute == duration - 1:
                self._print_system_state(minute)
    
    def _print_system_state(self, minute: int):
        """打印系统状态"""
        from src.models.guest import Guest, GuestOrder
        from src.models.table import Table
        from src.models.waiter import Waiter
        from src.models.chef import Chef
        from src.config.settings import TableStatus, WaiterStatus, ChefStatus
        
        current_time = self.current_time
        
        guests = self.modules['guest_manager'].db.query(Guest).all()
        active_guests = [g for g in guests if g.departure_time is None]
        
        tables = self.modules['table_manager'].db.query(Table).all()
        idle_tables = [t for t in tables if t.status == TableStatus.IDLE.value]
        occupied_tables = [t for t in tables if t.status == TableStatus.OCCUPIED.value]
        
        waiters = self.modules['waiter_manager'].db.query(Waiter).all()
        idle_waiters = [w for w in waiters if w.status == WaiterStatus.IDLE.value]
        busy_waiters = [w for w in waiters if w.status == WaiterStatus.BUSY.value]
        
        chefs = self.modules['chef_manager'].db.query(Chef).all()
        idle_chefs = [c for c in chefs if c.status == ChefStatus.IDLE.value]
        busy_chefs = [c for c in chefs if c.status == ChefStatus.BUSY.value]
        
        orders = self.modules['guest_manager'].db.query(GuestOrder).all()
        pending_orders = [o for o in orders if o.status == 'pending']
        cooking_orders = [o for o in orders if o.status == 'cooking']
        serving_orders = [o for o in orders if o.status == 'serving']
        served_orders = [o for o in orders if o.status == 'served']
        
        revenue = self.modules['accounting'].get_daily_revenue(current_time.date())
        
        print(f"\n{'='*80}")
        print(f"时间: 第 {minute} 分钟 | {current_time.strftime('%H:%M:%S')}")
        print(f"{'='*80}")
        
        print(f"\n【客人统计】")
        print(f"  总客人数: {len(guests)}")
        print(f"  在店客人: {len(active_guests)}")
        if active_guests:
            avg_satisfaction = sum(g.satisfaction for g in active_guests) / len(active_guests)
            print(f"  平均满意度: {avg_satisfaction:.1f}")
        
        print(f"\n【餐桌统计】")
        print(f"  总餐桌数: {len(tables)}")
        print(f"  空闲餐桌: {len(idle_tables)}")
        print(f"  占用餐桌: {len(occupied_tables)}")
        
        print(f"\n【服务员统计】")
        print(f"  总服务员数: {len(waiters)}")
        print(f"  空闲服务员: {len(idle_waiters)}")
        print(f"  忙碌服务员: {len(busy_waiters)}")
        if busy_waiters:
            avg_fatigue = sum(w.fatigue for w in busy_waiters) / len(busy_waiters)
            print(f"  平均疲劳度: {avg_fatigue:.1f}")
        
        print(f"\n【厨师统计】")
        print(f"  总厨师数: {len(chefs)}")
        print(f"  空闲厨师: {len(idle_chefs)}")
        print(f"  忙碌厨师: {len(busy_chefs)}")
        
        print(f"\n【订单统计】")
        print(f"  总订单数: {len(orders)}")
        print(f"  待处理订单: {len(pending_orders)}")
        print(f"  烹饪中订单: {len(cooking_orders)}")
        print(f"  待上菜订单: {len(serving_orders)}")
        print(f"  已上菜订单: {len(served_orders)}")
        
        print(f"\n【财务统计】")
        print(f"  当前营收: ¥{revenue:.2f}")

    def stop(self):
        """停止仿真"""
        self.running = False

    def _main_loop(self, duration: int):
        """
        主循环

        Args:
            duration: 仿真时长(分钟)
        """
        for minute in range(duration):
            if not self.running:
                break

            self.current_time += timedelta(minutes=1)

            self._process_minute_events(minute)

            yield self.env.timeout(1)

    def _process_minute_events(self, minute: int):
        """
        处理每分钟事件

        Args:
            minute: 当前分钟数
        """
        day_of_week = self.current_time.weekday()

        self._handle_guest_arrivals(day_of_week, minute)
        self._handle_guest_events()
        self._handle_waiter_events()
        self._handle_chef_events()
        self._handle_inventory_events()
        self._handle_complaint_events()

    def _handle_guest_arrivals(self, day_of_week: int, minute: int):
        """处理客人到达事件"""
        guest_count = self.modules['traffic_generator'].get_guests_for_minute(
            day_of_week, minute
        )

        for _ in range(guest_count):
            self._handle_guest_arrival()

    def _handle_guest_arrival(self):
        """处理单个客人到达"""
        guest_count = random.randint(1, 4)
        table = self.modules['table_manager'].get_available_table(guest_count)

        if table:
            self.modules['table_manager'].occupy_table(table.id, guest_count)

            guest = self.modules['guest_manager'].create_guest({
                'table_id': table.id
            })
            
            from src.models.table import Table
            table_obj = self.modules['table_manager'].db.query(Table).filter(
                Table.id == table.id
            ).first()
            if table_obj:
                table_obj.current_guest_id = guest.id
                self.modules['table_manager'].db.commit()

            self.env.process(self._guest_ordering_process(guest.id))

    def _guest_ordering_process(self, guest_id: int):
        """
        客人点餐流程

        Args:
            guest_id: 客人ID
        """
        from src.models.guest import Guest
        
        try:
            yield self.env.timeout(random.randint(2, 5))

            available_dishes = self.modules['dish_manager'].get_available_dishes()
            if available_dishes:
                guest = self.modules['guest_manager'].db.query(Guest).filter(
                    Guest.id == guest_id
                ).first()

                selected_dishes = random.sample(
                    available_dishes,
                    min(2, len(available_dishes))
                )

                order_ids = self.modules['guest_manager'].place_order(
                    guest_id,
                    [d.id for d in selected_dishes]
                )

                for order_id in order_ids:
                    self._handle_guest_order(guest_id, order_id)
        except Exception as e:
            print(f"客人点餐流程出错: {e}")

    def _handle_guest_order(self, guest_id: int, order_id: int):
        """
        处理客人点餐事件

        Args:
            guest_id: 客人ID
            order_id: 订单ID
        """
        from src.models.guest import GuestOrder
        from src.models.chef import ChefTask

        order = self.modules['guest_manager'].db.query(GuestOrder).filter(
            GuestOrder.id == order_id
        ).first()

        if order:
            from src.models.guest import Guest
            from src.models.table import Table
            guest = self.modules['guest_manager'].db.query(Guest).filter(
                Guest.id == guest_id
            ).first()
            table = self.modules['guest_manager'].db.query(Table).filter(
                Table.id == guest.table_id
            ).first()

            self.modules['table_manager'].add_dish_to_table(table.id, order.dish_id)

            task = ChefTask(
                chef_id=None,
                order_id=order_id,
                dish_id=order.dish_id,
                process_step=1,
                process_type=None,
                status='pending',
                start_time=None,
                estimated_completion_time=None
            )

            self.modules['chef_manager'].db.add(task)
            self.modules['chef_manager'].db.commit()

            self.env.process(self._assign_chef_task(task.id))

    def _assign_chef_task(self, task_id: int):
        """
        分配厨师任务

        Args:
            task_id: 任务ID
        """
        yield from self._assign_chef_task_with_retry(task_id, 0)

    def _chef_cooking_process(self, chef_id: int, task_id: int):
        """
        厨师烹饪流程

        Args:
            chef_id: 厨师ID
            task_id: 任务ID
        """
        from src.models.chef import ChefTask
        from src.models.dish import Dish, DishProcess

        task = self.modules['chef_manager'].db.query(ChefTask).filter(
            ChefTask.id == task_id
        ).first()
        dish = self.modules['chef_manager'].db.query(Dish).filter(
            Dish.id == task.dish_id
        ).first()

        if dish and dish.processes:
            current_process = dish.processes[task.process_step - 1]
            duration = current_process.duration

            yield self.env.timeout(duration)

            success = self.modules['chef_manager'].complete_process_step(
                chef_id, task_id
            )

            if success and task.status == 'completed':
                self._handle_dish_ready(task)

    def _handle_chef_task_failure(self, task, retry_count=0):
        """
        处理厨师任务失败事件 - 重新创建任务让厨师重做

        Args:
            task: 厨师任务
            retry_count: 当前重试次数
        """
        from src.models.guest import GuestOrder
        from src.models.chef import ChefTask

        max_retries = 5

        if retry_count >= max_retries:
            print(f"[订单失败] 订单 {task.order_id} 因厨师多次重试失败，订单取消")
            order = self.modules['guest_manager'].db.query(GuestOrder).filter(
                GuestOrder.id == task.order_id
            ).first()
            if order:
                order.status = 'cancelled'
                self.modules['guest_manager'].db.commit()
            return

        print(f"[厨师重做] 订单 {task.order_id} 因厨师疲劳失败，重新创建任务 (重试 {retry_count + 1}/{max_retries})")

        new_task = ChefTask(
            chef_id=None,
            order_id=task.order_id,
            dish_id=task.dish_id,
            process_step=1,
            process_type=None,
            status='pending',
            start_time=None,
            estimated_completion_time=None
        )

        self.modules['chef_manager'].db.add(new_task)
        self.modules['chef_manager'].db.commit()

        self.env.process(self._assign_chef_task_with_retry(new_task.id, retry_count + 1))

    def _assign_chef_task_with_retry(self, task_id: int, retry_count: int = 0):
        """
        分配厨师任务（带重试计数）

        Args:
            task_id: 任务ID
            retry_count: 当前重试次数
        """
        from src.models.chef import ChefTask

        task = self.modules['chef_manager'].db.query(ChefTask).filter(
            ChefTask.id == task_id
        ).first()

        if task:
            max_assign_retries = 3
            assign_retry_count = 0
            
            while task.status == 'pending' and assign_retry_count < max_assign_retries:
                from src.models.chef import Chef
                from src.models.dish import Dish, DishProcess

                dish = self.modules['chef_manager'].db.query(Dish).filter(
                    Dish.id == task.dish_id
                ).first()

                if dish and dish.processes:
                    available_chefs = self.modules['chef_manager'].get_idle_chefs()
                    all_rejected = True
                    
                    for chef in available_chefs:
                        if self.modules['chef_manager'].check_fatigue_failure(chef):
                            failure_probability = (chef.fatigue - 100) / 100
                            print(f"[疲劳失败] 厨师 {chef.name} 疲劳度({chef.fatigue})过高，拒绝任务 (失败概率: {failure_probability:.1%})")
                            chef.failed_dishes += 1
                            chef.fatigue = max(0, chef.fatigue - 30)
                            self.modules['chef_manager'].db.commit()
                            continue
                        
                        all_rejected = False
                        self.modules['chef_manager'].assign_cooking_task(chef.id, task)
                        self.env.process(self._chef_cooking_process(chef.id, task.id))
                        break
                    
                    if not all_rejected:
                        break
                
                assign_retry_count += 1
                if assign_retry_count < max_assign_retries:
                    yield self.env.timeout(1)
            
            if task.status == 'pending':
                task.status = 'failed'
                task.estimated_completion_time = datetime.now()
                self.modules['chef_manager'].db.commit()
                print(f"[任务失败] 厨师任务 {task_id} 因所有厨师疲劳度过高而失败")
                self._handle_chef_task_failure(task, retry_count)

    def _handle_dish_ready(self, task):
        """
        处理菜品完成事件

        Args:
            task: 厨师任务
        """
        from src.models.guest import GuestOrder, Guest
        from src.models.table import Table
        from src.models.waiter import WaiterTask
        from src.config.settings import TaskType

        order = self.modules['guest_manager'].db.query(GuestOrder).filter(
            GuestOrder.id == task.order_id
        ).first()

        if order:
            order.status = 'serving'
            order.serve_time = datetime.now()
            order.wait_time = int((order.serve_time - order.order_time).total_seconds() / 60)

            guest = self.modules['guest_manager'].db.query(Guest).filter(
                Guest.id == order.guest_id
            ).first()
            table = self.modules['guest_manager'].db.query(Table).filter(
                Table.id == guest.table_id
            ).first()
            
            # 将菜品添加到餐桌的待上菜列表
            import json
            current_dishes = []
            if table.pending_dishes_json:
                try:
                    current_dishes = json.loads(table.pending_dishes_json)
                except:
                    current_dishes = []
            current_dishes.append(order.dish_id)
            table.pending_dishes_json = json.dumps(current_dishes)
            self.modules['guest_manager'].db.flush()
            print(f"调试: 菜品 {order.dish_id} 已添加到餐桌 {table.id} 的待上菜列表，当前列表: {current_dishes}")

            waiter_task = WaiterTask(
                waiter_id=None,
                task_type=TaskType.SERVE_DISH.value,
                priority=1,
                target_table_id=table.id,
                target_x=table.x_coordinate,
                target_y=table.y_coordinate,
                status='pending',
                created_time=datetime.now(),
                completed_time=None,
                estimated_duration=5
            )

            self.modules['waiter_manager'].db.add(waiter_task)
            self.modules['waiter_manager'].db.commit()

            self.env.process(self._assign_waiter_task(waiter_task.id))

    def _assign_waiter_task(self, task_id: int):
        """
        分配服务员任务

        Args:
            task_id: 任务ID
        """
        from src.models.waiter import WaiterTask

        task = self.modules['waiter_manager'].db.query(WaiterTask).filter(
            WaiterTask.id == task_id
        ).first()

        if task:
            max_retries = 3
            retry_count = 0
            
            while task.status == 'pending' and retry_count < max_retries:
                waiters = self.modules['waiter_manager'].get_idle_waiters()
                all_rejected = True
                
                for waiter in waiters:
                    if waiter.fatigue >= 100:
                        failure_probability = (waiter.fatigue - 100) / 100
                        import random
                        if random.random() < failure_probability:
                            print(f"[疲劳失败] 服务员 {waiter.name} 疲劳度({waiter.fatigue})过高，拒绝任务 (失败概率: {failure_probability:.1%})")
                            waiter.failed_tasks += 1
                            waiter.fatigue = max(0, waiter.fatigue - 30)
                            self.modules['waiter_manager'].db.commit()
                            continue
                    
                    all_rejected = False
                    self.modules['waiter_manager'].assign_task(waiter.id, task)
                    self.env.process(self._waiter_task_process(waiter.id, task.id))
                    break
                
                if not all_rejected:
                    break
                
                retry_count += 1
                if retry_count < max_retries:
                    yield self.env.timeout(1)
            
            if task.status == 'pending':
                task.status = 'failed'
                task.completed_time = datetime.now()
                self.modules['waiter_manager'].db.commit()
                print(f"[任务失败] 任务 {task_id} 因所有服务员疲劳度过高而失败")
                self._handle_task_failure(task)

    def _waiter_task_process(self, waiter_id: int, task_id: int):
        """
        服务员任务流程

        Args:
            waiter_id: 服务员ID
            task_id: 任务ID
        """
        from src.models.waiter import WaiterTask

        task = self.modules['waiter_manager'].db.query(WaiterTask).filter(
            WaiterTask.id == task_id
        ).first()

        if task:
            yield self.env.timeout(task.estimated_duration)
            self.modules['waiter_manager'].complete_task(waiter_id, task_id)
            self._handle_waiter_task_complete(task)

    def _handle_waiter_task_complete(self, task):
        """
        处理服务员任务完成事件

        Args:
            task: 服务员任务
        """
        from src.config.settings import TaskType
        from src.models.table import Table
        from src.models.guest import GuestOrder, Guest

        if task.task_type == TaskType.SERVE_DISH.value:
            table = self.modules['table_manager'].db.query(Table).filter(
                Table.id == task.target_table_id
            ).first()

            if table:
                if not hasattr(table, 'pending_dishes') or not table.pending_dishes:
                    print(f"调试: 餐桌 {table.id} 没有待上菜菜品")
                    return
                
                dish_id = table.pending_dishes[0]
                self.modules['table_manager'].mark_dish_served(table.id, dish_id)

                if not table.current_guest_id:
                    print(f"调试: 餐桌 {table.id} 没有客人ID")
                    return

                order = self.modules['guest_manager'].db.query(GuestOrder).filter(
                    GuestOrder.guest_id == table.current_guest_id,
                    GuestOrder.dish_id == dish_id,
                    GuestOrder.status == 'serving'
                ).first()

                if order:
                    order.status = 'served'
                    
                    from src.models.dish import Dish
                    dish = self.modules['guest_manager'].db.query(Dish).filter(
                        Dish.id == order.dish_id
                    ).first()
                    
                    if dish:
                        self.modules['accounting'].record_income(
                            amount=dish.price,
                            category='dish_sales',
                            order_id=order.id,
                            description=f'菜品销售：{dish.name}'
                        )
                        print(f"调试: 订单 {order.id} 已上菜，收入 ¥{dish.price}")

                    guest = self.modules['guest_manager'].db.query(Guest).filter(
                        Guest.id == order.guest_id
                    ).first()

                    if order.wait_time > 30:
                        guest.satisfaction -= 20
                else:
                    print(f"调试: 未找到符合条件的订单 - 客人ID: {table.current_guest_id}, 菜品ID: {dish_id}")

    def _handle_task_failure(self, task):
        """
        处理任务失败事件 - 不记录营收，触发客人投诉

        Args:
            task: 服务员任务
        """
        from src.config.settings import TaskType
        from src.models.table import Table
        from src.models.guest import GuestOrder, Guest

        if task.task_type == TaskType.SERVE_DISH.value:
            table = self.modules['table_manager'].db.query(Table).filter(
                Table.id == task.target_table_id
            ).first()

            if table:
                if not hasattr(table, 'pending_dishes') or not table.pending_dishes:
                    return
                
                dish_id = table.pending_dishes[0] if table.pending_dishes else None
                if dish_id:
                    self.modules['table_manager'].mark_dish_served(table.id, dish_id)

                if not table.current_guest_id:
                    return

                order = self.modules['guest_manager'].db.query(GuestOrder).filter(
                    GuestOrder.guest_id == table.current_guest_id,
                    GuestOrder.dish_id == dish_id,
                    GuestOrder.status == 'serving'
                ).first()

                if order:
                    order.status = 'failed'
                    self.modules['guest_manager'].db.commit()
                    print(f"[订单失败] 订单 {order.id} 因服务员疲劳失败，不计入营收")

                    guest = self.modules['guest_manager'].db.query(Guest).filter(
                        Guest.id == order.guest_id
                    ).first()

                    if guest:
                        guest.satisfaction -= 30
                        self.modules['complaint_monitor'].record_complaint(
                            guest.id,
                            'service_quality',
                            '服务员疲劳导致送餐失败'
                        )
                        print(f"[客人投诉] 客人 {guest.id} 因送餐失败投诉，满意度降至 {guest.satisfaction}")

    def _handle_guest_events(self):
        """处理客人事件"""
        from src.models.guest import Guest

        guests = self.modules['guest_manager'].db.query(Guest).filter(
            Guest.departure_time.is_(None)
        ).all()

        for guest in guests:
            if random.random() < 0.01:
                self._handle_random_guest_event(guest.id)

    def _handle_random_guest_event(self, guest_id: int):
        """
        处理随机客人事件

        Args:
            guest_id: 客人ID
        """
        event_types = ['request_help', 'complaint']
        event_type = random.choice(event_types)

        if event_type == 'request_help':
            self._handle_guest_help_request(guest_id)
        elif event_type == 'complaint':
            self._handle_guest_complaint(guest_id)

    def _handle_guest_help_request(self, guest_id: int):
        """
        处理客人求助请求

        Args:
            guest_id: 客人ID
        """
        from src.models.guest import Guest
        from src.models.table import Table
        from src.models.waiter import WaiterTask
        from src.config.settings import TaskType

        guest = self.modules['guest_manager'].db.query(Guest).filter(
            Guest.id == guest_id
        ).first()

        if guest:
            table = self.modules['guest_manager'].db.query(Table).filter(
                Table.id == guest.table_id
            ).first()

            waiter_task = WaiterTask(
                waiter_id=None,
                task_type=TaskType.FETCH_DISH.value,
                priority=2,
                target_table_id=table.id,
                target_x=table.x_coordinate,
                target_y=table.y_coordinate,
                status='pending',
                created_time=datetime.now(),
                completed_time=None,
                estimated_duration=3
            )

            self.modules['waiter_manager'].db.add(waiter_task)
            self.modules['waiter_manager'].db.commit()

    def _handle_guest_complaint(self, guest_id: int):
        """
        处理客人投诉

        Args:
            guest_id: 客人ID
        """
        if self.modules['guest_manager'].check_complaint(guest_id):
            self.modules['complaint_monitor'].record_complaint(
                guest_id,
                'service_quality',
                '客人主动投诉'
            )

    def _handle_waiter_events(self):
        """处理服务员事件"""
        from src.models.waiter import Waiter
        from src.config.settings import WaiterStatus

        waiters = self.modules['waiter_manager'].db.query(Waiter).filter(
            Waiter.status == WaiterStatus.BUSY.value
        ).all()

        for waiter in waiters:
            if waiter.fatigue > 100:
                self.modules['waiter_manager'].rest_waiter(waiter.id, 5)

    def _handle_chef_events(self):
        """处理厨师事件"""
        from src.models.chef import Chef
        from src.config.settings import ChefStatus

        chefs = self.modules['chef_manager'].db.query(Chef).filter(
            Chef.status == ChefStatus.BUSY.value
        ).all()

        for chef in chefs:
            if chef.fatigue > 100:
                chef.status = ChefStatus.RESTING.value
                chef.fatigue = max(0, chef.fatigue - 10)

    def _handle_inventory_events(self):
        """处理库存事件"""
        restock_needed = self.modules['inventory_manager'].check_restock_needed()

        for ingredient_id in restock_needed:
            from src.models.inventory import Ingredient

            ing = self.modules['inventory_manager'].db.query(Ingredient).filter(
                Ingredient.id == ingredient_id
            ).first()

            if ing:
                self.modules['inventory_manager'].restock_ingredient(
                    ingredient_id,
                    ing.restock_cycle * 10,
                    ing.restock_cycle * 10 * 0.5
                )

    def _handle_complaint_events(self):
        """处理投诉事件"""
        from src.models.guest import GuestOrder

        orders = self.modules['guest_manager'].db.query(GuestOrder).filter(
            GuestOrder.status == 'pending'
        ).all()

        for order in orders:
            wait_time = (datetime.now() - order.order_time).total_seconds() / 60
            if wait_time > 30:
                self.modules['complaint_monitor'].check_service_timeout(
                    order.guest_id, datetime.now()
                )

    def _handle_chef_process_complete(self, task):
        """处理厨师工序完成事件"""
        pass

    def get_statistics(self) -> Dict:
        """
        获取仿真统计信息

        Returns:
            统计信息字典
        """
        return {
            'current_time': self.current_time,
            'guest_stats': self.modules['guest_manager'].get_guest_statistics(),
            'waiter_stats': self._get_waiter_statistics(),
            'chef_stats': self._get_chef_statistics(),
            'financial_stats': self._get_financial_statistics()
        }

    def _get_waiter_statistics(self) -> Dict:
        """获取服务员统计"""
        from src.models.waiter import Waiter
        from src.config.settings import WaiterStatus

        waiters = self.modules['waiter_manager'].db.query(Waiter).all()
        return {
            'total_waiters': len(waiters),
            'busy_waiters': len([w for w in waiters if w.status == WaiterStatus.BUSY.value]),
            'total_tasks_completed': sum(w.total_tasks_completed for w in waiters),
            'failed_tasks': sum(w.failed_tasks for w in waiters)
        }

    def _get_chef_statistics(self) -> Dict:
        """获取厨师统计"""
        from src.models.chef import Chef
        from src.config.settings import ChefStatus

        chefs = self.modules['chef_manager'].db.query(Chef).all()
        return {
            'total_chefs': len(chefs),
            'busy_chefs': len([c for c in chefs if c.status == ChefStatus.BUSY.value]),
            'total_dishes_completed': sum(c.total_dishes_completed for c in chefs),
            'failed_dishes': sum(c.failed_dishes for c in chefs)
        }

    def _get_financial_statistics(self) -> Dict:
        """获取财务统计"""
        today = datetime.now().date()
        return {
            'daily_revenue': self.modules['accounting'].get_daily_revenue(today),
            'weekly_profit': self.modules['accounting'].get_profit(
                datetime.now() - timedelta(days=7),
                datetime.now()
            )
        }
