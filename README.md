# Flash-Sale Reservations

Сервис резервирования товара на время распродажи.

Стек: FastAPI, Dishka, PostgreSQL, Alembic, Redis.

## Запуск

```bash
docker compose up --build
```

API: http://localhost:8000  
Swagger: http://localhost:8000/docs

## Локально

```bash
docker compose up -d postgres redis
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Переменные окружения — в `.env.example`.

## Миграции

```bash
alembic upgrade head
```

## Тесты

**Рекомендуется (Windows):**

```powershell
.\scripts\run-tests.ps1
```

Или вручную:

```bash
docker compose up -d postgres redis
docker compose --profile test build test
docker compose --profile test run --rm test
```

Локальный `pytest -v` на Windows может падать из‑за конфликта портов Postgres на `localhost`. API при этом работает через Docker-сеть.

## Примеры

```bash
curl -X POST http://localhost:8000/products -H "Content-Type: application/json" -d "{\"name\":\"Phone\",\"stock\":10}"
curl http://localhost:8000/products
curl -X POST http://localhost:8000/reservations -H "Content-Type: application/json" -d "{\"product_id\":\"<UUID>\",\"user_id\":\"user-1\"}"
curl -X POST http://localhost:8000/reservations/<UUID>/confirm
curl -X POST http://localhost:8000/reservations/<UUID>/cancel
curl "http://localhost:8000/reservations?user_id=user-1&status=active"
curl -X POST http://localhost:8000/admin/sync-expired
curl http://localhost:8000/admin/metrics
```
