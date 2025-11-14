from enum import Enum
from typing import Dict, Any, Optional
from db.models import Users
from db.database import get_session
from sqlalchemy import select
import json


class DialogState(str, Enum):
    GREETING = "greeting"
    COLLECTING_FILTERS = "collecting_filters"
    WAITING_FOR_CONTACT = "waiting_for_contact"
    SHOWING_APARTMENTS = "showing_apartments"
    DONE = "done"


class FilterType(str, Enum):
    DISTRICT = "district"
    PRICE = "price"
    ROOMS = "rooms"
    AREA = "area"
    FLOOR = "floor"
    CONDITION = "condition"


class StateManager:
    
    REQUIRED_FILTERS = [
        FilterType.DISTRICT,
        FilterType.PRICE,
        FilterType.ROOMS,
        FilterType.AREA,
        FilterType.FLOOR,
        FilterType.CONDITION,
    ]
    
    @staticmethod
    async def get_user_state(user_id: int) -> DialogState:
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if not user:
                return DialogState.GREETING
            
            # Перевіряємо чи є збережений стан
            state_data = await StateManager.get_state_data(user_id)
            return DialogState(state_data.get("current_state", DialogState.GREETING))
    
    @staticmethod
    async def set_user_state(user_id: int, state: DialogState):
        state_data = await StateManager.get_state_data(user_id)
        state_data["current_state"] = state.value
        await StateManager.save_state_data(user_id, state_data)
    
    @staticmethod
    async def get_state_data(user_id: int) -> Dict[str, Any]:
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if not user or not user.reason_decline:
                return {
                    "current_state": DialogState.GREETING.value,
                    "filters": {},
                    "contact": None,
                }
            
            try:
                return json.loads(user.reason_decline)
            except (json.JSONDecodeError, TypeError):
                return {
                    "current_state": DialogState.GREETING.value,
                    "filters": {},
                    "contact": None,
                }
    
    @staticmethod
    async def save_state_data(user_id: int, state_data: Dict[str, Any]):
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if user:
                user.reason_decline = json.dumps(state_data, ensure_ascii=False)
                await session.commit()
    
    @staticmethod
    async def get_collected_filters(user_id: int) -> Dict[str, Any]:
        state_data = await StateManager.get_state_data(user_id)
        return state_data.get("filters", {})
    
    @staticmethod
    async def update_filter(user_id: int, filter_type: FilterType, value: Any):
        state_data = await StateManager.get_state_data(user_id)
        if "filters" not in state_data:
            state_data["filters"] = {}
        state_data["filters"][filter_type.value] = value
        await StateManager.save_state_data(user_id, state_data)
    
    @staticmethod
    async def get_missing_filters(user_id: int) -> list[FilterType]:
        filters = await StateManager.get_collected_filters(user_id)
        missing = []
        for filter_type in StateManager.REQUIRED_FILTERS:
            if filter_type.value not in filters or filters[filter_type.value] is None:
                missing.append(filter_type)
        return missing
    
    @staticmethod
    async def are_all_filters_collected(user_id: int) -> bool:
        missing = await StateManager.get_missing_filters(user_id)
        return len(missing) == 0
    
    @staticmethod
    async def get_progress_percentage(user_id: int) -> float:
        filters = await StateManager.get_collected_filters(user_id)
        collected = sum(1 for f in StateManager.REQUIRED_FILTERS if f.value in filters and filters[f.value] is not None)
        total = len(StateManager.REQUIRED_FILTERS)
        return (collected / total) * 100 if total > 0 else 0
    
    @staticmethod
    async def save_contact(user_id: int, phone: str, first_name: str, last_name: Optional[str] = None):
        state_data = await StateManager.get_state_data(user_id)
        state_data["contact"] = {
            "phone": phone,
            "first_name": first_name,
            "last_name": last_name,
        }
        await StateManager.save_state_data(user_id, state_data)
        
        async with get_session() as session:
            result = await session.execute(
                select(Users).where(Users.user_id == user_id)
            )
            user = result.scalar_one_or_none()
            if user:
                full_name = f"{first_name} {last_name}".strip() if last_name else first_name
                user.username = full_name
                await session.commit()
    
    @staticmethod
    async def get_contact(user_id: int) -> Optional[Dict[str, str]]:
        state_data = await StateManager.get_state_data(user_id)
        return state_data.get("contact")
    
    @staticmethod
    async def reset_state(user_id: int):
        await StateManager.save_state_data(user_id, {
            "current_state": DialogState.GREETING.value,
            "filters": {},
            "contact": await StateManager.get_contact(user_id),
        })
    
    @staticmethod
    def get_filter_description(filter_type: FilterType) -> str:
        """Отримати опис фільтра українською"""
        descriptions = {
            FilterType.DISTRICT: "район/мікрорайон",
            FilterType.PRICE: "бюджет/ціна",
            FilterType.ROOMS: "кількість кімнат",
            FilterType.AREA: "площа квартири",
            FilterType.FLOOR: "поверх",
            FilterType.CONDITION: "стан житла (ремонт)",
        }
        return descriptions.get(filter_type, filter_type.value)
