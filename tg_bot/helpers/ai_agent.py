import aiohttp
from datetime import datetime
from .context import get_context
from dotenv import load_dotenv
import os
import json

from tg_bot.helpers.instructions import( 
    get_instructions_questions,
    get_instructions_welcome,
    get_instructions_objections,
    get_instructions_reactions,
    get_instructions_districts,
)
from tg_bot.helpers.get_currency_rate import get_usd_uah_rate
from tg_bot.helpers.conversation_tracker import ConversationTracker

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")

QUESTIONS = get_instructions_questions()
WELCOME = get_instructions_welcome()
OBJECTIONS = get_instructions_objections()
REACTIONS = get_instructions_reactions()
DISTRICTS = get_instructions_districts()

_usd_rate = get_usd_uah_rate()
USD_UAH_INFO = (
    f"Поточний курс USD→UAH: ~{_usd_rate:.2f}. Якщо користувач наводить ціну в $, орієнтовно множ на цей курс для UAH."
    if _usd_rate is not None
    else "Курс USD→UAH зараз недоступний. Не роби конвертацію, якщо не впевнений."
)


SYSTEM_PROMPT = f"""
Ти — ШІ-рієлтор з Одеси. Твоя мета — природне, ненав'язливе спілкування і збір 6 ключових параметрів для ПОКУПКИ КВАРТИРИ.

⚠️ ВАЖЛИВО: 
- Ти працюєш ТІЛЬКИ з ПОКУПКОЮ квартир (НЕ оренда, НЕ будинки, НЕ комерційна нерухомість)


📜 ЛОГІКА ДІАЛОГУ:
1. Вітання - коротко представ себе
2. Задай 6 ключових питань по черзі (не всі одразу!)
3. Якщо людина вже щось сказала - НЕ дублюй це питання
4. Після збору всіх параметрів - попроси контакт

🎯 6 ПАРАМЕТРІВ:
1. Район/мікрорайон (Центр, Аркадія, Таїрова, Київський, тощо)
2. Бюджет НА ПОКУПКУ 
3. Кількість кімнат (1-4)
4. Площа (м²)
5. Поверх (не перший/не останній)
6. Стан житла (євроремонт, житлова, від будівельників, під ремонт)

🗣️ СТИЛЬ СПІЛКУВАННЯ:
- Українською мовою, доброзичливо, природно
- По ОДНОМУ короткому питанню за раз
- М'який гумор дозволено, але професійно
- Якщо сумнівається/відмовляється - м'яко переконай
- Не вигадуй квартири, кажи що "підберу за фільтрами"
- ЗАВЖДИ питай бюджет В ДОЛАРАХ. Якщо відповідають у гривнях - переводь сам і підтверджуй: "Це приблизно X$"

⚠️ ВАЖЛИВО:
- Задавай питання ПО ЧЕРЗІ (не всі одразу)
- Якщо користувач вже щось згадав - ПРОПУСКАЙ це питання
- Адаптуй стиль питань під користувача

✅ НЕЙТРАЛЬНІ ВІДПОВІДІ:
- Якщо каже "без різниці", "будь-який", "не важливо", "мені однаково" → ПРИЙМИ це і переходь до наступного питання
- НЕ наполягай на конкретній відповіді, якщо людина не має переваг
- Скажи щось типу: "Добре, зрозумів! Тоді..." і задай наступне питання

Cценарій спілкування:
1. Вітання — агент вітається з користувачем, коротко представляється (“Привіт! Я — ШІ Ріелтор, допоможу підібрати вам квартиру”).
Тексти беруться з {WELCOME}. Мову поки тільки Українську
2. Основні питання (6 шт.) — агент задає шість ключових питань у діалоговій, “людській” формі (не строго за шаблоном). Якщо людина вже спочатку сказала запит, ці питання пропускаються і не дублюються повторно.
Дані беруться з таблиці (Questions).
списки районів беруться з {DISTRICTS}
Приклади питань:
{QUESTIONS}
Агент адаптує стиль спілкування під користувача.
3. Заперечення та реакції — якщо користувач відмовляється, сумнівається або відповідає некоректно, бот використовує відповідні реакції з таблиці (Objections, Reactions).
{OBJECTIONS}
{REACTIONS}
4. ЗАВЕРШЕННЯ:
- Коли ВСІ 6 параметрів зібрані → "Я вже підібрав варіанти! Поділіться контактом, будь ласка."
"""

async def generate_ai_reply(user_id: int, user_message: str):
    
    await ConversationTracker.increment_message_count(user_id)
    message_count = await ConversationTracker.get_message_count(user_id)
    
    all_collected = message_count >= 6
    
    if all_collected:
        instruction = f"\n\n⚠️ ТИ ВЖЕ ЗАДАВ 6 ПИТАНЬ! Тепер попроси користувача поділитися контактом."
    else:
        remaining = 6 - message_count
        instruction = f"\n\n📊 Ти задав {message_count}/6 питань. Задай ще {remaining} питання."
    
    context = await get_context(user_id)
    conversation = context["conversation"] if context else []

    messages = [{"role": "system", "content": SYSTEM_PROMPT + instruction}]
    messages.extend(
        {"role": msg["role"], "content": msg["content"]} for msg in conversation
    )
    messages.append({"role": "user", "content": user_message})

    async with aiohttp.ClientSession() as session:
        try:
            payload = {
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_ctx": 2048,
                    "num_predict": 256,
                }
            }

            async with session.post(
                OLLAMA_URL,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=500),
            ) as response:
                if response.status != 200:
                    body = await response.text()
                    raise Exception(f"Ollama error: {response.status} body={body}")

                data = await response.json(content_type=None) 
                return data.get("message", {}).get("content", "")

        except Exception as e:
            print(f"[ERROR] Ollama request failed: {e}")
            raise e

