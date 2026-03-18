"""
投诉监控器
Complaint monitor for Restaurant Simulation System
"""

from typing import List, Dict
from sqlalchemy.orm import Session
from datetime import datetime
from src.models.complaint import Complaint
from src.models.guest import Guest


class ComplaintMonitor:
    """投诉监控器"""

    def __init__(self, db_session: Session):
        self.db = db_session
        self.alerts = []

    def check_service_timeout(self, guest_id: int, current_time: datetime):
        """检查服务超时"""
        guest = self.db.query(Guest).filter(Guest.id == guest_id).first()
        if not guest:
            return

        from src.models.guest import GuestOrder
        orders = self.db.query(GuestOrder).filter(
            GuestOrder.guest_id == guest_id,
            GuestOrder.status == 'pending'
        ).all()

        for order in orders:
            wait_time = (current_time - order.order_time).total_seconds() / 60
            if wait_time > 30:
                self._trigger_alert(
                    guest_id=guest_id,
                    alert_type='dish_timeout',
                    message=f'菜品上菜超时{wait_time:.0f}分钟'
                )
                guest.satisfaction = max(0, guest.satisfaction - 20)
                self.db.commit()

    def record_complaint(self, guest_id: int, complaint_type: str, description: str) -> int:
        """记录投诉"""
        guest = self.db.query(Guest).filter(Guest.id == guest_id).first()
        if not guest:
            return 0

        complaint = Complaint(
            guest_id=guest_id,
            complaint_type=complaint_type,
            description=description,
            satisfaction_before=guest.satisfaction
        )

        guest.satisfaction = max(0, guest.satisfaction - 30)
        complaint.satisfaction_after = guest.satisfaction

        self.db.add(complaint)
        self.db.commit()
        return complaint.id

    def _trigger_alert(self, guest_id: int, alert_type: str, message: str):
        """触发告警"""
        self.alerts.append({
            'guest_id': guest_id,
            'alert_type': alert_type,
            'message': message,
            'timestamp': datetime.now()
        })

    def get_alerts(self, limit: int = 100) -> List[Dict]:
        """获取告警列表"""
        return self.alerts[-limit:]
