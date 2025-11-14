import aiohttp
import os
import traceback
from dotenv import load_dotenv
from .context import get_context
from .get_currency_rate import get_currency_rate
import json

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")

CURRENCY_RATE = get_currency_rate()

EXTRACTION_PROMPT = """
Ти — аналітик діалогів. Проаналізуй розмову та витягни параметри для ПОКУПКИ квартири.

⚠️ ВАЖЛИВО: Ціни ОБОВ'ЯЗКОВО В ДОЛАРАХ! API працює з покупкою квартир, ціни в USD.

ТВОЄ ЗАВДАННЯ:
Витягни з діалогу всі згадані параметри та поверни їх у форматі JSON.

ПАРАМЕТРИ:
1. district_id (масив чисел) - ID районів: 5=Київський, 6=Малиновський, 8=Приморський(Центр), 11=Суворовський
2. microarea_id (масив чисел) - ID мікрорайонів
3. rooms_in (масив чисел) - кількість кімнат: [1], [2], [3], [4] або [1,2]
4. price_min (число) - мінімальна ціна В ДОЛАРАХ (USD)
5. price_max (число) - максимальна ціна В ДОЛАРАХ (USD)
6. area_min (число) - мінімальна площа в м²
7. area_max (число) - максимальна площа в м²
8. floor_min (число) - мінімальний поверх
9. floor_max (число) - максимальний поверх
10. condition_in (масив чисел) - стан житла: 6=під відділку, 7=житлова, 8=євроремонт, 9=від будівельників

id мікрорайонів:  
89: Бугаевка  
90: Дзержинского пос  
91: Застава  
92: Ленпоселок  
93: Мельницы  
94: Молдаванка  
95: Сахарный пос  
96: Слободка  
97: Фонтан  
98: Черемушки  
99: Аркадия  
102: Центр  
103: Шевченко-Французский  
104: Большевик  
105: Котовского пос  
106: Кривая Балка  
107: Куяльник  
108: Лузановка  
109: Нефтяников пос  
110: Пересыпь  
112: Шевченко  
113: Вузовский  
114: Дача Ковалевского  
115: Дружный ж/м  
116: Таирова  
118: Царское село  
119: Червоный хутор  
121: Черноморка  
122: Чубаевка

ПРАВИЛА:
- Якщо параметр не згадувався - НЕ включай його в JSON
- Якщо користувач сказав "без різниці", "не важливо" - НЕ включай цей параметр
- Якщо сказав "від X до Y" - вкажи min та max
- Якщо сказав "до X" - вкажи тільки max
- Якщо сказав конкретне число площі (наприклад "40 м²") - зроби діапазон ±10 (area_min=30, area_max=50)

💵 ЦІНИ В ДОЛАРАХ:
- Курс: {CURRENCY_RATE}
- Якщо в діалозі ціна вказана в гривнях - ОБОВ'ЯЗКОВО переведи в долари

ПРИКЛАД ВІДПОВІДІ:
{
  "rooms_in": [1],
  "price_max": 50000,
  "area_min": 30,
  "area_max": 50,
  "microarea_id": [102]
}


ТЕПЕР ПРОАНАЛІЗУЙ ДІАЛОГ І ПОВЕРНИ ТІЛЬКИ JSON (БЕЗ ДОДАТКОВОГО ТЕКСТУ):
"""


async def extract_parameters_from_conversation(user_id: int) -> dict:
    try:
        # Отримуємо весь діалог
        context = await get_context(user_id)
        conversation = context.get("conversation", [])
        
        if not conversation:
            print(f"[ERROR] No conversation found for user {user_id}")
            return {}
        
        # Форматуємо діалог для LLM
        dialog_text = "\n".join([
            f"{msg['role'].upper()}: {msg['content']}" 
            for msg in conversation
        ])
        
        # Запитуємо LLM витягти параметри
        async with aiohttp.ClientSession() as session:
            payload = {
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": EXTRACTION_PROMPT},
                    {"role": "user", "content": dialog_text}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Низька температура для точності
                    "num_ctx": 4096,
                    "num_predict": 512,
                }
            }
            
            async with session.post(
                OLLAMA_URL,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60),
            ) as response:
                if response.status != 200:
                    body = await response.text()
                    print(f"[ERROR] Ollama extraction failed: {response.status}")
                    print(f"[ERROR] Response body: {body}")
                    return {}
                
                data = await response.json(content_type=None)
                llm_response = data.get("message", {}).get("content", "")
                
                print(f"[DEBUG] LLM raw response: {llm_response[:500]}...")  # Перші 500 символів
                
                # Парсимо JSON з відповіді LLM
                try:
                    # Витягуємо JSON з тексту (може бути обгорнутий у ```json```)
                    if "```json" in llm_response:
                        json_str = llm_response.split("```json")[1].split("```")[0].strip()
                    elif "```" in llm_response:
                        json_str = llm_response.split("```")[1].split("```")[0].strip()
                    else:
                        json_str = llm_response.strip()
                    
                    # Видаляємо коментарі // з JSON (LLM іноді їх додає)
                    import re
                    json_str_clean = re.sub(r'//.*?\n', '\n', json_str)  # Видаляємо // коментарі
                    
                    print(f"[DEBUG] Attempting to parse JSON: {json_str_clean[:200]}...")  # Перші 200 символів
                    parameters = json.loads(json_str_clean)
                    
                    # Видаляємо null значення та порожні масиви
                    cleaned_params = {
                        k: v for k, v in parameters.items() 
                        if v is not None and v != [] and v != ""
                    }
                    
                    print(f"[SUCCESS] Extracted parameters (cleaned): {cleaned_params}")
                    return cleaned_params
                    
                except json.JSONDecodeError as e:
                    print(f"[ERROR] Failed to parse JSON from LLM: {e}")
                    print(f"[ERROR] Full LLM response was: {llm_response}")
                    return {}
    
    except Exception as e:
        print(f"[ERROR] extract_parameters_from_conversation failed: {e}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        return {}


if __name__ == "__main__":
    import asyncio
    print(asyncio.run(extract_parameters_from_conversation(6628418858)))
