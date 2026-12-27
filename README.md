# LMS API - Сервис управления обучением

## Описание
Учебный проект — бэкенд-сервер (API) для LMS-системы (Learning Management System), разработанный на Django REST Framework. Позволяет управлять курсами, уроками и платежами.

## Технологии
- Python 3.14
- Django 6.1.4
- Django REST Framework 3.18.3
- djangorestframework-simplejwt (JWT-авторизация)
- PostgreSQL (база данных)
- Pillow (работа с изображениями)
- python-dotenv (работа с переменными окружения)
- django-filter (фильтрация)
- coverage (тестирование)
- pytest, pytest-django (запуск тестов), coverage (покрытие)

## Установка и запуск

1. Клонируйте репозиторий.
2. Установите зависимости: `poetry install`.
3. Создайте файл `.env` в корне проекта (по примеру `.env.example`) и укажите данные для подключения к PostgreSQL и Redis.
4. Создайте базу данных `lms_db` в PostgreSQL (если её нет).
5. Примените миграции: `poetry run python manage.py migrate`.
6. Загрузите фикстуры (группа «Модераторы»): `poetry run python manage.py loaddata lms/fixtures/groups.json`.
7. Запустите Redis (если не запущен).
8. Запустите сервер: `poetry run python manage.py runserver`.
9. Запустите воркер Celery: `poetry run celery -A config worker -l info -P eventlet`.
10. Запустите планировщик Celery Beat: `poetry run celery -A config beat -l info`.

## Запуск через Docker Compose

Для запуска всех частей проекта (Django, PostgreSQL, Redis, Celery worker, Celery Beat) одной командой:

1. Убедитесь, что Docker Desktop запущен.
2. Создайте файл `.env` в корне проекта на основе `.env.example`:
   ```
   cp .env.example .env
   ```

## Асинхронные и периодические задачи (Celery)

- **Рассылка подписчикам** — при обновлении курса всем пользователям, подписанным на него, отправляется письмо. Отправка уходит в Celery через сигнал `post_save`, повторно (на 4-часовом интервале) курс уведомлением не задевается.
- **Деактивация неактивных пользователей** — периодическая задача Celery Beat: каждый день в 03:00 пользователи, не входившие в систему более 30 дней, деактивируются (`is_active = False`).

## Структура проекта
- `lms/` — приложение для курсов и уроков (модели, сериализаторы, ViewSet и Generic-классы, валидаторы, пагинация).
- `users/` — приложение для пользователей и платежей (кастомная модель User, модель Payment).
- `config/` — настройки проекта.

## Эндпоинты API

| Метод | URL | Описание | Доступ |
|-------|-----|----------|--------|
| POST | `/api/register/` | Регистрация пользователя | AllowAny |
| POST | `/api/token/` | Получение JWT-токенов | AllowAny |
| POST | `/api/token/refresh/` | Обновление access-токена | AllowAny |
| GET | `/api/courses/` | Список курсов (пагинация) | IsAuthenticated |
| POST | `/api/courses/` | Создание курса | IsAuthenticated, не модератор |
| GET | `/api/courses/{id}/` | Детали курса (с `is_subscribed`) | IsAuthenticated |
| PUT/PATCH | `/api/courses/{id}/` | Обновление курса | Владелец или модератор |
| DELETE | `/api/courses/{id}/` | Удаление курса | Владелец, не модератор |
| GET | `/api/lessons/` | Список уроков (пагинация) | IsAuthenticated |
| POST | `/api/lessons/` | Создание урока | IsAuthenticated, не модератор |
| GET | `/api/lessons/{id}/` | Детали урока | Владелец или модератор |
| PUT/PATCH | `/api/lessons/{id}/` | Обновление урока | Владелец или модератор |
| DELETE | `/api/lessons/{id}/` | Удаление урока | Владелец, не модератор |
| POST | `/api/subscribe/` | Подписка/отписка от курса | IsAuthenticated |
| GET | `/api/payments/` | Список платежей (с фильтрацией) | IsAuthenticated |
| GET | `/api/users/{id}/` | Профиль пользователя | Владелец или админ |

## Валидация
- Поле `video_url` в уроках проверяется валидатором `validate_youtube_link`: допускаются только ссылки на `youtube.com` и `youtu.be`.

## Пагинация
- `page_size = 5`
- `page_size_query_param = 'page_size'`
- `max_page_size = 50`

## Тестирование
```
poetry run coverage run --source='.' manage.py test
poetry run coverage report > coverage.txt
```
## Покрытие тестами — 93%.
Отчёт сохранён в coverage.txt.

## Права доступа
Пользователь — создаёт, просматривает, редактирует и удаляет только свои курсы и уроки.

Модератор (группа «Модераторы») — просматривает и редактирует любые курсы и уроки, но не создаёт и не удаляет.

Суперпользователь — доступ ко всему.

## Документация
- Swagger UI: `/api/docs/`
- OpenAPI схема: `/api/schema/`

## Интеграция со Stripe
- Оплата курсов через Stripe Checkout (тестовый режим).
- `POST /api/payments/create/` — создать платёж, вернуть `payment_url`.
- `GET /api/payments/status/<payment_id>/` — проверить статус платежа.
- После оплаты редирект на `/api/payments/success/`.
- Все ID Stripe (`product_id`, `price_id`, `session_id`) сохраняются в модели `Payment`.

## Деплой на удалённый сервер

Приложение развёрнуто на сервере Ubuntu 24.04 (Yandex Cloud) по адресу: `http://51.250.42.65/`.

### Сервер
- Python 3.14, Poetry, PostgreSQL 16, Redis.
- Gunicorn запущен как systemd-сервис `lms.service`.
- Nginx настроен как reverse proxy (порт 80) на unix-сокет Gunicorn.
- Автоперезапуск сервиса при падении обеспечивает systemd.

### GitHub Actions
Workflow `.github/workflows/deploy.yml` запускается при push и pull request:
1. **lint** — проверка стиля кода через `ruff`.
2. **test** — запуск тестов (`pytest`) с PostgreSQL и Redis-сервисами.
3. **deploy** — деплой на сервер по SSH (только для ветки `main` после успешных тестов).

Для деплоя используются GitHub Secrets: `SSH_HOST`, `SSH_USER`, `SSH_KEY`.

### Переменные окружения
Все чувствительные данные хранятся в `.env` (не попадает в git). Пример — в `.env.template`.

## Лицензия
MIT
