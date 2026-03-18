"""
餐桌管理器
Table manager for Restaurant Simulation System
"""

from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from src.models.table import Table
from src.config.settings import TableStatus


class TableManager:
    """餐桌管理器"""

    def __init__(self, db_session: Session):
        self.db = db_session

    def add_table(self, table_data: Dict) -> int:
        """添加餐桌"""
        table = Table(
            table_number=table_data['table_number'],
            x_coordinate=table_data['x'],
            y_coordinate=table_data['y'],
            capacity=table_data['capacity'],
            is_private_room=table_data.get('is_private_room', False),
            status=TableStatus.IDLE.value,
            current_guests=0
        )
        self.db.add(table)
        self.db.commit()
        return table.id

    def get_available_table(self, guest_count: int) -> Optional[Table]:
        """获取可用餐桌"""
        tables = self.db.query(Table).filter(
            Table.status == TableStatus.IDLE.value,
            Table.capacity >= guest_count
        ).order_by(Table.capacity.asc()).all()
        return tables[0] if tables else None

    def occupy_table(self, table_id: int, guest_count: int) -> bool:
        """占用餐桌"""
        table = self.db.query(Table).filter(Table.id == table_id).first()
        if table and table.status == TableStatus.IDLE.value:
            table.status = TableStatus.OCCUPIED.value
            table.current_guest_count = guest_count
            self.db.commit()
            return True
        return False

    def release_table(self, table_id: int) -> bool:
        """释放餐桌"""
        table = self.db.query(Table).filter(Table.id == table_id).first()
        if table:
            table.status = TableStatus.IDLE.value
            table.current_guest_count = 0
            table.current_guest_id = None
            self.db.commit()
            return True
        return False

    def add_dish_to_table(self, table_id: int, dish_id: int) -> bool:
        """添加菜品到餐桌"""
        import json
        table = self.db.query(Table).filter(Table.id == table_id).first()
        if table:
            current_dishes = []
            if table.pending_dishes_json:
                try:
                    current_dishes = json.loads(table.pending_dishes_json)
                except:
                    current_dishes = []
            current_dishes.append(dish_id)
            table.pending_dishes_json = json.dumps(current_dishes)
            self.db.commit()
            return True
        return False

    def mark_dish_served(self, table_id: int, dish_id: int) -> bool:
        """标记菜品已上菜"""
        import json
        table = self.db.query(Table).filter(Table.id == table_id).first()
        if table and table.pending_dishes_json:
            try:
                current_dishes = json.loads(table.pending_dishes_json)
                if dish_id in current_dishes:
                    current_dishes.remove(dish_id)
                    table.pending_dishes_json = json.dumps(current_dishes)
                    self.db.commit()
                    return True
            except:
                pass
        return False
