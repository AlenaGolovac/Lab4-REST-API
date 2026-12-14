
# Lab4-REST-API

![CI Pipeline](https://github.com/AlenaGolovac/Lab4-REST-API/actions/workflows/ci.yml/badge.svg)

Лабораторна робота №4 з дисципліни
«Технології розроблення серверних компонентів».

**Виконала:** Головач Альона, група ІО-41.

## Тема роботи

Аутентифікація (JWT), рольова модель контролю доступу
(RBAC) та автоматизоване тестування у CI.

## Мета роботи

Інтегрувати безсесійну JWT-аутентифікацію,
реалізувати безпечне зберігання паролів за допомогою
Argon2id, впровадити рольову модель контролю доступу
та автоматизоване тестування у GitHub Actions.

## Використані технології

- Python 3.12
- Flask
- PostgreSQL 16
- SQLAlchemy
- Flask-Migrate та Alembic
- Marshmallow
- Flask-JWT-Extended
- Passlib та Argon2id
- Docker Compose
- Bruno OpenCollection
- Pytest
- Freezegun
- pytest-cov
- GitHub Actions

## Реалізований функціонал

- Реєстрація та вхід користувачів.
- Хешування паролів алгоритмом Argon2id.
- Генерація та перевірка Access JWT.
- Термін дії токена — 3600 секунд.
- Рольова модель контролю доступу RBAC.
- Адміністративне керування ролями.
- Захист персональних категорій та витрат.
- Перевірка працездатності серверного застосунку.
- Автоматизоване тестування та CI Pipeline.

## Ролі користувачів

| Роль | Права доступу |
|---|---|
| user | Доступ до власних даних |
| auditor | Перегляд даних усіх користувачів без права модифікації |
| admin | Адміністративний доступ та керування користувачами |

## REST API

| Метод | Ендпоінт | Призначення |
|---|---|---|
| POST | /register | Реєстрація |
| POST | /login | Отримання JWT |
| GET | /users | Список користувачів |
| GET | /user/{id} | Перегляд профілю |
| DELETE | /user/{id} | Видалення користувача |
| PATCH | /user/{id}/role | Зміна ролі |
| GET | /category | Перегляд категорій |
| POST | /category | Створення персональної категорії |
| POST | /category/global | Створення глобальної категорії |
| DELETE | /category/{id} | Видалення категорії |
| POST | /record | Створення запису про витрати |
| GET | /record | Перегляд та фільтрація витрат |
| GET | /record/{id} | Перегляд запису |
| DELETE | /record/{id} | Видалення запису |
| GET | /healthz/live | Перевірка працездатності |
| GET | /healthz/ready | Перевірка доступності БД |

## Запуск проєкту

Клонування репозиторію:

```bash
git clone https://github.com/AlenaGolovac/Lab4-REST-API.git
cd Lab4-REST-API
```

Створення віртуального середовища:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Налаштування змінних середовища:

```bash
cp .env.example .env
```

У файлі .env необхідно налаштувати параметри PostgreSQL,
DATABASE_URL та власний секретний ключ JWT_SECRET_KEY.

Запуск PostgreSQL:

```bash
docker compose up -d db
```

Застосування міграцій:

```bash
python -m flask --app app db upgrade
```

Запуск серверного застосунку:

```bash
python -m flask --app app run --port 5002
```

Базова адреса API:

http://127.0.0.1:5002

## JWT-аутентифікація

Для доступу до захищених маршрутів необхідно
передавати отриманий токен у заголовку:

```http
Authorization: Bearer <Access Token>
```

## Автоматизоване тестування

Для тестування використовується окрема база даних
PostgreSQL expenses_test.

Створення тестової бази даних:

```bash
docker compose exec db psql -U expenses_user -d postgres -c "CREATE DATABASE expenses_test;"
```

Запуск тестів:

```bash
python -m pytest --maxfail=1 --disable-warnings -v
```

Аналіз покриття:

```bash
python -m pytest --cov=app --cov=auth --cov=models --cov=schemas --cov-report=term-missing --disable-warnings -q
```

### Результати локального тестування

- Усього тестів: 61.
- Успішно пройдено: 61.
- Невдалих тестів: 0.
- Загальне покриття коду: 91%.

| Файл | Покриття |
|---|---:|
| app.py | 87% |
| auth.py | 100% |
| models.py | 100% |
| schemas.py | 98% |
| TOTAL | 91% |

## GitHub Actions CI

Конфігурація CI знаходиться у файлі:

.github/workflows/ci.yml

CI Pipeline автоматично виконує:

- встановлення залежностей;
- запуск PostgreSQL;
- перевірку синтаксису;
- застосування та перевірку міграцій;
- запуск автоматизованих тестів;
- аналіз покриття програмного коду.

## Bruno OpenCollection

Директорія bruno_collection містить 37 HTTP-запитів
для перевірки функціоналу REST API, JWT-аутентифікації
та рольового контролю доступу.

Тестові облікові дані призначені виключно
для локального навчального середовища.

## Репозиторій

https://github.com/AlenaGolovac/Lab4-REST-API
