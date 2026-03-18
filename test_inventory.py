"""
仓库库存模块测试
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.config.database import DatabaseConfig
from src.models.inventory import Ingredient, IngredientPurchase, IngredientUsage
from src.models.dish import Dish, DishIngredient
from src.managers.inventory_manager import InventoryManager


def setup_database():
    """初始化数据库"""
    db_config = DatabaseConfig()
    db_config.create_tables()
    db = db_config.get_session()
    
    db.query(IngredientUsage).delete()
    db.query(IngredientPurchase).delete()
    db.query(DishIngredient).delete()
    db.query(Dish).delete()
    db.query(Ingredient).delete()
    
    db.commit()
    db.close()
    
    return db_config


def test_add_ingredient():
    """测试添加食材"""
    print("\n=== 测试添加食材 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    ingredient_data = {
        'name': '西红柿',
        'stock': 500,
        'unit': 'g',
        'shelf_life': 5,
        'restock_cycle': 3
    }
    
    ingredient_id = inventory.add_ingredient(ingredient_data)
    assert ingredient_id > 0, "添加食材失败"
    
    ingredient = inventory.get_ingredient(ingredient_id)
    assert ingredient is not None, "获取食材失败"
    assert ingredient.name == '西红柿', "食材名称不匹配"
    assert ingredient.stock == 500, "食材库存不匹配"
    assert ingredient.unit == 'g', "食材单位不匹配"
    assert ingredient.status == 'normal', "食材状态应为normal"
    
    db.close()
    print("✓ 添加食材测试通过")


def test_update_stock():
    """测试更新库存"""
    print("\n=== 测试更新库存 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    ingredient_id = inventory.add_ingredient({
        'name': '鸡蛋',
        'stock': 100,
        'unit': '个'
    })
    
    result = inventory.update_stock(ingredient_id, 50)
    assert result is True, "更新库存失败"
    
    db.expire_all()
    
    ingredient = inventory.get_ingredient(ingredient_id)
    assert ingredient.stock == 50, "库存更新不正确"
    assert ingredient.status == 'low', "状态应为low"
    
    db.close()
    print("✓ 更新库存测试通过")


def test_restock_ingredient():
    """测试补货"""
    print("\n=== 测试补货 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    ingredient_id = inventory.add_ingredient({
        'name': '牛肉',
        'stock': 50,
        'unit': 'g'
    })
    
    result = inventory.restock_ingredient(ingredient_id, 500, 100.0)
    assert result is True, "补货失败"
    
    db.expire_all()
    
    ingredient = inventory.get_ingredient(ingredient_id)
    assert ingredient.stock == 550, "补货后库存不正确"
    assert ingredient.status == 'normal', "状态应为normal"
    
    purchases = db.query(IngredientPurchase).filter(
        IngredientPurchase.ingredient_id == ingredient_id
    ).all()
    assert len(purchases) == 1, "采购记录未创建"
    
    db.close()
    print("✓ 补货测试通过")


def test_check_restock_needed():
    """测试检查需要补货的食材"""
    print("\n=== 测试检查需要补货的食材 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    id1 = inventory.add_ingredient({'name': '食材1', 'stock': 50, 'unit': 'g'})
    id2 = inventory.add_ingredient({'name': '食材2', 'stock': 200, 'unit': 'g'})
    id3 = inventory.add_ingredient({'name': '食材3', 'stock': 10, 'unit': 'g'})
    
    inventory.update_stock(id1, 80)
    inventory.update_stock(id3, 0)
    
    db.expire_all()
    
    restock_list = inventory.check_restock_needed()
    assert id1 in restock_list or id3 in restock_list, "应该包含需要补货的食材"
    
    db.close()
    print("✓ 检查需要补货的食材测试通过")


def test_get_low_stock_alerts():
    """测试获取低库存预警"""
    print("\n=== 测试获取低库存预警 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    inventory.add_ingredient({'name': '蔬菜', 'stock': 50, 'unit': 'g'})
    inventory.add_ingredient({'name': '肉类', 'stock': 200, 'unit': 'g'})
    inventory.add_ingredient({'name': '鱼类', 'stock': 0, 'unit': 'g'})
    
    db.expire_all()
    db.close()
    
    db = db_config.get_session()
    inventory = InventoryManager(db)
    
    alerts = inventory.get_low_stock_alerts()
    assert len(alerts) >= 2, f"应该有低库存预警, 实际: {len(alerts)}, alerts: {alerts}"
    
    db.close()
    print("✓ 获取低库存预警测试通过")


def test_get_inventory_summary():
    """测试获取库存汇总"""
    print("\n=== 测试获取库存汇总 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    inventory.add_ingredient({'name': '食材A', 'stock': 200, 'unit': 'g'})
    inventory.add_ingredient({'name': '食材B', 'stock': 50, 'unit': 'g'})
    inventory.add_ingredient({'name': '食材C', 'stock': 0, 'unit': 'g'})
    
    db.expire_all()
    
    summary = inventory.get_inventory_summary()
    assert summary['total_ingredients'] == 3, "食材总数不正确"
    assert summary['total_stock'] == 250, "总库存不正确"
    assert summary['status_counts']['normal'] >= 1, "应该有normal状态"
    assert summary['low_stock_count'] >= 1, "应该有低库存"
    
    db.close()
    print("✓ 获取库存汇总测试通过")


def test_auto_restock():
    """测试自动补货"""
    print("\n=== 测试自动补货 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    id1 = inventory.add_ingredient({
        'name': '测试食材',
        'stock': 50,
        'unit': 'g',
        'restock_cycle': 3
    })
    
    db.expire_all()
    
    inventory.auto_restock()
    
    db.expire_all()
    
    ingredient = inventory.get_ingredient(id1)
    assert ingredient.stock >= 350, "自动补货后库存应增加"
    
    db.close()
    print("✓ 自动补货测试通过")


def test_consume_ingredients():
    """测试消耗食材"""
    print("\n=== 测试消耗食材 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    from src.managers.dish_manager import DishManager
    
    inventory = InventoryManager(db)
    dish_manager = DishManager(db)
    
    ing_id = inventory.add_ingredient({
        'name': '消耗测试食材',
        'stock': 500,
        'unit': 'g'
    })
    
    dish_data = {
        'name': '测试菜品',
        'price': 30.0,
        'avg_prep_time': 10,
        'ingredients': [{'ingredient_id': ing_id, 'amount': 100, 'unit': 'g'}]
    }
    dish_id = dish_manager.add_dish(dish_data)
    
    db.expire_all()
    
    result = inventory.consume_ingredients(dish_id)
    assert result is True, "消耗食材失败"
    
    db.expire_all()
    
    ingredient = inventory.get_ingredient(ing_id)
    assert ingredient.stock == 400, f"库存应为400，实际为{ingredient.stock}"
    
    usage_records = db.query(IngredientUsage).filter(
        IngredientUsage.ingredient_id == ing_id
    ).all()
    assert len(usage_records) == 1, "使用记录未创建"
    
    db.close()
    print("✓ 消耗食材测试通过")


def test_get_ingredient_usage_stats():
    """测试获取食材使用统计"""
    print("\n=== 测试获取食材使用统计 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    ing_id = inventory.add_ingredient({
        'name': '统计测试食材',
        'stock': 1000,
        'unit': 'g'
    })
    
    inventory.restock_ingredient(ing_id, 500, 50)
    
    db.expire_all()
    
    stats = inventory.get_ingredient_usage_stats(ing_id, 7)
    assert stats is not None, "获取统计失败"
    assert 'current_stock' in stats, "缺少当前库存"
    assert 'daily_usage' in stats, "缺少日均用量"
    
    db.close()
    print("✓ 获取食材使用统计测试通过")


def test_get_waste_report():
    """测试获取浪费报告"""
    print("\n=== 测试获取浪费报告 ===")
    db_config = setup_database()
    db = db_config.get_session()
    
    inventory = InventoryManager(db)
    
    from datetime import datetime, timedelta
    old_date = datetime.now() - timedelta(days=35)
    ing = Ingredient(
        name='过期测试食材',
        stock=100,
        unit='g',
        shelf_life=7,
        restock_cycle=3,
        last_restock_date=old_date,
        status='normal'
    )
    db.add(ing)
    db.commit()
    ing_id = ing.id
    
    db.expire_all()
    
    waste = inventory.get_waste_report(30)
    assert 'total_waste' in waste, "缺少总浪费量"
    assert 'waste_count' in waste, "缺少浪费数量"
    
    db.close()
    print("✓ 获取浪费报告测试通过")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始仓库库存模块测试")
    print("=" * 60)
    
    test_add_ingredient()
    test_update_stock()
    test_restock_ingredient()
    test_check_restock_needed()
    test_get_low_stock_alerts()
    test_get_inventory_summary()
    test_auto_restock()
    test_consume_ingredients()
    test_get_ingredient_usage_stats()
    test_get_waste_report()
    
    print("\n" + "=" * 60)
    print("✓ 所有测试通过!")
    print("=" * 60)


if __name__ == '__main__':
    run_all_tests()
