# Lab 4 — регистрация пользователей и дискреционная модель доступа (вариант 2)

Веб-приложение: форма регистрации (`/register`), вход (`/login`) и страница ресурсов (`/resources`),
на которой владелец выдаёт и отзывает права read / update / delete, а backend проверяет их перед каждой операцией.

## Запуск
```bash
cp .env.example .env
docker compose up --build
```
- Интерфейс: http://localhost:8080
- API: http://localhost:8000/api, документация: http://localhost:8000/docs

Backend стартует после healthcheck PostgreSQL и сам применяет миграции (`alembic upgrade head`).
Остановка: `docker compose down` (данные сохраняются в томе `pgdata`; `docker compose down -v` удаляет и их).

## Запуск без установки: GitHub Codespaces
1. Откройте репозиторий на GitHub, нажмите **Code → Codespaces → Create codespace on main**.
2. Подождите 3–5 минут: среда сама выполнит `docker compose up -d --build`.
3. Во вкладке **Ports** откройте порт 8080 (интерфейс); API доступен на порту 8000.

## Проверка в GitHub Actions
При каждом push запускается `.github/workflows/ci.yml`: автотесты pytest, затем `docker compose up`,
сценарий `demo.sh` с проверкой кодов ответов и проверка, что в базе лежат только хэши Argon2id.
Зелёная отметка у коммита означает, что проект собирается и работает.

## Структура проекта
```
lab4/
├── docker-compose.yml        # db + backend + frontend
├── .env.example              # шаблон конфигурации (без реальных секретов)
├── demo.sh                   # сценарий дискреционного доступа через curl
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini, alembic/ # миграции (0001_initial)
│   ├── app/
│   │   ├── main.py           # приложение, обработчики ошибок, CORS
│   │   ├── config.py         # переменные окружения
│   │   ├── models.py         # users, resources, resource_permissions
│   │   ├── schemas.py        # валидация логина и пароля
│   │   ├── security.py       # Argon2id, JWT
│   │   ├── access.py         # монитор обращений DAC (authorize)
│   │   ├── logging_conf.py   # JSON-логи
│   │   └── routers/          # auth.py, resources.py
│   └── tests/                # pytest (11 тестов)
└── frontend/
    ├── Dockerfile, nginx.conf
    └── src/                  # React + TypeScript: страницы Register, Login, Resources
```

## Переменные окружения (`.env`)
| Переменная | Назначение |
| --- | --- |
| `DATABASE_URL` | строка подключения к PostgreSQL |
| `HASH_SCHEME` | схема хэширования паролей (`argon2id`) |
| `SECRET_KEY` | ключ подписи JWT, не короче 32 символов |
| `APP_ENV` | `development` или `production` |
| `PORT` | порт backend |
| `ARGON2_TIME_COST`, `ARGON2_MEMORY_COST`, `ARGON2_PARALLELISM` | параметры Argon2id |
| `CORS_ORIGINS`, `POSTGRES_*` | разрешённые источники, параметры контейнера PostgreSQL |

## Дискреционная модель
- У каждого ресурса есть владелец (`resources.owner_id`).
- Права хранятся в таблице `resource_permissions` (`user_id`, `resource_id`, `can_read`, `can_update`, `can_delete`).
- Владелец имеет все права и только он выдаёт и отзывает чужие права; получатель не может передать право дальше.
- Решение принимает backend (`app/access.py`, функция `authorize`) перед каждой операцией. Если права нет — ответ 403.
- Выдача прав со всеми флагами `false` равна полному отзыву.

## API
| Метод и путь | Назначение | Требуется |
| --- | --- | --- |
| `POST /api/register` | регистрация: 201, 409 (логин занят), 422 (валидация) | — |
| `POST /api/login` | вход, возвращает JWT | — |
| `GET /api/users` | список логинов (для выбора получателя права) | — |
| `GET /api/resources` | каталог: название, владелец, мои права | вход |
| `POST /api/resources` | создать ресурс (автор становится владельцем) | вход |
| `GET /api/resources/{id}` | прочитать | read |
| `PUT /api/resources/{id}` | изменить | update |
| `DELETE /api/resources/{id}` | удалить | delete |
| `GET /api/resources/{id}/permissions` | список выданных прав | владелец |
| `PUT /api/resources/{id}/permissions` | выдать или изменить права | владелец |
| `DELETE /api/resources/{id}/permissions/{login}` | отозвать права | владелец |

## Примеры curl
```bash
API=http://localhost:8000/api

# регистрация
curl -X POST $API/register -H 'Content-Type: application/json' \
  -d '{"login":"alice","password":"Str0ng!Pass"}'
# {"message":"user создан"}

# вход и токен
TOKEN=$(curl -s -X POST $API/login -H 'Content-Type: application/json' \
  -d '{"login":"alice","password":"Str0ng!Pass"}' | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

# создать ресурс
curl -X POST $API/resources -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"title":"Отчёт","content":"текст"}'

# выдать пользователю bob право read на ресурс 1
curl -X PUT $API/resources/1/permissions -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"login":"bob","can_read":true,"can_update":false,"can_delete":false}'

# отозвать право
curl -X DELETE $API/resources/1/permissions/bob -H "Authorization: Bearer $TOKEN"
```
Полный сценарий (регистрация, выдача, отказ, отзыв) выполняет `./demo.sh`.

## Безопасность: что сделано
- Пароли хэшируются Argon2id со случайной солью (16 байт); параметры вынесены в `.env`.
- Пароль не хранится и не попадает в логи и в ответы об ошибках (проверяется автотестом).
- Уникальный индекс на `login` защищает от дублирования, в том числе при одновременных запросах.
- Модель доступа проверяется только на backend; по умолчанию доступ запрещён.
- Права выдаёт и отзывает только владелец, передача права по цепочке невозможна.
- Содержимое ресурса не отдаётся без права read.
- JWT подписывается ключом не короче 32 символов; при `APP_ENV=production` заглушка ключа запрещена.
- Одинаковые ответ и время при неверном логине и неверном пароле.
- Секреты лежат в `.env` (исключён из Git), в репозитории только `.env.example`.
- Backend в контейнере работает от непривилегированного пользователя; CORS ограничен списком источников.
- При внутренней ошибке клиент получает нейтральное сообщение без стектрейса.

## Логи и тесты
Логи пишутся в JSON (уровни INFO и ERROR): `docker compose logs backend`.

Автотесты (11 штук) запускаются на SQLite в памяти и не затрагивают рабочую базу:
```bash
docker compose exec -e DATABASE_URL=sqlite:// backend python -m pytest -v
# или локально:
cd backend && pip install -r requirements.txt && pytest -v
# на PostgreSQL: TEST_DATABASE_URL=postgresql+psycopg://lab4:lab4pass@localhost:5432/lab4 pytest -v
```
