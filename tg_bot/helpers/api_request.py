import os
import requests
from dotenv import load_dotenv
from typing import Any, Dict, List, Optional, Tuple
import json

load_dotenv()

def api_request(
    limit: int = 3,
    offset: int = 0,
    district_id: list[int] = None,
    microarea_id: list[int] = None,
    street_id: list[int] = None,
    condition_in: list[int] = None,
    rooms_in: list[int] = None,
    price_min: int = None,
    price_max: int = None,
    area_min: int = None,
    area_max: int = None,
    floor_min: int = None,
    floor_max: int = None,
    floors_total_max: int = None,
    lat: float = None,
    lon: float = None,
    radius_km: float = None,
    
    sort: str = None,

):
    url = os.getenv("API_URL")
    key = os.getenv("API_KEY")

    payload = {"key": key}

    if limit is not None:
        payload["limit"] = limit
    if offset is not None:
        payload["offset"] = offset
    if district_id is not None:
        payload["district_id"] = district_id
    if rooms_in is not None:
        payload["rooms_in"] = rooms_in
    if price_min is not None:
        payload["price_min"] = price_min
    if price_max is not None:
        payload["price_max"] = price_max
    if sort is not None:
        payload["sort"] = sort
    if district_id is not None:
        payload["district_id"] = district_id
    if microarea_id is not None:
        payload["microarea_id"] = microarea_id
    if street_id is not None:
        payload["street_id"] = street_id
    if condition_in is not None:
        payload["condition_in"] = condition_in
    if rooms_in is not None:
        payload["rooms_in"] = rooms_in
    if price_min is not None:
        payload["price_min"] = price_min
    if price_max is not None:
        payload["price_max"] = price_max
    if area_min is not None:
        payload["area_min"] = area_min
    if area_max is not None:
        payload["area_max"] = area_max
    if floor_min is not None:
        payload["floor_min"] = floor_min
    if floor_max is not None:
        payload["floor_max"] = floor_max
    if floors_total_max is not None:
        payload["floors_total_max"] = floors_total_max
    if lat is not None:
        payload["lat"] = lat
    if lon is not None:
        payload["lon"] = lon
    if radius_km is not None:
        payload["radius_km"] = radius_km

    headers = {"Content-Type": "application/json"}

    try:
        # verify=False для самопідписаного сертифіката; можна перемкнути через ENV
        verify_ssl = os.getenv("API_VERIFY_SSL", "false").lower() == "true"
        response = requests.post(url, json=payload, headers=headers, verify=verify_ssl, timeout=20)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Помилка запиту: {e}")
        return None


def build_payload_from_filters(filters: Dict[str, Any], limit: int = 3, offset: int = 0) -> Dict[str, Any]:
    key = os.getenv("API_KEY")
    payload: Dict[str, Any] = {"key": key, "limit": limit, "offset": offset}
    allowed = {
        "district_id",
        "microarea_id",
        "street_id",
        "condition_in",
        "rooms_in",
        "price_min",
        "price_max",
        "area_min",
        "area_max",
        "floor_min",
        "floor_max",
        "floors_total_max",
        "lat",
        "lon",
        "radius_km",
        "sort",
        "ids",
    }
    for k, v in (filters or {}).items():
        if k in allowed and v is not None:
            payload[k] = v
    return payload


def fetch_apartments_with_filters(filters: Dict[str, Any], limit: int = 3, offset: int = 0) -> Optional[Dict[str, Any]]:
    """Скорочений шлях: збір payload і виклик api_request."""
    p = build_payload_from_filters(filters, limit=limit, offset=offset)
    url = os.getenv("API_URL")
    headers = {"Content-Type": "application/json"}
    verify_ssl = os.getenv("API_VERIFY_SSL", "false").lower() == "true"
    try:
        resp = requests.post(url, json=p, headers=headers, verify=verify_ssl, timeout=20)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        print(f"Помилка запиту: {e}")
        return None


def format_items_for_chat(items: List[Dict[str, Any]]) -> List[str]:
    messages: List[str] = []
    for it in items[:3]:
        title = it.get("title") or "Об'єкт нерухомості"
        price = it.get("prices", {}).get("value")
        addr = it.get("address", {})
        street = addr.get("street")
        district = addr.get("district")
        city = addr.get("city")
        area_total = it.get("area_total")
        rooms = it.get("rooms")
        condition = it.get("condition")
        desc = (it.get("description") or "").splitlines()
        short = " ".join(desc[:3])[:400]
        photos = it.get("photos")
        parts = [
            f"{title}",
            f"Місто: {city or '-'}, Район: {district or '-'}, Вулиця: {street or '-'}",
            f"Кімнат: {rooms or '-'}, Площа: {area_total or '-'} м², Стан: {condition or '-'}",
            f"Ціна: {int(price) if isinstance(price, (int, float)) else price or '-'}",
            f"Дата оновлення: {it.get('updated_at', '-')}",
        ]
        if short:
            parts.append(short)
        if photos:
            parts.append(f"Фото: {photos[0]['url']}")
        messages.append("\n".join(parts))
    return messages

# Приклад використання:
# if __name__ == "__main__":
#     result = api_request(
#         limit=3,
#         offset=0,
#         district_id=[5],
#         price_max=50000,
#         price_min=20000,
#         rooms_in=[2],
#         microarea_id=[102],
#         floor_min=1,
#         floor_max=10,

#     )
#     print(result)
