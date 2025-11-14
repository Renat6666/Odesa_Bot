from typing import Dict, Any, Optional, List
from db.models import Users, RequestedApartment
from db.database import get_session
from sqlalchemy import select
from .llm_param_extractor import extract_parameters_from_conversation
from .api_request import fetch_apartments_with_filters, format_items_for_chat


class ContactHandler:
    """Клас для обробки контактів та запуску пошуку нерухомості"""
    
    @staticmethod
    async def process_contact(
        user_id: int,
        phone: str,
    ) -> Dict[str, Any]:
        try:
            print(f"[INFO] Extracting parameters from conversation for user {user_id}...")
            api_filters = await extract_parameters_from_conversation(user_id)
            
            if not api_filters:
                api_filters = {}
            
            result = await ContactHandler.fetch_apartments(api_filters, limit=3)
            
            if not result["success"]:
                return result
            
            apartment_ids = [apt["id"] for apt in result["apartments"]]
            await ContactHandler._save_to_database(user_id, phone, api_filters, apartment_ids)
            
            return result
            
        except Exception as e:
            print(f"[ERROR] Failed to process contact: {e}")
            return {
                "success": False,
                "apartments": [],
                "message": "Виникла помилка при обробці контакту. Спробуйте ще раз.",
                "error": str(e)
            }
    
    @staticmethod
    def _convert_filters_to_api_format_DEPRECATED(filters: Dict[str, Any]) -> Dict[str, Any]:
        api_filters = {}
        
        if "district" in filters and filters["district"]:
            district_data = filters["district"]
            if isinstance(district_data, dict):
                if district_data.get("district_ids"):
                    api_filters["district_id"] = district_data["district_ids"]
                if district_data.get("microarea_ids"):
                    api_filters["microarea_id"] = district_data["microarea_ids"]
            elif isinstance(district_data, list):
                api_filters["district_id"] = district_data
        
        if "price" in filters and filters["price"]:
            price_data = filters["price"]
            if isinstance(price_data, dict):
                if price_data.get("price_min"):
                    api_filters["price_min"] = price_data["price_min"]
                if price_data.get("price_max"):
                    api_filters["price_max"] = price_data["price_max"]
        
        if "rooms" in filters and filters["rooms"]:
            rooms_data = filters["rooms"]
            if isinstance(rooms_data, list):
                api_filters["rooms_in"] = rooms_data
            elif isinstance(rooms_data, int):
                api_filters["rooms_in"] = [rooms_data]
        
        if "area" in filters and filters["area"]:
            area_data = filters["area"]
            if isinstance(area_data, dict):
                if area_data.get("area_min"):
                    api_filters["area_min"] = area_data["area_min"]
                if area_data.get("area_max"):
                    api_filters["area_max"] = area_data["area_max"]
        
        if "floor" in filters and filters["floor"]:
            floor_data = filters["floor"]
            if isinstance(floor_data, dict):
                if floor_data.get("floor_min"):
                    api_filters["floor_min"] = floor_data["floor_min"]
                if floor_data.get("floor_max"):
                    api_filters["floor_max"] = floor_data["floor_max"]
        
        if "condition" in filters and filters["condition"]:
            condition_data = filters["condition"]
            if isinstance(condition_data, list):
                api_filters["condition_in"] = condition_data
            elif isinstance(condition_data, int):
                api_filters["condition_in"] = [condition_data]
        
        return api_filters
    
    @staticmethod
    async def fetch_apartments(filters: Dict[str, Any], limit: int = 3) -> Dict[str, Any]:

        try:
            response = fetch_apartments_with_filters(filters, limit=limit)
            
            if not response or response.get("status") != "success":
                return {
                    "success": False,
                    "apartments": [],
                    "messages": [],
                    "total_count": 0,
                    "message": "Не вдалося отримати результати від API."
                }
            
            items = response.get("items", [])
            total_count = response.get("count", 0)
            
            if not items:
                return {
                    "success": True,
                    "apartments": [],
                    "messages": [],
                    "total_count": 0,
                    "message": "На жаль, за вашими параметрами не знайдено квартир. Спробуймо розширити критерії пошуку?"
                }
            
            messages = format_items_for_chat(items)
            
            return {
                "success": True,
                "apartments": items,
                "messages": messages,
                "total_count": total_count,
                "message": f"Знайдено {total_count} варіантів. Ось найкращі 3:"
            }
            
        except Exception as e:
            print(f"[ERROR] Failed to fetch apartments: {e}")
            return {
                "success": False,
                "apartments": [],
                "messages": [],
                "total_count": 0,
                "message": "Виникла помилка при пошуку квартир.",
                "error": str(e)
            }
    
    @staticmethod
    async def _save_to_database(user_id: int, phone: str, filters: Dict[str, Any], apartment_ids: List[int]):
        try:
            async with get_session() as session:
                # Знаходимо користувача
                result = await session.execute(
                    select(Users).where(Users.user_id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    print(f"[WARNING] User {user_id} not found in database")
                    return
                
                user.lead = True
                
                if filters.get("price_max"):
                    user.avg_budget = float(filters["price_max"])
                elif filters.get("price_min"):
                    user.avg_budget = float(filters["price_min"])
                
                requested = RequestedApartment(
                    user_id=user.id,
                    phone=phone,
                    district_ids=filters.get("district_id", []),
                    microarea_ids=filters.get("microarea_id", []),
                    street_ids=filters.get("street_id", []),
                    condition_in=filters.get("condition_in", []),
                    rooms_in=filters.get("rooms_in", []),
                    price_min=float(filters.get("price_min", None)),
                    price_max=float(filters.get("price_max", None)),
                    area_min=float(filters.get("area_min", None)),
                    area_max=float(filters.get("area_max", None)),
                    floor_min=int(filters.get("floor_min", None)),
                    floor_max=int(filters.get("floor_max", None)),
                    floors_total_max=int(filters.get("floors_total_max", 20)),
                    lat=float(filters.get("lat", 46.4825)),  # Центр Одеси за замовчуванням
                    lon=float(filters.get("lon", 30.7233)),
                    radius_km=float(filters.get("radius_km", 10.0)),
                    ids=apartment_ids,
                )
                
                session.add(requested)
                await session.commit()
                
                print(f"[SUCCESS] Saved apartment request to database for user {user_id}")
                
        except Exception as e:
            print(f"[ERROR] Failed to save to database: {e}")
