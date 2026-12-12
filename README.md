# Lab 4 — регистрация пользователей и дискреционная модель доступа (вариант 2)

Стек: React 19 + TypeScript + Vite (nginx), FastAPI, PostgreSQL 16, SQLAlchemy 2 + Alembic, Argon2id, JWT.

## Запуск одной командой
```bash
cp .env.example .env
docker compose up --build
```
- Интерфейс: http://localhost:8080 (страницы /register, /login, /resources)
- API: http://localhost:8000/api (документация: http://localhost:8000/docs)

Backend стартует после healthcheck PostgreSQL и сам применяет миграции (`alembic upgrade head`).

## Дискреционная модель
У каждого ресурса есть владелец. Только владелец выдаёт и отзывает права read / update / delete
(таблица `resource_permissions`). Решение принимает backend (`app/access.py`), по умолчанию — запрет (403).
Выдача прав со всеми флагами false = полный отзыв. Получатель права не может передать его дальше.

## Сценарий проверки
```bash
./demo.sh                      # тот же сценарий через curl
docker compose logs backend    # JSON-логи: access_granted / access_denied
docker compose exec db psql -U lab4 -d lab4 -c "select id,login,password_hash from users;"
```

## Автотесты
```bash
cd backend && pip install -r requirements.txt && pytest -v
# на PostgreSQL:
TEST_DATABASE_URL=postgresql+psycopg://lab4:lab4pass@localhost:5432/lab4 pytest -v
```
