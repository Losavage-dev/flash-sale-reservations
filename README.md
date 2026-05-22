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

```bash
docker compose up -d postgres redis
pytest -v
```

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
