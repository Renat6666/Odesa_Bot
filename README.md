# 🤖 AI Realtor Telegram Bot

Штучний інтелект-ріелтор для підбору квартир в Одесі. Бот спілкується природною мовою, збирає вподобання користувача та підбирає найкращі варіанти квартир для покупки.

## 🎯 Основні можливості

- 💬 **Природне спілкування** - бот веде діалог як справжній ріелтор
- 🧠 **LLM-powered** - використовує Ollama (llama3.1) для розуміння природної мови
- 🏠 **Підбір квартир** - інтеграція з API нерухомості
- 💰 **Робота з цінами в доларах** - автоматична конвертація гривень
- 📊 **Динамічний контент** - питання та тексти з Google Sheets
- 🗄️ **PostgreSQL** - збереження історії діалогів та заявок

## 📋 Вимоги

- Docker та Docker Compose
- Python 3.12+ (для локального запуску)
- Telegram Bot Token
- API ключ для сервісу нерухомості
- (Опціонально) NVIDIA GPU для прискорення Ollama

## ⚙️ Налаштування

### 1. Клонуйте репозиторій

```bash
git clone <repository-url>
cd tg_bot
```

### 2. Створіть файл `.env`

Скопіюйте `.env.example` та заповніть необхідні змінні:

**Обов'язкові змінні:**

```env
# PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=postgres

# Telegram Bot
TELEGRAM_BOT_TOKEN=your_telegram_bot_token

# Ollama LLM
OLLAMA_URL=http://localhost:11434/api/chat
OLLAMA_MODEL=llama3.1

# API нерухомості
API_URL=https://bots2.tira.com.ua:8443/api/get_apartments
API_KEY=your_api_key

# Google Sheets (для динамічного контенту)
INSTRUCTIONS_QUESTIONS_SPREADSHEET=your_spreadsheet_url
INSTRUCTIONS_WELCOME_SPREADSHEET=your_spreadsheet_url
# ... інші Google Sheets посилання
```

### 3. Завантажте модель Ollama

Після запуску контейнерів, завантажте LLM модель:

```bash
docker exec -it ollama ollama pull llama3.1
```

## 🚀 Запуск

### Запуск через Docker Compose (рекомендовано)

```bash
# Запустити всі сервіси (Postgres, Ollama, TG Bot)
docker compose up -d

# Переглянути логи
docker compose logs -f

# Переглянути логи тільки бота
docker compose logs -f tg_bot

# Зупинити всі сервіси
docker compose down

# Перезапустити тільки бота
docker compose restart tg_bot
```

## 🔄 Як працює бот

1. **Вітання** - бот привітається та представиться
2. **Збір параметрів** - задає 6 ключових питань:
   - Район/мікрорайон
   - Бюджет (в доларах)
   - Кількість кімнат
   - Площа
   - Поверх
   - Стан житла
3. **Запит контакту** - після 6 питань показує кнопку "📞 Поділитись контактом"
4. **Підбір квартир** - LLM аналізує діалог, витягує параметри, викликає API
5. **Відправка результатів** - показує 3 найкращих варіанти
6. **Збереження** - записує заявку в БД

## 🧠 LLM Extraction

Бот використовує **повністю LLM-орієнтований підхід**:
- LLM веде природний діалог
- Після контакту LLM аналізує весь діалог
- Витягує параметри у форматі JSON
- JSON валідується та очищається
- Параметри передаються в API

## 📊 База даних

**Таблиці:**
- `users` - користувачі
- `messages` - повідомлення від користувачів
- `replies` - відповіді бота
- `requested_apartments` - заявки на квартири
