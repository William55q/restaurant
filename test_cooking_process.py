"""
测试制作工序功能
Test cooking process functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.database import DatabaseConfig
from src.models.chef import Chef, ChefTask
from src.models.dish import Dish, DishProcess, DishIngredient
from src.models.inventory import Ingredient
from src.managers.chef_manager import ChefManager
from src.config.settings import ChefStatus, ProcessType
from datetime import datetime, timedelta


def setup_database():
    """设置测试数据库"""
    db_config = DatabaseConfig()
    db_config.create_tables()
    return db_config.get_session()


def setup_test_data(db):
    """设置测试数据"""
    ingredients = [
        {'name': '猪肉', 'unit': '克', 'stock': 5000, 'shelf_life': 7, 'restock_cycle': 100},
        {'name': '鸡肉', 'unit': '克', 'stock': 5000, 'shelf_life': 7, 'restock_cycle': 100},
        {'name': '蔬菜', 'unit': '克', 'stock': 5000, 'shelf_life': 3, 'restock_cycle': 100},
    ]
    
    ingredient_ids = []
    for ing_data in ingredients:
        ingredient = Ingredient(**ing_data)
        db.add(ingredient)
        db.flush()
        ingredient_ids.append(ingredient.id)
    
    chefs = [
        {'name': '厨师1'},
        {'name': '厨师2'},
        {'name': '厨师3'}
    ]
    
    chef_ids = []
    for chef_data in chefs:
        chef = Chef(**chef_data)
        db.add(chef)
        db.flush()
        chef_ids.append(chef.id)
    
    db.commit()
    return ingredient_ids, chef_ids


def create_test_dish(db, ingredient_ids, name, processes):
    """创建测试菜品"""
    dish = Dish(
        name=name,
        price=30.00,
        profit_rate=0.6,
        avg_prep_time=15,
        status='active',
        sales_count=0
    )
    db.add(dish)
    db.flush()
    
    for i, proc_data in enumerate(processes, 1):
        process = DishProcess(
            dish_id=dish.id,
            step_order=i,
            process_type=proc_data['type'],
            duration=proc_data['duration']
        )
        db.add(process)
    
    for ing_id in ingredient_ids:
        dish_ingredient = DishIngredient(
            dish_id=dish.id,
            ingredient_id=ing_id,
            amount=200
        )
        db.add(dish_ingredient)
    
    db.commit()
    return dish.id


def test_add_chef(db, chef_manager):
    """测试添加厨师"""
    print("\n=== 测试添加厨师 ===")
    
    chef_data = {'name': '测试厨师'}
    chef_id = chef_manager.add_chef(chef_data)
    assert chef_id > 0, "厨师ID应该大于0"
    print(f"✓ 添加厨师成功，ID: {chef_id}")
    
    chef = db.query(Chef).filter(Chef.id == chef_id).first()
    assert chef is not None, "厨师应该存在"
    assert chef.name == '测试厨师', "厨师名称应该匹配"
    print(f"✓ 厨师信息验证通过")
    
    return chef_id


def test_get_idle_chefs(db, chef_manager):
    """测试获取空闲厨师"""
    print("\n=== 测试获取空闲厨师 ===")
    
    idle_chefs = chef_manager.get_idle_chefs()
    assert len(idle_chefs) > 0, "应该有空闲厨师"
    print(f"✓ 获取到 {len(idle_chefs)} 个空闲厨师")
    
    for chef in idle_chefs:
        print(f"  - {chef.name} (疲劳度: {chef.fatigue})")


def test_create_task(db, chef_manager, dish_id):
    """测试创建烹饪任务"""
    print("\n=== 测试创建烹饪任务 ===")
    
    task_data = {
        'order_id': 1,
        'dish_id': dish_id
    }
    
    task_id = chef_manager.create_task(task_data)
    assert task_id > 0, "任务ID应该大于0"
    print(f"✓ 创建任务成功，ID: {task_id}")
    
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    assert task is not None, "任务应该存在"
    assert task.status == 'pending', "任务状态应该是pending"
    print(f"✓ 任务信息验证通过")
    
    return task_id


def test_process_locks(db, chef_manager):
    """测试工序锁机制"""
    print("\n=== 测试工序锁机制 ===")
    
    locks_status = chef_manager.get_process_locks_status()
    print(f"初始锁状态: {locks_status}")
    
    assert chef_manager.can_start_process(ProcessType.STEAM) is True, "STEAM应该可以并行"
    assert chef_manager.can_start_process(ProcessType.FRY) is True, "FRY应该可以并行"
    assert chef_manager.can_start_process(ProcessType.BOIL) is True, "BOIL应该可以开始"
    assert chef_manager.can_start_process(ProcessType.PAN_FRY) is True, "PAN_FRY应该可以开始"
    print(f"✓ 所有工序都可以开始")
    
    chef_manager.acquire_process_lock(ProcessType.BOIL, 1)
    assert chef_manager.can_start_process(ProcessType.BOIL) is False, "BOIL被锁定后不应该可以开始"
    print(f"✓ BOIL锁定后无法再次开始")
    
    chef_manager.release_process_lock(ProcessType.BOIL, 1)
    assert chef_manager.can_start_process(ProcessType.BOIL) is True, "释放锁后应该可以开始"
    print(f"✓ 释放锁后可以再次开始")


def test_assign_cooking_task(db, chef_manager, dish_id):
    """测试分配烹饪任务"""
    print("\n=== 测试分配烹饪任务 ===")
    
    task_data = {
        'order_id': 2,
        'dish_id': dish_id
    }
    task_id = chef_manager.create_task(task_data)
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    assert len(idle_chefs) > 0, "应该有空闲厨师"
    chef = idle_chefs[0]
    
    result = chef_manager.assign_cooking_task(chef.id, task)
    assert result is True, "分配任务应该成功"
    print(f"✓ 分配任务成功: 厨师 {chef.name} -> 任务 {task_id}")
    
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    assert task.status == 'in_progress', "任务状态应该是in_progress"
    assert task.chef_id == chef.id, "任务应该分配给指定厨师"
    print(f"✓ 任务状态验证通过")
    
    chef = db.query(Chef).filter(Chef.id == chef.id).first()
    assert chef.status == ChefStatus.BUSY.value, "厨师状态应该是BUSY"
    print(f"✓ 厨师状态验证通过")
    
    return chef.id, task_id


def test_parallel_processes(db, chef_manager):
    """测试并行工序"""
    print("\n=== 测试并行工序 ===")
    
    dish_id = create_test_dish(db, [1, 2], '蒸蛋', [
        {'type': ProcessType.STEAM.value, 'duration': 10}
    ])
    
    task1_data = {'order_id': 3, 'dish_id': dish_id}
    task1_id = chef_manager.create_task(task1_data)
    task1 = db.query(ChefTask).filter(ChefTask.id == task1_id).first()
    
    task2_data = {'order_id': 4, 'dish_id': dish_id}
    task2_id = chef_manager.create_task(task2_data)
    task2 = db.query(ChefTask).filter(ChefTask.id == task2_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    if len(idle_chefs) >= 2:
        chef1 = idle_chefs[0]
        chef2 = idle_chefs[1]
        
        result1 = chef_manager.assign_cooking_task(chef1.id, task1)
        result2 = chef_manager.assign_cooking_task(chef2.id, task2)
        
        assert result1 is True, "第一个任务应该分配成功"
        assert result2 is True, "第二个任务应该分配成功（STEAM可以并行）"
        print(f"✓ STEAM工序可以并行执行")
        
        chef_manager.complete_process_step(chef1.id, task1_id)
        chef_manager.complete_process_step(chef2.id, task2_id)
        
        print(f"✓ 两个并行任务都完成")


def test_mutually_exclusive_processes(db, chef_manager):
    """测试互斥工序"""
    print("\n=== 测试互斥工序 ===")
    
    chef_manager.process_locks = {
        ProcessType.FRY: None,
        ProcessType.BOIL: None,
        ProcessType.PAN_FRY: None
    }
    
    dish_id = create_test_dish(db, [1, 2], '炒菜', [
        {'type': ProcessType.PAN_FRY.value, 'duration': 10}
    ])
    
    task1_data = {'order_id': 5, 'dish_id': dish_id}
    task1_id = chef_manager.create_task(task1_data)
    task1 = db.query(ChefTask).filter(ChefTask.id == task1_id).first()
    
    task2_data = {'order_id': 6, 'dish_id': dish_id}
    task2_id = chef_manager.create_task(task2_data)
    task2 = db.query(ChefTask).filter(ChefTask.id == task2_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    if len(idle_chefs) >= 2:
        chef1 = idle_chefs[0]
        chef2 = idle_chefs[1]
        
        result1 = chef_manager.assign_cooking_task(chef1.id, task1)
        result2 = chef_manager.assign_cooking_task(chef2.id, task2)
        
        assert result1 is True, "第一个任务应该分配成功"
        assert result2 is False, "第二个任务应该分配失败（PAN_FRY互斥）"
        print(f"✓ PAN_FRY工序互斥，第二个任务无法开始")
        
        chef_manager.complete_process_step(chef1.id, task1_id)
        
        result3 = chef_manager.assign_cooking_task(chef2.id, task2)
        assert result3 is True, "第一个任务完成后，第二个任务应该可以开始"
        print(f"✓ 第一个任务完成后，第二个任务可以开始")


def test_multi_step_process(db, chef_manager):
    """测试多步骤工序"""
    print("\n=== 测试多步骤工序 ===")
    
    chef_manager.process_locks = {
        ProcessType.FRY: None,
        ProcessType.BOIL: None,
        ProcessType.PAN_FRY: None
    }
    
    dish_id = create_test_dish(db, [1, 2], '宫保鸡丁', [
        {'type': ProcessType.FRY.value, 'duration': 3},
        {'type': ProcessType.PAN_FRY.value, 'duration': 8}
    ])
    
    task_data = {'order_id': 7, 'dish_id': dish_id}
    task_id = chef_manager.create_task(task_data)
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    if idle_chefs:
        chef = idle_chefs[0]
        
        result = chef_manager.assign_cooking_task(chef.id, task)
        assert result is True, "分配任务应该成功"
        print(f"✓ 任务分配成功，开始第一步: {task.process_type}")
        
        task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
        assert task.process_step == 1, "应该是第一步"
        
        result = chef_manager.complete_process_step(chef.id, task_id)
        assert result is True, "完成第一步应该成功"
        print(f"✓ 第一步完成，切换到第二步")
        
        task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
        assert task.process_step == 2, "应该是第二步"
        assert task.process_type == ProcessType.PAN_FRY.value, "第二步应该是PAN_FRY"
        
        result = chef_manager.complete_process_step(chef.id, task_id)
        assert result is True, "完成第二步应该成功"
        print(f"✓ 第二步完成，任务完成")
        
        task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
        assert task.status == 'completed', "任务状态应该是completed"


def test_process_transition_timeout(db, chef_manager):
    """测试工序衔接超时"""
    print("\n=== 测试工序衔接超时 ===")
    
    dish_id = create_test_dish(db, [1, 2], '测试菜品', [
        {'type': ProcessType.FRY.value, 'duration': 3},
        {'type': ProcessType.PAN_FRY.value, 'duration': 8}
    ])
    
    task_data = {'order_id': 8, 'dish_id': dish_id}
    task_id = chef_manager.create_task(task_data)
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    if idle_chefs:
        chef = idle_chefs[0]
        
        chef_manager.assign_cooking_task(chef.id, task)
        
        task_info = chef_manager.active_tasks.get(task_id)
        if task_info:
            old_start_time = task_info['step_start_time']
            task_info['step_start_time'] = datetime.now() - timedelta(minutes=10)
            
            result = chef_manager.complete_process_step(chef.id, task_id)
            assert result is False, "超时后应该失败"
            print(f"✓ 工序衔接超时检测正确")
            
            task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
            assert task.status == 'failed', "任务状态应该是failed"


def test_fatigue_failure(db, chef_manager):
    """测试疲劳失败"""
    print("\n=== 测试疲劳失败 ===")
    
    dish_id = create_test_dish(db, [1, 2], '疲劳测试菜', [
        {'type': ProcessType.PAN_FRY.value, 'duration': 5}
    ])
    
    task_data = {'order_id': 9, 'dish_id': dish_id}
    task_id = chef_manager.create_task(task_data)
    task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
    
    idle_chefs = chef_manager.get_idle_chefs()
    if idle_chefs:
        chef = idle_chefs[0]
        chef.fatigue = 120
        db.commit()
        
        chef_manager.assign_cooking_task(chef.id, task)
        
        chef_manager.handle_fatigue_failure(chef, task)
        
        task = db.query(ChefTask).filter(ChefTask.id == task_id).first()
        assert task.status == 'failed', "任务状态应该是failed"
        print(f"✓ 疲劳失败处理正确")
        
        chef = db.query(Chef).filter(Chef.id == chef.id).first()
        assert chef.fatigue < 120, "疲劳度应该降低"
        print(f"✓ 疲劳度降低: {chef.fatigue}")


def test_auto_assign_tasks(db, chef_manager):
    """测试自动分配任务"""
    print("\n=== 测试自动分配任务 ===")
    
    dish_id = create_test_dish(db, [1, 2], '自动分配菜', [
        {'type': ProcessType.PAN_FRY.value, 'duration': 5}
    ])
    
    for i in range(3):
        task_data = {'order_id': 10 + i, 'dish_id': dish_id}
        chef_manager.create_task(task_data)
    
    chef_manager.auto_assign_tasks()
    
    assigned_tasks = db.query(ChefTask).filter(
        ChefTask.status == 'in_progress'
    ).count()
    
    print(f"✓ 自动分配了 {assigned_tasks} 个任务")


def test_get_chef_statistics(db, chef_manager):
    """测试获取厨师统计"""
    print("\n=== 测试获取厨师统计 ===")
    
    chefs = db.query(Chef).all()
    for chef in chefs:
        stats = chef_manager.get_chef_statistics(chef.id)
        print(f"厨师 {chef.name}:")
        print(f"  - 状态: {stats['status']}")
        print(f"  - 疲劳度: {stats['fatigue']}")
        print(f"  - 完成菜品: {stats['total_dishes_completed']}")
        print(f"  - 失败菜品: {stats['failed_dishes']}")
        print(f"  - 成功率: {stats['success_rate']}%")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始测试制作工序功能")
    print("=" * 60)
    
    db = setup_database()
    ingredient_ids, chef_ids = setup_test_data(db)
    chef_manager = ChefManager(db)
    
    try:
        test_add_chef(db, chef_manager)
        test_get_idle_chefs(db, chef_manager)
        
        dish_id = create_test_dish(db, ingredient_ids, '测试菜', [
            {'type': ProcessType.PAN_FRY.value, 'duration': 5}
        ])
        
        test_create_task(db, chef_manager, dish_id)
        test_process_locks(db, chef_manager)
        test_assign_cooking_task(db, chef_manager, dish_id)
        test_parallel_processes(db, chef_manager)
        test_mutually_exclusive_processes(db, chef_manager)
        test_multi_step_process(db, chef_manager)
        test_process_transition_timeout(db, chef_manager)
        test_fatigue_failure(db, chef_manager)
        test_auto_assign_tasks(db, chef_manager)
        test_get_chef_statistics(db, chef_manager)
        
        print("\n" + "=" * 60)
        print("✓ 所有测试通过！")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}")
        raise
    except Exception as e:
        print(f"\n✗ 测试出错: {e}")
        raise


if __name__ == '__main__':
    run_all_tests()