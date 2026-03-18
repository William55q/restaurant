"""
厨师疲劳度测试脚本 - 单独测试厨师疲劳度机制
Chef fatigue test script - testing chef fatigue mechanism separately
"""

import os
from datetime import datetime, timedelta
from src.config.database import DatabaseConfig
from src.config.settings import RestaurantConfig, SimulationConfig
from src.engine.simulation_engine import SimulationEngine
from src.models.traffic import TrafficPattern


def clean_database():
    """清理数据库"""
    db_file = "restaurant.db"
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"已删除旧数据库文件: {db_file}")


def setup_high_traffic(db_session, guests_per_minute=2):
    """设置高客流模式：每分钟多位顾客"""
    print(f"设置高客流模式：每分钟 {guests_per_minute} 位顾客...")
    
    for day in range(7):
        for minute in range(1440):
            pattern = TrafficPattern(
                day_of_week=day,
                time_slot=minute,
                guest_count=guests_per_minute
            )
            db_session.add(pattern)
    
    db_session.commit()
    print(f"完成：每分钟 {guests_per_minute} 位顾客的客流模式已设置")


def setup_tables(db_session, table_count):
    """设置餐桌"""
    print(f"设置 {table_count} 张餐桌...")
    
    from src.models.table import Table
    from src.config.settings import TableStatus
    
    for i in range(table_count):
        table = Table(
            table_number=i + 1,
            x_coordinate=(i % 5) * 2.0,
            y_coordinate=(i // 5) * 2.0,
            capacity=4,
            is_private_room=False,
            status=TableStatus.IDLE.value,
            current_guest_count=0
        )
        db_session.add(table)
    
    db_session.commit()
    print(f"完成：{table_count} 张餐桌已设置")


def setup_waiters(db_session, waiter_count):
    """设置服务员"""
    print(f"设置 {waiter_count} 名服务员...")
    
    from src.models.waiter import Waiter
    from src.config.settings import WaiterStatus
    
    for i in range(waiter_count):
        waiter = Waiter(
            name=f"服务员{i+1}",
            x_coordinate=0.0,
            y_coordinate=0.0,
            fatigue=0,
            status=WaiterStatus.IDLE.value,
            total_tasks_completed=0,
            failed_tasks=0
        )
        db_session.add(waiter)
    
    db_session.commit()
    print(f"完成：{waiter_count} 名服务员已设置")


def setup_chefs(db_session, chef_count, initial_fatigue=0):
    """设置厨师"""
    print(f"设置 {chef_count} 名厨师...")
    
    from src.models.chef import Chef
    from src.config.settings import ChefStatus
    
    for i in range(chef_count):
        chef = Chef(
            name=f"厨师{i+1}",
            fatigue=initial_fatigue,
            status=ChefStatus.IDLE.value,
            total_dishes_completed=0,
            failed_dishes=0
        )
        db_session.add(chef)
    
    db_session.commit()
    print(f"完成：{chef_count} 名厨师已设置，初始疲劳度: {initial_fatigue}")


def setup_dishes(db_session):
    """设置菜品"""
    print("设置菜品...")
    
    from src.models.dish import Dish, DishProcess, DishIngredient
    from src.models.inventory import Ingredient
    from src.config.settings import ProcessType
    
    ingredients = [
        {'name': '猪肉', 'unit': '克', 'stock': 10000, 'shelf_life': 7, 'restock_cycle': 100},
        {'name': '鸡肉', 'unit': '克', 'stock': 10000, 'shelf_life': 7, 'restock_cycle': 100},
        {'name': '蔬菜', 'unit': '克', 'stock': 10000, 'shelf_life': 3, 'restock_cycle': 100},
        {'name': '米饭', 'unit': '克', 'stock': 20000, 'shelf_life': 1, 'restock_cycle': 200},
    ]
    
    ingredient_ids = []
    for ing_data in ingredients:
        ingredient = Ingredient(
            name=ing_data['name'],
            unit=ing_data['unit'],
            stock=ing_data['stock'],
            shelf_life=ing_data['shelf_life'],
            restock_cycle=ing_data['restock_cycle']
        )
        db_session.add(ingredient)
        db_session.flush()
        ingredient_ids.append(ingredient.id)
    
    dishes = [
        {'name': '红烧肉', 'price': 38.0, 'avg_prep_time': 10, 'ingredients': [ingredient_ids[0], ingredient_ids[2]]},
        {'name': '宫保鸡丁', 'price': 32.0, 'avg_prep_time': 8, 'ingredients': [ingredient_ids[1], ingredient_ids[2]]},
        {'name': '蛋炒饭', 'price': 18.0, 'avg_prep_time': 5, 'ingredients': [ingredient_ids[3], ingredient_ids[2]]},
    ]
    
    for dish_data in dishes:
        dish = Dish(
            name=dish_data['name'],
            price=dish_data['price'],
            avg_prep_time=dish_data['avg_prep_time'],
            status='active'
        )
        db_session.add(dish)
        db_session.flush()
        
        process = DishProcess(
            dish_id=dish.id,
            step_order=1,
            process_type=ProcessType.FRY.value,
            duration=dish_data['avg_prep_time']
        )
        db_session.add(process)
        
        for ing_id in dish_data['ingredients']:
            dish_ingredient = DishIngredient(
                dish_id=dish.id,
                ingredient_id=ing_id,
                amount=200
            )
            db_session.add(dish_ingredient)
    
    db_session.commit()
    print("完成：菜品已设置")


def print_system_state(engine, minute):
    """打印系统状态"""
    from src.models.guest import Guest, GuestOrder
    from src.models.table import Table
    from src.models.waiter import Waiter
    from src.models.chef import Chef
    from src.config.settings import TableStatus, WaiterStatus, ChefStatus
    
    current_time = engine.current_time
    
    guests = engine.modules['guest_manager'].db.query(Guest).all()
    active_guests = [g for g in guests if g.departure_time is None]
    
    tables = engine.modules['table_manager'].db.query(Table).all()
    idle_tables = [t for t in tables if t.status == TableStatus.IDLE.value]
    occupied_tables = [t for t in tables if t.status == TableStatus.OCCUPIED.value]
    
    waiters = engine.modules['waiter_manager'].db.query(Waiter).all()
    idle_waiters = [w for w in waiters if w.status == WaiterStatus.IDLE.value]
    busy_waiters = [w for w in waiters if w.status == WaiterStatus.BUSY.value]
    
    chefs = engine.modules['chef_manager'].db.query(Chef).all()
    idle_chefs = [c for c in chefs if c.status == ChefStatus.IDLE.value]
    busy_chefs = [c for c in chefs if c.status == ChefStatus.BUSY.value]
    
    orders = engine.modules['guest_manager'].db.query(GuestOrder).all()
    pending_orders = [o for o in orders if o.status == 'pending']
    cooking_orders = [o for o in orders if o.status == 'cooking']
    serving_orders = [o for o in orders if o.status == 'serving']
    served_orders = [o for o in orders if o.status == 'served']
    failed_orders = [o for o in orders if o.status == 'failed']
    
    revenue = engine.modules['accounting'].get_daily_revenue(current_time.date())
    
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
    if waiters:
        avg_fatigue = sum(w.fatigue for w in waiters) / len(waiters)
        print(f"  平均疲劳度: {avg_fatigue:.1f}")
    
    print(f"\n【厨师统计】")
    print(f"  总厨师数: {len(chefs)}")
    print(f"  空闲厨师: {len(idle_chefs)}")
    print(f"  忙碌厨师: {len(busy_chefs)}")
    if chefs:
        avg_fatigue = sum(c.fatigue for c in chefs) / len(chefs)
        print(f"  平均疲劳度: {avg_fatigue:.1f}")
        print(f"  疲劳度详情:")
        for chef in chefs:
            print(f"    {chef.name}: 疲劳度={chef.fatigue}, 状态={chef.status}, 完成={chef.total_dishes_completed}, 失败={chef.failed_dishes}")
    
    print(f"\n【订单统计】")
    print(f"  总订单数: {len(orders)}")
    print(f"  待处理订单: {len(pending_orders)}")
    print(f"  烹饪中订单: {len(cooking_orders)}")
    print(f"  待上菜订单: {len(serving_orders)}")
    print(f"  已上菜订单: {len(served_orders)}")
    print(f"  失败订单: {len(failed_orders)}")
    
    print(f"\n【财务统计】")
    print(f"  当前营收: ¥{revenue:.2f}")


def run_test():
    """运行厨师疲劳度测试"""
    print("="*80)
    print("餐饮模拟系统 - 厨师疲劳度测试")
    print("测试条件: 高客流、少厨师，测试厨师疲劳度机制")
    print("="*80)
    
    clean_database()
    
    db_config = DatabaseConfig()
    db_config.create_tables()
    
    setup_high_traffic(db_config.get_session(), guests_per_minute=2)
    
    restaurant_config = RestaurantConfig(
        name="厨师疲劳度测试餐厅",
        opening_hour=10,
        closing_hour=12,
        total_tables=20,
        total_waiters=5,
        total_chefs=1
    )
    
    setup_tables(db_config.get_session(), restaurant_config.total_tables)
    setup_waiters(db_config.get_session(), restaurant_config.total_waiters)
    setup_chefs(db_config.get_session(), restaurant_config.total_chefs, initial_fatigue=90)
    setup_dishes(db_config.get_session())
    
    simulation_config = SimulationConfig(
        time_step=1,
        total_duration=60,
        disturbance_factor=0.0
    )
    
    print(f"\n餐厅配置:")
    print(f"  名称: {restaurant_config.name}")
    print(f"  营业时间: {restaurant_config.opening_hour}:00 - {restaurant_config.closing_hour}:00")
    print(f"  餐桌数量: {restaurant_config.total_tables}")
    print(f"  服务员数量: {restaurant_config.total_waiters}")
    print(f"  厨师数量: {restaurant_config.total_chefs}")
    
    print(f"\n仿真配置:")
    print(f"  时间步长: {simulation_config.time_step} 分钟")
    print(f"  仿真时长: {simulation_config.total_duration} 分钟")
    print(f"  扰动因子: {simulation_config.disturbance_factor}")
    
    engine = SimulationEngine({
        'db_session': db_config.get_session(),
        'restaurant_config': restaurant_config,
        'simulation_config': simulation_config,
        'floor_plan': None
    })
    
    print("\n开始厨师疲劳度测试...")
    print("-"*80)
    
    try:
        engine.start(simulation_config.total_duration)
        
        print("\n" + "="*80)
        print("厨师疲劳度测试完成!")
        print("="*80)
        
        stats = engine.get_statistics()
        print(f"\n最终统计:")
        print(f"  当前时间: {stats['current_time']}")
        print(f"\n  客人统计:")
        print(f"    总客人数: {stats['guest_stats']['total_guests']}")
        print(f"    平均满意度: {stats['guest_stats']['average_satisfaction']:.2f}")
        print(f"    投诉率: {stats['guest_stats']['complaint_rate']:.2f}%")
        print(f"\n  服务员统计:")
        print(f"    总任务数: {stats['waiter_stats']['total_tasks_completed']}")
        print(f"    失败任务数: {stats['waiter_stats']['failed_tasks']}")
        print(f"\n  厨师统计:")
        print(f"    总制作数: {stats['chef_stats']['total_dishes_completed']}")
        print(f"    失败制作数: {stats['chef_stats']['failed_dishes']}")
        if stats['chef_stats']['total_dishes_completed'] > 0:
            success_rate = ((stats['chef_stats']['total_dishes_completed'] - stats['chef_stats']['failed_dishes']) / 
                         stats['chef_stats']['total_dishes_completed'] * 100)
            print(f"    成功率: {success_rate:.2f}%")
        print(f"\n  财务统计:")
        print(f"    日营收: ¥{stats['financial_stats']['daily_revenue']:.2f}")
        print(f"    周利润: ¥{stats['financial_stats']['weekly_profit']:.2f}")
        
    except KeyboardInterrupt:
        print("\n\n仿真被用户中断")
    except Exception as e:
        print(f"\n\n仿真出错: {e}")
        import traceback
        traceback.print_exc()
        raise
    
    print("\n" + "="*80)


if __name__ == "__main__":
    run_test()
