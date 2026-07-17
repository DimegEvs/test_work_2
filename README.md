# Contact Form API

REST API для формы обратной связи с email-уведомлениями, AI-анализом тональности, rate limiting и логированием.

---

## Содержание

- [Стек технологий](#стек-технологий)
- [Архитектура](#архитектура)
- [Быстрый старт (Docker)](#быстрый-старт-docker)
- [Запуск без Docker](#запуск-без-docker)
- [Настройка переменных окружения](#настройка-переменных-окружения)
- [API Endpoints](#api-endpoints)
- [AI-интеграция](#ai-интеграция)
- [Хранение данных](#хранение-данных)
- [Тестирование](#тестирование)

---

## Стек технологий

**Backend:**
- Python 3.12 + FastAPI 0.111+
- SQLAlchemy 2.0 (async) + asyncpg
- Alembic — миграции БД
- Pydantic v2 — валидация схем

**Интеграции:**
- OpenAI-compatible API (OpenRouter) — анализ тональности и генерация ответов
- aiosmtplib — асинхронная отправка email
- httpx — HTTP-клиент

**Инфраструктура:**
- PostgreSQL 16
- Docker + Docker Compose
- Uvicorn (ASGI, 4 воркера)

---

## Архитектура

```
app/
├── api/
│   ├── deps.py              # Зависимости FastAPI (rate limit)
│   └── v1/
│       ├── endpoints/       # Маршруты (contact, health, metrics)
│       └── router.py        # Роутер с prefix=/api
├── core/
│   ├── cors.py              # CORS middleware
│   ├── exception_handlers.py # Глобальные обработчики ошибок
│   ├── exceptions.py        # Базовые исключения (AppException)
│   └── logging_config.py    # Настройка RotatingFileHandler
├── db/
│   ├── base.py              # Базовый Base для моделей
│   ├── database.py          # Engine, session factory, alembic upgrade
│   └── models/              # SQLAlchemy модели
│       ├── contact_request.py
│       ├── metrics.py
│       └── request_log.py
├── handlers/
│   ├── contact_handler.py   # Оркестрация бизнес-логики
│   └── metrics_handler.py
├── integrations/
│   ├── ai_client.py         # AI-клиент (sentiment + reply + fallback)
│   └── email_client.py      # SMTP-клиент (owner + user copy)
├── schemas/                 # Pydantic-схемы (request/response)
├── services/
│   ├── base_service.py      # Generic CRUD-сервис
│   ├── contact_service.py   # CRUD для contact_requests
│   ├── log_service.py       # CRUD для request_logs
│   ├── metrics_service.py   # Счётчики метрик
│   └── rate_limiter.py      # Rate limiting (file-based, 15 min window)
├── utils/
│   └── validators.py        # Валидация телефона
└── main.py                  # Фабрика FastAPI-приложения
```

**Паттерны проектирования:**
- **Service Layer** — бизнес-логика отделена от роутов
- **Handler/Orchestrator** — `ContactHandler` координирует AI → email → БД → логи
- **Generic BaseService** — переиспользуемые CRUD-методы для всех моделей
- **Dependency Injection** — FastAPI `Depends` для БД-сессий и rate limiting
- **Graceful Fallback** — при сбое AI/SMTP обработка продолжается, предупреждения записываются в `warnings`

---

## Быстрый старт (Docker)

### 1. Настройка окружения

```bash
cp .env.example .env
```

Откройте `.env` и настройте параметры (см. [Настройка переменных окружения](#настройка-переменных-окружения)).

### 2. Запуск

```bash
# Собрать и запустить
docker compose up --build -d

# Проверить логи
docker compose logs -f app

# Остановить
docker compose down

# Остановить и удалить данные БД
docker compose down -v
```

Миграции БД применяются автоматически при старте контейнера через `entrypoint.sh` (таблицы создаются сами).

### 3. Проверка

Откройте http://localhost:8000/docs — Swagger UI с документацией API.

---

## Запуск без Docker

### 1. Требования

- Python 3.12+
- PostgreSQL 16+

### 2. Установка

```bash
# Создать виртуальное окружение
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# или
.venv\Scripts\activate           # Windows

# Установить зависимости
pip install -r requirements.txt

# Настроить окружение
cp .env.example .env
```

### 3. Настройка базы данных

```bash
# Создать базу данных
createdb contact_form

# Применить миграции Alembic
alembic upgrade head
```

### 4. Запуск

```bash
# Для разработки (с автоперезагрузкой)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Для продакшена
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

---

## Настройка переменных окружения

Все переменные в `.env` (см. `.env.example`):

| Переменная | Описание | По умолчанию |
|---|---|---|
| `SMTP_USERNAME` | Email для отправки писем | `""` |
| `SMTP_PASSWORD` | Пароль приложения Gmail | `""` |
| `OWNER_EMAIL` | Email владельца для уведомлений | `""` |
| `OPENAI_API_KEY` | API-ключ OpenRouter | `""` |
| `OPENAI_BASE_URL` | URL AI-провайдера | `https://openrouter.ai/api/v1` |
| `OPENAI_MODEL` | Модель AI | `nvidia/nemotron-3-ultra-550b-a55b:free` |
| `DATABASE_URL` | Строка подключения к PostgreSQL | `postgresql+asyncpg://postgres:postgres@localhost:5432/contact_form` |

### Настройка Gmail

1. Включите 2FA в Google-аккаунте
2. Сгенерируйте [пароль приложения](https://myaccount.google.com/apppasswords)
3. Вставьте его в `SMTP_PASSWORD`

---

## API Endpoints

### `POST /api/contact`

Отправить обращение из формы.

**Request body:**
```json
{
  "name": "Иван Иванов",
  "phone": "+7 (999) 123-45-67",
  "email": "user@example.com",
  "comment": "Здравствуйте, у меня вопрос по вашему продукту..."
}
```

**Response (200 OK):**
```json
{
  "status": "ok",
  "message": "Your request has been received",
  "sentiment": "neutral",
  "ai_reply": "Здравствуйте, Иван! Спасибо за обращение...",
  "warnings": []
}
```

**Валидация:**
- `name` — от 2 до 100 символов
- `phone` — международный формат (E.164), пример: `+79991234567`
- `email` — валидный email
- `comment` — от 10 до 2000 символов

**Статусы:**
| Код | Значение |
|---|---|
| 200 | Успешно обработано |
| 422 | Ошибка валидации |
| 429 | Превышен лимит запросов |
| 500 | Внутренняя ошибка |

### `GET /api/health`

Проверка состояния системы (AI, SMTP).

**Response:**
```json
{
  "status": "ok",
  "version": "1.0.0",
  "ai_available": true,
  "smtp_enabled": true,
  "timestamp": "2026-07-17T12:00:00+00:00"
}
```

### `GET /api/metrics`

Статистика обращений.

**Response:**
```json
{
  "counters": {
    "total_requests": 42,
    "status:200": 38,
    "status:422": 3,
    "sentiment:positive": 10,
    "sentiment:neutral": 25,
    "sentiment:negative": 3,
    "ai_available": 35,
    "ai_fallback": 7
  },
  "logs_24h": 42,
  "last_log": "2026-07-17T11:45:00+00:00"
}
```

### Автодокументация

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## AI-интеграция

### Что делает AI

1. **Анализ тональности** (`analyze_sentiment`) — определяет позитивный/негативный/нейтральный настрой комментария
2. **Генерация ответа** (`generate_reply`) — создаёт персонализированный ответ клиенту на русском языке

### Промпты

**Тональность:**
```
Проанализируй тональность следующего текста. Ответь одним словом: positive, negative или neutral.

Текст: {comment}
```

**Генерация ответа:**
```
You are a customer support assistant. Write a polite, concise reply to the following message. Keep it under 150 words.

Russian language answer
Name: {name}
Message: {comment}
```

### Fallback

Если AI недоступен (нет API-ключа, таймаут, ошибка):
- Тональность → `"unknown"`
- Ответ → дежурное: *"Здравствуйте, {name}! Спасибо за обращение. Мы получили ваше сообщение и свяжемся с вами в ближайшее время."*
- Обработка **не прерывается** — письмо отправляется, запись в БД создаётся
- Предупреждения записываются в поле `warnings`

### Провайдеры

По умолчанию используется OpenRouter (модель `nvidia/nemotron-3-ultra-550b-a55b:free`). Можно подключить любой OpenAI-совместимый провайдер через `OPENAI_BASE_URL`:

```
OPENAI_BASE_URL=https://your-provider.com/api/v1
OPENAI_API_KEY=your-key
OPENAI_MODEL=your-model
```

---

## Хранение данных

### База данных (PostgreSQL)

Три таблицы, создаются автоматически при старте (Docker) или через `alembic upgrade head` (локально):

**`contact_requests`** — обращения
| Поле | Тип | Описание |
|---|---|---|
| id | SERIAL | Первичный ключ |
| name | VARCHAR(100) | Имя |
| phone | VARCHAR(20) | Телефон |
| email | VARCHAR(255) | Email |
| comment | TEXT | Текст комментария |
| sentiment | VARCHAR(20) | Тональность |
| ai_reply | TEXT | AI-ответ |
| client_ip | VARCHAR(45) | IP клиента |
| warnings | TEXT | Предупреждения |
| created_at | TIMESTAMPTZ | Время создания |

**`request_logs`** — логи запросов (IP, метод, путь, статус, доступность AI, email)

**`metrics`** — счётчики (total_requests, status:200, sentiment:positive и т.д.)

### Логи

- Путь: `storage/logs/app.log`
- RotatingFileHandler: 5MB на файл, 5 файлов бэкапа
- Уровень: DEBUG (debug) / INFO (production)

### Rate Limiting

- Хранение: файловая система, `storage/rate_limit/`
- Формат: JSON-файлы по IP-адресу
- Лимит: 5 запросов за 60 секунд (настраивается через `RATE_LIMIT_MAX_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS`)

### Метрики

- Хранение: таблица `metrics` в PostgreSQL
- Ключи: `total_requests`, `status:200`, `sentiment:positive/negative/neutral`, `ai_available/ai_fallback`
- Статистика логов: количество за 24 часа + время последней записи

---

## Тестирование

```bash
# Запустить тесты (требует .env с TEST_DATABASE_URL)
pytest

# С подробным выводом
pytest -v

# С покрытием
pytest --cov=app --cov-report=html
```
