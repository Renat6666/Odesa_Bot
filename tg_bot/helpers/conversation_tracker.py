from db.models import Users
from db.database import get_session
from sqlalchemy import select
import json


class ConversationTracker:
    
    @staticmethod
    async def get_message_count(user_id: int) -> int:
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user or not user.reason_decline:
                return 0
            
            try:
                data = json.loads(user.reason_decline)
                return data.get("message_count", 0)
            except:
                return 0
    
    @staticmethod
    async def increment_message_count(user_id: int):
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                return
            
            try:
                data = json.loads(user.reason_decline) if user.reason_decline else {}
            except:
                data = {}
            
            data["message_count"] = data.get("message_count", 0) + 1
            user.reason_decline = json.dumps(data, ensure_ascii=False)
            
            await session.commit()
    
    @staticmethod
    async def reset_message_count(user_id: int):
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                return
            
            user.reason_decline = json.dumps({"message_count": 0}, ensure_ascii=False)
            await session.commit()
    
    @staticmethod
    async def should_show_contact_button(user_id: int) -> bool:
        count = await ConversationTracker.get_message_count(user_id)
        return count >= 6
