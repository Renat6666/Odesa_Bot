import asyncio
import os
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import CommandStart
from dotenv import load_dotenv
from aiogram import types

from tg_bot.helpers.users import get_or_create_user, save_message, save_reply
from tg_bot.helpers.ai_agent import generate_ai_reply
from tg_bot.helpers.conversation_tracker import ConversationTracker
from tg_bot.helpers.contact_handler import ContactHandler
from tg_bot.keyboards import get_contact_keyboard, remove_keyboard


load_dotenv()


async def start_command(message: Message):
    await get_or_create_user(message.from_user.id)
    
    # Скидаємо лічильник для нової сесії
    await ConversationTracker.reset_message_count(message.from_user.id)
    
    msg_id = await save_message(message.from_user.id, "")
    await message.answer("Вітаю вас у світі нерухомості без стресу! Я — ШІ-РІЕЛТОР.")
    await message.answer("Як до вас можна звертатися?")
    await save_reply(msg_id, "Вітаю вас у світі нерухомості без стресу! Я — ШІ-РІЕЛТОР.")
    await save_reply(msg_id, "Як до вас можна звертатися?")



async def handle_message(message: Message):
    await get_or_create_user(message.from_user.id)
    msg_id = await save_message(message.from_user.id, message.text or "")
    
    try:
        await message.bot.send_chat_action(message.chat.id, types.ChatAction.TYPING)
    except Exception:
        pass
    
    try:
        # Генеруємо відповідь через AI
        reply_text = await generate_ai_reply(message.from_user.id, message.text or "")
        await message.answer(reply_text)
        await save_reply(msg_id, reply_text)
        
        # Перевіряємо, чи потрібно показати кнопку контакту (після 6 повідомлень)
        should_show = await ConversationTracker.should_show_contact_button(message.from_user.id)
        
        # Якщо 6 питань задано - показуємо кнопку
        if should_show:
            print(f"[INFO] Showing contact button for user {message.from_user.id}")
            await message.answer(
                "Натисніть кнопку нижче, щоб я міг підібрати для вас найкращі варіанти 👇",
                reply_markup=get_contact_keyboard()
            )
    
    except Exception as e:
        reply_text = (
            "Вибачте, наразі не вдається отримати відповідь від ШІ. "
            "Спробуйте ще раз або трохи пізніше."
        )
        print(f"LLM error: {e}")
        await message.answer(reply_text)
        await save_reply(msg_id, reply_text)


async def handle_contact(message: Message):
    """Обробка отриманого контакту від користувача"""
    if not message.contact:
        return
    
    contact = message.contact
    user_id = message.from_user.id
    
    # Перевіряємо, чи користувач поділився своїм контактом
    if contact.user_id != user_id:
        await message.answer(
            "Будь ласка, поділіться саме вашим контактом, натиснувши кнопку нижче.",
            reply_markup=get_contact_keyboard()
        )
        return
    
    # Видаляємо клавіатуру
    await message.answer(
        "Дякую! Обробляю ваш запит... ⏳",
        reply_markup=remove_keyboard()
    )
    
    try:
        await message.bot.send_chat_action(message.chat.id, types.ChatAction.TYPING)
    except Exception:
        pass
    
    # Обробляємо контакт
    result = await ContactHandler.process_contact(
        user_id=user_id,
        phone=contact.phone_number,
    )
    
    if not result["success"]:
        await message.answer(
            result.get("message", "Виникла помилка при обробці вашого запиту.")
        )
        return
    
    # Відправляємо результати
    apartments = result.get("apartments", [])
    messages_list = result.get("messages", [])
    total_count = result.get("total_count", 0)
    
    if not apartments:
        await message.answer(
            "На жаль, за вашими параметрами не знайдено квартир. "
            "Спробуймо розширити критерії пошуку?"
        )
        return
    
    # Відправляємо вступне повідомлення
    await message.answer(
        f"🎉 Чудово! Знайдено {total_count} варіантів.\n"
        f"Ось найкращі 3 квартири для вас:"
    )
    
    # Відправляємо кожну квартиру окремим повідомленням
    for idx, apt_message in enumerate(messages_list, 1):
        await message.answer(f"━━━ Варіант {idx} ━━━\n\n{apt_message}")
        await asyncio.sleep(0.5)  # Невелика затримка між повідомленнями
    
    # Пропонуємо більше варіантів
    if total_count > 3:
        remaining = total_count - 3
        await message.answer(
            f"\n💬 У мене є ще {remaining} варіантів за вашими параметрами!\n\n"
            f"Якщо хочете побачити більше об'єктів або змінити параметри пошуку - просто напишіть мені."
        )
    else:
        await message.answer(
            "\n💬 Це всі доступні варіанти за вашими параметрами.\n\n"
            "Якщо хочете змінити критерії пошуку - просто напишіть мені!"
        )
    
    # Скидаємо лічильник для нового діалогу
    await ConversationTracker.reset_message_count(user_id)


async def main():
    bot = Bot(token=os.getenv("TELEGRAM_BOT_TOKEN"))
    dp = Dispatcher()
    
    # Реєструємо обробники
    dp.message.register(start_command, CommandStart())
    dp.message.register(handle_contact, lambda msg: msg.contact is not None)  # Обробка контакту
    dp.message.register(handle_message)  # Обробка текстових повідомлень
    
    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except Exception:
        pass
    
    print("🤖 Bot started. Polling updates...")
    print("📊 State management: ENABLED")
    print("🔍 Filter extraction: ENABLED")
    print("📞 Contact handling: ENABLED")
    print("🏠 API integration: ENABLED")
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())