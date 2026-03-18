"""
测试菜品上架功能
Test dish management functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.database import DatabaseConfig
from src.models.dish import Dish, DishIngredient, DishProcess
from src.models.inventory import Ingredient
from src.managers.dish_manager import DishManager
from src.config.settings import ProcessType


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
        {'name': '米饭', 'unit': '克', 'stock': 10000, 'shelf_life': 1, 'restock_cycle': 200},
        {'name': '鸡蛋', 'unit': '个', 'stock': 100, 'shelf_life': 7, 'restock_cycle': 50},
    ]
    
    ingredient_ids = []
    for ing_data in ingredients:
        ingredient = Ingredient(**ing_data)
        db.add(ingredient)
        db.flush()
        ingredient_ids.append(ingredient.id)
    
    db.commit()
    return ingredient_ids


def test_add_dish(db, dish_manager, ingredient_ids):
    """测试添加菜品"""
    print("\n=== 测试添加菜品 ===")
    
    dish_data = {
        'name': '西红柿炒鸡蛋',
        'price': 28.00,
        'profit_rate': 0.6,
        'avg_prep_time': 15,
        'ingredients': [
            {'ingredient_id': ingredient_ids[2], 'amount': 500, 'unit': 'g'},
            {'ingredient_id': ingredient_ids[4], 'amount': 3, 'unit': '个'}
        ],
        'processes': [
            {'step_order': 1, 'process_type': ProcessType.BOIL.value, 'duration': 2},
            {'step_order': 2, 'process_type': ProcessType.PAN_FRY.value, 'duration': 5}
        ]
    }
    
    dish_id = dish_manager.add_dish(dish_data)
    print(f"✓ 添加菜品成功，ID: {dish_id}")
    
    dish = dish_manager.get_dish(dish_id)
    assert dish is not None, "菜品应该存在"
    assert dish.name == '西红柿炒鸡蛋', "菜品名称应该匹配"
    assert len(dish.ingredients) == 2, "应该有2个食材"
    assert len(dish.processes) == 2, "应该有2个工序"
    print(f"✓ 菜品信息验证通过")
    
    return dish_id


def test_get_available_dishes(db, dish_manager):
    """测试获取可用菜品"""
    print("\n=== 测试获取可用菜品 ===")
    
    dishes = dish_manager.get_available_dishes()
    assert len(dishes) > 0, "应该有可用菜品"
    print(f"✓ 获取到 {len(dishes)} 个可用菜品")
    
    for dish in dishes:
        print(f"  - {dish.name} (¥{dish.price}) 销量: {dish.sales_count}")


def test_update_dish_status(db, dish_manager, dish_id):
    """测试更新菜品状态"""
    print("\n=== 测试更新菜品状态 ===")
    
    result = dish_manager.update_dish_status(dish_id, 'inactive')
    assert result is True, "更新状态应该成功"
    print(f"✓ 菜品下架成功")
    
    dish = dish_manager.get_dish(dish_id)
    assert dish.status == 'inactive', "菜品状态应该是inactive"
    print(f"✓ 菜品状态验证通过: {dish.status}")
    
    result = dish_manager.update_dish_status(dish_id, 'active')
    assert result is True, "更新状态应该成功"
    print(f"✓ 菜品上架成功")


def test_check_ingredient_availability(db, dish_manager, dish_id):
    """测试检查食材可用性"""
    print("\n=== 测试检查食材可用性 ===")
    
    is_available = dish_manager.check_ingredient_availability(dish_id)
    assert is_available is True, "食材应该充足"
    print(f"✓ 食材充足")
    
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    dish_ingredient = dish.ingredients[0]
    ingredient = db.query(Ingredient).filter(Ingredient.id == dish_ingredient.ingredient_id).first()
    
    original_stock = ingredient.stock
    ingredient.stock = 0
    db.commit()
    db.expire_all()
    
    is_available = dish_manager.check_ingredient_availability(dish_id)
    assert is_available is False, "食材不足时应该返回False"
    print(f"✓ 食材不足检测正确")
    
    ingredient.stock = original_stock
    db.commit()
    db.expire_all()


def test_auto_unavailable_dishes(db, dish_manager, dish_id):
    """测试自动下架功能"""
    print("\n=== 测试自动下架功能 ===")
    
    dish = db.query(Dish).filter(Dish.id == dish_id).first()
    dish_ingredient = dish.ingredients[0]
    ingredient = db.query(Ingredient).filter(Ingredient.id == dish_ingredient.ingredient_id).first()
    
    original_stock = ingredient.stock
    ingredient.stock = 0
    db.commit()
    db.expire_all()
    
    dish_manager.auto_unavailable_dishes()
    
    dish = dish_manager.get_dish(dish_id)
    assert dish.status == 'inactive', "食材不足时应该自动下架"
    print(f"✓ 自动下架功能正常")
    
    ingredient.stock = original_stock
    db.commit()
    db.expire_all()
    dish_manager.update_dish_status(dish_id, 'active')


def test_increment_sales_count(db, dish_manager, dish_id):
    """测试增加销量"""
    print("\n=== 测试增加销量 ===")
    
    dish = dish_manager.get_dish(dish_id)
    original_sales = dish.sales_count
    
    dish_manager.increment_sales_count(dish_id)
    
    dish = dish_manager.get_dish(dish_id)
    assert dish.sales_count == original_sales + 1, "销量应该增加1"
    print(f"✓ 销量增加成功: {original_sales} -> {dish.sales_count}")


def test_get_popular_dishes(db, dish_manager):
    """测试获取热门菜品"""
    print("\n=== 测试获取热门菜品 ===")
    
    popular_dishes = dish_manager.get_available_dishes()
    print(f"✓ 获取到 {len(popular_dishes)} 个菜品，按销量排序")
    
    for i, dish in enumerate(popular_dishes[:5], 1):
        print(f"  {i}. {dish.name} - 销量: {dish.sales_count}")


def test_multiple_dishes(db, dish_manager, ingredient_ids):
    """测试添加多个菜品"""
    print("\n=== 测试添加多个菜品 ===")
    
    dishes_data = [
        {
            'name': '宫保鸡丁',
            'price': 32.00,
            'profit_rate': 0.65,
            'avg_prep_time': 12,
            'ingredients': [
                {'ingredient_id': ingredient_ids[1], 'amount': 300, 'unit': 'g'},
                {'ingredient_id': ingredient_ids[2], 'amount': 200, 'unit': 'g'}
            ],
            'processes': [
                {'step_order': 1, 'process_type': ProcessType.FRY.value, 'duration': 3},
                {'step_order': 2, 'process_type': ProcessType.PAN_FRY.value, 'duration': 8}
            ]
        },
        {
            'name': '蛋炒饭',
            'price': 18.00,
            'profit_rate': 0.7,
            'avg_prep_time': 8,
            'ingredients': [
                {'ingredient_id': ingredient_ids[3], 'amount': 300, 'unit': 'g'},
                {'ingredient_id': ingredient_ids[4], 'amount': 2, 'unit': '个'}
            ],
            'processes': [
                {'step_order': 1, 'process_type': ProcessType.PAN_FRY.value, 'duration': 6}
            ]
        },
        {
            'name': '清蒸鱼',
            'price': 58.00,
            'profit_rate': 0.55,
            'avg_prep_time': 20,
            'ingredients': [
                {'ingredient_id': ingredient_ids[2], 'amount': 100, 'unit': 'g'}
            ],
            'processes': [
                {'step_order': 1, 'process_type': ProcessType.STEAM.value, 'duration': 15}
            ]
        }
    ]
    
    for dish_data in dishes_data:
        dish_id = dish_manager.add_dish(dish_data)
        print(f"✓ 添加菜品: {dish_data['name']} (ID: {dish_id})")
    
    all_dishes = dish_manager.get_available_dishes()
    print(f"✓ 当前共有 {len(all_dishes)} 个可用菜品")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始测试菜品上架功能")
    print("=" * 60)
    
    db = setup_database()
    ingredient_ids = setup_test_data(db)
    dish_manager = DishManager(db)
    
    try:
        dish_id = test_add_dish(db, dish_manager, ingredient_ids)
        test_get_available_dishes(db, dish_manager)
        test_update_dish_status(db, dish_manager, dish_id)
        test_check_ingredient_availability(db, dish_manager, dish_id)
        test_auto_unavailable_dishes(db, dish_manager, dish_id)
        test_increment_sales_count(db, dish_manager, dish_id)
        test_get_popular_dishes(db, dish_manager)
        test_multiple_dishes(db, dish_manager, ingredient_ids)
        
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