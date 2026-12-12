# LMS API - Сервис управления обучением

## Описание
Учебный проект — бэкенд-сервер (API) для LMS-системы (Learning Management System), разработанный на Django REST Framework. Позволяет управлять курсами и уроками.

## Технологии
- Python 3.14
- Django 6.1.4
- Django REST Framework 3.18.3
- PostgreSQL (база данных)
- Pillow (работа с изображениями)
- python-dotenv (работа с переменными окружения)

## Установка и запуск

1. Клонируйте репозиторий.
2. Установите зависимости: `poetry install`.
3. Создайте файл `.env` в корне проекта (по примеру `.env.example`) и укажите данные для подключения к PostgreSQL.
4. Создайте базу данных `lms_db` в PostgreSQL (если её нет).
5. Примените миграции: `poetry run python manage.py migrate`.
6. Запустите сервер: `poetry run python manage.py runserver`.

## Структура проекта
- `lms/` — приложение для курсов и уроков (модели, сериализаторы, ViewSet и Generic-классы).
- `users/` — приложение для пользователей (кастомная модель User).
- `config/` — настройки проекта.

## Эндпоинты API

| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/courses/` | Список всех курсов |
| POST | `/api/courses/` | Создание нового курса |
| GET | `/api/courses/{id}/` | Детали курса |
| PUT | `/api/courses/{id}/` | Обновление курса |
| DELETE | `/api/courses/{id}/` | Удаление курса |
| GET | `/api/lessons/` | Список всех уроков |
| POST | `/api/lessons/` | Создание нового урока |
| GET | `/api/lessons/{id}/` | Детали урока |
| PUT | `/api/lessons/{id}/` | Обновление урока |
| DELETE | `/api/lessons/{id}/` | Удаление урока |

## Реализованный функционал
- Кастомная модель пользователя (авторизация по email, телефон, город, аватар).
- Модели Course и Lesson (связаны через ForeignKey).
- Полный CRUD для курсов через `ModelViewSet`.
- Полный CRUD для уроков через Generic-классы (`ListCreateAPIView`, `RetrieveUpdateDestroyAPIView`).
- Главная страница со ссылками на API и админку.

## Лицензия
**MIT**. 
