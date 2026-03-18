"""
客人管理器
Guest manager for Restaurant Simulation System
"""

import random
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from src.models.guest import Guest, GuestOrder
from src.models.complaint import Complaint


class GuestManager:
    """客人管理器"""

    def __init__(self, db_session: Session):
        self.db = db_session

    def create_guest(self, guest_data: Dict) -> Guest:
        """创建客人"""
        guest = Guest(
            name=guest_data.get('name', f'客人{random.randint(1000, 9999)}'),
            gender=guest_data.get('gender', random.choice(['男', '女'])),
            personality_type=guest_data.get('personality_type', random.choice(['generous', 'picky'])),
            cuisine_preference=guest_data.get('cuisine_preference', random.choice(['川菜', '粤菜', '湘菜', '鲁菜'])),
            taste_preference=guest_data.get('taste_preference', random.choice(['辣', '不辣', '微辣'])),
            satisfaction=100,
            arrival_time=datetime.now(),
            departure_time=None,
            table_id=guest_data['table_id']
        )
        self.db.add(guest)
        self.db.flush()
        return guest

    def place_order(self, guest_id: int, dish_ids: List[int]) -> List[int]:
        """客人点餐"""
        guest = self.db.query(Guest).filter(Guest.id == guest_id).first()
        if not guest:
            return []

        order_ids = []
        for dish_id in dish_ids:
            order = GuestOrder(
                guest_id=guest_id,
                dish_id=dish_id,
                order_time=datetime.now(),
                status='pending'
            )
            self.db.add(order)
            self.db.flush()
            order_ids.append(order.id)

        self.db.commit()
        return order_ids

    def update_satisfaction(self, guest_id: int, delta: int) -> bool:
        """更新满意度"""
        guest = self.db.query(Guest).filter(Guest.id == guest_id).first()
        if guest:
            guest.satisfaction = max(0, min(100, guest.satisfaction + delta))
            self.db.commit()
            return True
        return False

    def check_complaint(self, guest_id: int) -> bool:
        """检查是否应该投诉"""
        guest = self.db.query(Guest).filter(Guest.id == guest_id).first()
        if guest and guest.satisfaction < 60:
            return True
        return False

    def get_guest_statistics(self) -> Dict:
        """获取客人统计"""
        total_guests = self.db.query(func.count(Guest.id)).scalar()
        avg_satisfaction = self.db.query(func.avg(Guest.satisfaction)).scalar()
        complaint_count = self.db.query(func.count(Complaint.id)).scalar()

        return {
            'total_guests': total_guests or 0,
            'average_satisfaction': round(avg_satisfaction or 0, 2),
            'complaint_count': complaint_count or 0,
            'complaint_rate': round(complaint_count / total_guests * 100, 2) if total_guests > 0 else 0
        }
