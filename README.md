## LMS API - Сервис управления обучением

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

## Установка и запуск

1. Клонируйте репозиторий.
2. Установите зависимости: `poetry install`.
3. Создайте файл `.env` в корне проекта (по примеру `.env.example`) и укажите данные для подключения к PostgreSQL.
4. Создайте базу данных `lms_db` в PostgreSQL (если её нет).
5. Примените миграции: `poetry run python manage.py migrate`.
6. Загрузите фикстуры (группа «Модераторы»): `poetry run python manage.py loaddata lms/fixtures/groups.json`.
7. Запустите сервер: `poetry run python manage.py runserver`.

## Структура проекта
- `lms/` — приложение для курсов и уроков (модели, сериализаторы, ViewSet и Generic-классы).
- `users/` — приложение для пользователей и платежей (кастомная модель User, модель Payment).
- `config/` — настройки проекта.

## Эндпоинты API

| Метод | URL | Описание | Доступ |
|-------|-----|----------|--------|
| POST | `/api/register/` | Регистрация пользователя | AllowAny |
| POST | `/api/token/` | Получение JWT-токенов | AllowAny |
| POST | `/api/token/refresh/` | Обновление access-токена | AllowAny |
| GET | `/api/courses/` | Список курсов | IsAuthenticated (свои для пользователей, все для модераторов) |
| POST | `/api/courses/` | Создание курса | IsAuthenticated, не модератор |
| GET | `/api/courses/{id}/` | Детали курса | IsAuthenticated (только свой или модератор) |
| PUT/PATCH | `/api/courses/{id}/` | Обновление курса | IsAuthenticated (только свой или модератор) |
| DELETE | `/api/courses/{id}/` | Удаление курса | IsAuthenticated, не модератор, только владелец |
| GET | `/api/lessons/` | Список уроков | IsAuthenticated (свои для пользователей, все для модераторов) |
| POST | `/api/lessons/` | Создание урока | IsAuthenticated, не модератор |
| GET | `/api/lessons/{id}/` | Детали урока | IsAuthenticated (только свой или модератор) |
| PUT/PATCH | `/api/lessons/{id}/` | Обновление урока | IsAuthenticated (только свой или модератор) |
| DELETE | `/api/lessons/{id}/` | Удаление урока | IsAuthenticated, не модератор, только владелец |
| GET | `/api/payments/` | Список платежей (с фильтрацией) | IsAuthenticated |
| GET | `/api/users/{id}/` | Профиль пользователя | IsAuthenticated |

## Права доступа

- **Пользователь** — может создавать, просматривать, редактировать и удалять только свои курсы и уроки.
- **Модератор** (группа «Модераторы») — может просматривать и редактировать любые курсы и уроки, но не может создавать и удалять.
- **Суперпользователь** — имеет доступ ко всему.

## Фильтрация платежей
- `?payment_method=transfer` — фильтр по способу оплаты.
- `?course=1` — фильтр по курсу.
- `?lesson=1` — фильтр по уроку.
- `?ordering=payment_date` — сортировка по дате (возрастание).
- `?ordering=-payment_date` — сортировка по дате (убывание).

## Реализованный функционал
- Кастомная модель пользователя (авторизация по email, телефон, город, аватар).
- Модели Course и Lesson (связаны через ForeignKey, добавлено поле owner).
- Модель Payment (пользователь, дата, курс, урок, сумма, способ оплаты).
- Полный CRUD для курсов через `ModelViewSet`.
- Полный CRUD для уроков через Generic-классы.
- Вывод количества уроков в курсе (`lessons_count`).
- Вывод всех уроков курса через вложенный сериализатор (`lessons`).
- Фильтрация и сортировка платежей.
- JWT-авторизация (djangorestframework-simplejwt).
- Разграничение прав доступа: пользователи, модераторы, суперпользователь.
- Фикстура `groups.json` для группы «Модераторы».

## Загрузка фикстуры
```
poetry run python manage.py loaddata lms/fixtures/groups.json
```

Лицензия
MIT
