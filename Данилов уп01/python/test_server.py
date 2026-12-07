import pytest
from fastapi.testclient import TestClient
from server import app

# Создаем тестовый клиент для отправки запросов к нашему API
client = TestClient(app)

# Тест 1: Получение списка товаров (GET)
def test_get_products():
    response = client.get("/products")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

# Тест 2: Получение списка операций (GET)
def test_get_operations():
    response = client.get("/operations")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

# Тест 3: Попытка добавить операцию с неверным типом (POST)
def test_create_operation_invalid_type():
    payload = {
        "op_type": "неизвестно", # Такого типа быть не должно
        "product_id": 1,
        "quantity": 5,
        "op_date": "2025-10-01"
    }
    response = client.post("/operations", json=payload)
    # Сервер должен выдать ошибку валидации или базы
    assert response.status_code in [400, 422]

# Тест 4: Попытка добавить операцию с нулевым количеством (POST)
def test_create_operation_zero_quantity():
    payload = {
        "op_type": "приход",
        "product_id": 1,
        "supplier_id": 1,
        "quantity": 0, # Нулевое количество недопустимо
        "op_date": "2025-10-01"
    }
    response = client.post("/operations", json=payload)
    # Ожидаем ошибку 422 (Unprocessable Entity) от Pydantic
    assert response.status_code == 422

# Тест 5: Проверка получения остатков (GET)
def test_get_remainders():
    response = client.get("/remainders")
    assert response.status_code == 200
    data = response.json()
    # Проверяем, что вернулся список и в нем есть ключ 'remainder'
    assert isinstance(data, list)
    if len(data) > 0:
        assert "remainder" in data[0]