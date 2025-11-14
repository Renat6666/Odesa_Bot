from datetime import datetime
from db.models import Users, Language, Messages, Replies
from db.database import get_session
from sqlalchemy import select
from typing import Optional


async def get_or_create_user(user_id: int):
    async with get_session() as session:
        res = await session.execute(select(Users).where(Users.user_id == user_id))
        user = res.scalar_one_or_none()
        if not user:
            user = Users(
                user_id=user_id,
                username=None,
                language=Language.UA,
                started_at=datetime.utcnow(),
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        return user


async def save_message(user_id: int, message: str):
    """Зберігає повідомлення користувача. user_id — це Telegram user_id."""
    async with get_session() as session:
        # Знаходимо внутрішній ID користувача
        res = await session.execute(select(Users).where(Users.user_id == user_id))
        user = res.scalar_one_or_none()
        if not user:
            user = await get_or_create_user(user_id)
        msg = Messages(
            user_id=user.id,
            message=message,
            published_at=datetime.utcnow(),
        )
        session.add(msg)
        await session.commit()
        await session.refresh(msg)
        return msg.id


async def save_reply(message_id: int, reply: str):
    async with get_session() as session:
        rep = Replies(
            message_id=message_id,
            reply=reply,
            published_at=datetime.utcnow(),
        )
        session.add(rep)
        await session.commit()
        await session.refresh(rep)
        return rep.id
