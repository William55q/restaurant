"""
餐饮模拟系统主程序入口
Main entry point for the Restaurant Simulation System
"""

from src.config.database import DatabaseConfig
from src.config.settings import RestaurantConfig, SimulationConfig
from src.engine.simulation_engine import SimulationEngine


def main():
    """主函数"""
    print("=" * 50)
    print("餐饮模拟系统 Restaurant Simulation System")
    print(f"版本: {__version__}")
    print("=" * 50)

    db_config = DatabaseConfig()
    db_config.create_tables()

    restaurant_config = RestaurantConfig()
    simulation_config = SimulationConfig()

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

    print("\n开始仿真...")
    print("-" * 50)

    try:
        engine.start(simulation_config.total_duration)

        print("-" * 50)
        print("仿真完成!")

        stats = engine.get_statistics()
        print("\n仿真统计:")
        print(f"  当前时间: {stats['current_time']}")
        print(f"\n  客人统计:")
        print(f"    总客人数: {stats['guest_stats']['total_guests']}")
        print(f"    平均满意度: {stats['guest_stats']['average_satisfaction']}")
        print(f"    投诉率: {stats['guest_stats']['complaint_rate']}%")
        print(f"\n  服务员统计:")
        print(f"    总任务数: {stats['waiter_stats']['total_tasks_completed']}")
        print(f"    失败任务数: {stats['waiter_stats']['failed_tasks']}")
        print(f"\n  厨师统计:")
        print(f"    总制作数: {stats['chef_stats']['total_dishes_completed']}")
        print(f"    失败制作数: {stats['chef_stats']['failed_dishes']}")
        print(f"\n  财务统计:")
        print(f"    日营收: ¥{stats['financial_stats']['daily_revenue']:.2f}")
        print(f"    周利润: ¥{stats['financial_stats']['weekly_profit']:.2f}")

    except KeyboardInterrupt:
        print("\n\n仿真被用户中断")
    except Exception as e:
        print(f"\n\n仿真出错: {e}")
        raise

    print("\n" + "=" * 50)


if __name__ == "__main__":
    from src import __version__
    main()
