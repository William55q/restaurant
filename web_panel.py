"""
餐饮模拟系统 - 可视化控制面板
Restaurant Simulation System - Visual Control Panel
"""

from flask import Flask, render_template, jsonify, request
from datetime import datetime
from src.config.database import DatabaseConfig
from src.config.settings import RestaurantConfig, SimulationConfig
from src.engine.simulation_engine import SimulationEngine
from src.models.traffic import TrafficPattern
import threading
import os

app = Flask(__name__, template_folder='templates', static_folder='static')

simulation_engine = None
simulation_thread = None
is_running = False


@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')


@app.route('/api/clean_database', methods=['POST'])
def clean_database_api():
    """清理数据库API"""
    try:
        db_file = "restaurant.db"
        if os.path.exists(db_file):
            os.remove(db_file)
            return jsonify({'success': True, 'message': '数据库已清理'})
        return jsonify({'success': False, 'message': '数据库文件不存在'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'错误: {str(e)}'})


@app.route('/api/initialize', methods=['POST'])
def initialize():
    """初始化系统API"""
    try:
        data = request.json
        
        # 清理旧数据库
        db_file = "restaurant.db"
        if os.path.exists(db_file):
            os.remove(db_file)
        
        # 设置数据库
        db_config = DatabaseConfig()
        db_config.create_tables()
        
        # 设置客流模式
        traffic_config = data.get('traffic', {})
        base_guest_count = traffic_config.get('base_guest_count', 1)
        
        for day in range(7):
            for minute in range(1440):
                pattern = TrafficPattern(
                    day_of_week=day,
                    time_slot=minute,
                    guest_count=base_guest_count
                )
                db_config.get_session().add(pattern)
        db_config.get_session().commit()
        
        # 设置餐厅数据
        restaurant_config = data.get('restaurant', {})
        total_tables = restaurant_config.get('total_tables', 10)
        total_waiters = restaurant_config.get('total_waiters', 3)
        total_chefs = restaurant_config.get('total_chefs', 2)
        
        from src.models.table import Table
        from src.models.waiter import Waiter
        from src.models.chef import Chef
        from src.models.dish import Dish, DishProcess, DishIngredient
        from src.models.inventory import Ingredient
        from src.config.settings import TableStatus, WaiterStatus, ChefStatus, ProcessType
        
        # 设置餐桌
        for i in range(total_tables):
            table = Table(
                table_number=i + 1,
                x_coordinate=(i % 5) * 2.0,
                y_coordinate=(i // 5) * 2.0,
                capacity=4,
                is_private_room=False,
                status=TableStatus.IDLE.value,
                current_guest_count=0
            )
            db_config.get_session().add(table)
        
        # 设置服务员
        for i in range(total_waiters):
            waiter = Waiter(
                name=f"服务员{i+1}",
                x_coordinate=0.0,
                y_coordinate=0.0,
                fatigue=0,
                status=WaiterStatus.IDLE.value,
                total_tasks_completed=0,
                failed_tasks=0
            )
            db_config.get_session().add(waiter)
        
        # 设置厨师
        for i in range(total_chefs):
            chef = Chef(
                name=f"厨师{i+1}",
                fatigue=0,
                status=ChefStatus.IDLE.value,
                total_dishes_completed=0,
                failed_dishes=0
            )
            db_config.get_session().add(chef)
        
        # 设置食材
        ingredients = [
            {'name': '猪肉', 'unit': '克', 'stock': 5000, 'shelf_life': 7, 'restock_cycle': 100},
            {'name': '鸡肉', 'unit': '克', 'stock': 5000, 'shelf_life': 7, 'restock_cycle': 100},
            {'name': '蔬菜', 'unit': '克', 'stock': 5000, 'shelf_life': 3, 'restock_cycle': 100},
            {'name': '米饭', 'unit': '克', 'stock': 10000, 'shelf_life': 1, 'restock_cycle': 200},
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
            db_config.get_session().add(ingredient)
            db_config.get_session().flush()
            ingredient_ids.append(ingredient.id)
        
        # 设置菜品
        dishes = [
            {'name': '红烧肉', 'price': 38.0, 'avg_prep_time': 15, 'ingredients': [ingredient_ids[0], ingredient_ids[2]]},
            {'name': '宫保鸡丁', 'price': 32.0, 'avg_prep_time': 12, 'ingredients': [ingredient_ids[1], ingredient_ids[2]]},
            {'name': '蛋炒饭', 'price': 18.0, 'avg_prep_time': 8, 'ingredients': [ingredient_ids[3], ingredient_ids[2]]},
        ]
        
        for dish_data in dishes:
            dish = Dish(
                name=dish_data['name'],
                price=dish_data['price'],
                avg_prep_time=dish_data['avg_prep_time'],
                status='active'
            )
            db_config.get_session().add(dish)
            db_config.get_session().flush()
            
            process = DishProcess(
                dish_id=dish.id,
                step_order=1,
                process_type=ProcessType.FRY.value,
                duration=dish_data['avg_prep_time']
            )
            db_config.get_session().add(process)
            
            for ing_id in dish_data['ingredients']:
                dish_ingredient = DishIngredient(
                    dish_id=dish.id,
                    ingredient_id=ing_id,
                    amount=200
                )
                db_config.get_session().add(dish_ingredient)
        
        db_config.get_session().commit()
        
        return jsonify({'success': True, 'message': '系统初始化成功'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'初始化失败: {str(e)}'})


@app.route('/api/start_simulation', methods=['POST'])
def start_simulation():
    """启动仿真API"""
    global simulation_engine, simulation_thread, is_running
    
    if is_running:
        return jsonify({'success': False, 'message': '仿真已在运行中'})
    
    try:
        data = request.json
        duration = data.get('duration', 120)
        
        # 创建仿真引擎
        db_config = DatabaseConfig()
        simulation_engine = SimulationEngine({
            'db_session': db_config.get_session(),
            'restaurant_config': RestaurantConfig(),
            'simulation_config': SimulationConfig(),
            'floor_plan': None
        })
        
        # 在单独线程中运行仿真
        is_running = True
        simulation_thread = threading.Thread(target=lambda: simulation_engine.start(duration))
        simulation_thread.start()
        
        return jsonify({'success': True, 'message': '仿真已启动'})
    except Exception as e:
        is_running = False
        return jsonify({'success': False, 'message': f'启动失败: {str(e)}'})


@app.route('/api/stop_simulation', methods=['POST'])
def stop_simulation():
    """停止仿真API"""
    global simulation_engine, is_running
    
    if not is_running or not simulation_engine:
        return jsonify({'success': False, 'message': '仿真未在运行'})
    
    try:
        simulation_engine.stop()
        is_running = False
        return jsonify({'success': True, 'message': '仿真已停止'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'停止失败: {str(e)}'})


@app.route('/api/status')
def status():
    """获取仿真状态API"""
    global simulation_engine, is_running
    
    if not simulation_engine:
        return jsonify({
            'running': False,
            'message': '仿真引擎未初始化'
        })
    
    try:
        stats = simulation_engine.get_statistics()
        return jsonify({
            'running': is_running,
            'statistics': stats
        })
    except Exception as e:
        return jsonify({
            'running': False,
            'error': str(e)
        })


@app.route('/api/realtime_data')
def realtime_data():
    """获取实时数据API"""
    global simulation_engine
    
    if not simulation_engine:
        return jsonify({'error': '仿真引擎未初始化'})
    
    try:
        from src.models.guest import Guest, GuestOrder
        from src.models.table import Table
        from src.models.waiter import Waiter
        from src.models.chef import Chef
        from src.config.settings import TableStatus, WaiterStatus, ChefStatus
        
        guests = simulation_engine.modules['guest_manager'].db.query(Guest).all()
        active_guests = [g for g in guests if g.departure_time is None]
        
        tables = simulation_engine.modules['table_manager'].db.query(Table).all()
        idle_tables = [t for t in tables if t.status == TableStatus.IDLE.value]
        occupied_tables = [t for t in tables if t.status == TableStatus.OCCUPIED.value]
        
        waiters = simulation_engine.modules['waiter_manager'].db.query(Waiter).all()
        idle_waiters = [w for w in waiters if w.status == WaiterStatus.IDLE.value]
        busy_waiters = [w for w in waiters if w.status == WaiterStatus.BUSY.value]
        
        chefs = simulation_engine.modules['chef_manager'].db.query(Chef).all()
        idle_chefs = [c for c in chefs if c.status == ChefStatus.IDLE.value]
        busy_chefs = [c for c in chefs if c.status == ChefStatus.BUSY.value]
        
        orders = simulation_engine.modules['guest_manager'].db.query(GuestOrder).all()
        pending_orders = [o for o in orders if o.status == 'pending']
        cooking_orders = [o for o in orders if o.status == 'cooking']
        serving_orders = [o for o in orders if o.status == 'serving']
        served_orders = [o for o in orders if o.status == 'served']
        
        revenue = simulation_engine.modules['accounting'].get_daily_revenue(simulation_engine.current_time.date())
        
        return jsonify({
            'current_time': simulation_engine.current_time.strftime('%H:%M:%S'),
            'guests': {
                'total': len(guests),
                'active': len(active_guests),
                'average_satisfaction': sum(g.satisfaction for g in active_guests) / len(active_guests) if active_guests else 100
            },
            'tables': {
                'total': len(tables),
                'idle': len(idle_tables),
                'occupied': len(occupied_tables)
            },
            'waiters': {
                'total': len(waiters),
                'idle': len(idle_waiters),
                'busy': len(busy_waiters),
                'average_fatigue': sum(w.fatigue for w in busy_waiters) / len(busy_waiters) if busy_waiters else 0
            },
            'chefs': {
                'total': len(chefs),
                'idle': len(idle_chefs),
                'busy': len(busy_chefs)
            },
            'orders': {
                'total': len(orders),
                'pending': len(pending_orders),
                'cooking': len(cooking_orders),
                'serving': len(serving_orders),
                'served': len(served_orders)
            },
            'revenue': revenue
        })
    except Exception as e:
        return jsonify({'error': str(e)})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
