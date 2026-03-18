<<<<<<< HEAD
# restaurant
A simulation app of restaurant.
=======
# 餐饮模拟系统
# Restaurant Simulation System

一个完整的餐厅运营仿真系统，模拟客人到店、点餐、厨房制作、服务员服务等完整流程。

## 功能特性

- 🍽️ 完整的菜品管理系统
- 👥 智能的库存管理
- 👨‍👩‍👧‍👧 客人行为仿真
- 🧑 服务员任务调度
- 👨‍🍳 厨师并行制作
- 📊 实时统计分析
- 🎯 灵活的客流配置

## 技术栈

- **Python**: 3.10+
- **数据库**: SQLite / PostgreSQL
- **仿真框架**: SimPy
- **数据处理**: NumPy, Pandas
- **路径规划**: NetworkX

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 初始化数据库

```bash
python -c "from src.config.database import DatabaseConfig; DatabaseConfig().create_tables()"
```

### 运行仿真

```bash
python src/main.py
```

## 项目结构

```
restaurant-simulation/
├── src/                    # 源代码
│   ├── config/             # 配置模块
│   ├── models/             # 数据模型
│   ├── managers/           # 业务管理器
│   ├── engine/             # 仿真引擎
│   ├── utils/              # 工具函数
│   └── main.py            # 主程序入口
├── database/               # 数据库脚本
├── tests/                  # 测试代码
├── docs/                   # 技术文档
├── requirements.txt         # 依赖列表
└── README.md              # 项目说明
```

## 模块说明

### M1 - 营业管理模块
- 菜品信息管理
- 记账子系统
- 餐桌状态管理
- 客诉监控

### M2 - 客流输入模块
- 客流函数生成
- 周期性模式配置
- 随机扰动支持

### M3 - 客人信息模块
- 客人属性管理
- 行为规则定义
- 满意度机制

### M4 - 仓库库存模块
- 食材库存追踪
- 自动补货机制
- 滞销预警

### M5 - 服务员状态模块
- 任务调度系统
- 路径规划算法
- 疲劳值管理

### M6 - 厨师状态模块
- 并行制作逻辑
- 工序约束管理
- 失败判定机制

### M7 - 平面图模块
- 空间布局管理
- 路径规划支持
- 空间查询功能

### M8 - 仿真引擎
- 时间管理系统
- 事件调度机制
- 状态管理器

## 开发指南

### 运行测试

```bash
pytest tests/ -v
```

### 代码格式化

```bash
black src/
```

### 代码检查

```bash
flake8 src/
```

### 类型检查

```bash
mypy src/
```

## 配置说明

### 餐厅配置

在 `src/config/settings.py` 中修改 `RestaurantConfig`:

```python
@dataclass
class RestaurantConfig:
    name: str = "示例餐厅"
    opening_hour: int = 10
    closing_hour: int = 22
    total_tables: int = 20
    total_waiters: int = 5
    total_chefs: int = 3
```

### 仿真配置

修改 `SimulationConfig`:

```python
@dataclass
class SimulationConfig:
    time_step: int = 1
    total_duration: int = 720
    disturbance_factor: float = 0.1
```

## 扩展功能

系统支持以下扩展功能：

- P1: 客流扰动因子
- P2: 菜单智能优化
- P3: 多厨师协作
- P4: 外卖订单模块
- P5: 营业报表生成

详细说明请参考 [开发流程和实施计划](./docs/10-开发流程和实施计划.md)

## 文档

完整的技术文档请查看 [docs](./docs/) 目录：

- [技术架构总览](./docs/01-技术架构总览.md)
- [营业管理模块实现指南](./docs/02-营业管理模块实现指南.md)
- [客流输入模块实现指南](./docs/03-客流输入模块实现指南.md)
- [客人信息模块实现指南](./docs/04-客人信息模块实现指南.md)
- [仓库库存模块实现指南](./docs/05-仓库库存模块实现指南.md)
- [服务员状态模块实现指南](./docs/06-服务员状态模块实现指南.md)
- [厨师状态模块实现指南](./docs/07-厨师状态模块实现指南.md)
- [平面图模块实现指南](./docs/08-平面图模块实现指南.md)
- [仿真引擎实现指南](./docs/09-仿真引擎实现指南.md)
- [开发流程和实施计划](./docs/10-开发流程和实施计划.md)

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

- 项目主页: https://github.com/restaurant-simulation
- 问题反馈: https://github.com/restaurant-simulation/issues
>>>>>>> 678680d (Add initial project structure with .gitignore and module documentation)
