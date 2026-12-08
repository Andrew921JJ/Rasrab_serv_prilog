import pytest
from unittest.mock import MagicMock
from datetime import datetime
from werkzeug.security import generate_password_hash
from app import create_app
from app.domain.models import User

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['USER_REPO'] = MagicMock()
    app.config['POST_REPO'] = MagicMock()
    
    with app.test_client() as client:
        # Сохраняем ссылку на мок, чтобы тест мог его настроить
        client.mock_user_repo = app.config['USER_REPO']
        yield client

def test_access_without_token(client):
    """Проверка, что без токена защищенный маршрут возвращает 401"""
    response = client.get('/api/v1/posts/')
    assert response.status_code == 401

def test_admin_route_forbidden_for_user(client):
    """Проверка, что обычный пользователь получает 403 при доступе к админскому методу"""
    
    # 1. Настраиваем мок репозитория, чтобы он возвращал существующего пользователя
    fake_user = User(
        id="user-123",
        username="testuser",
        email="user@test.com",
        password_hash=generate_password_hash("password123"),
        role="user",  # Обычный пользователь
        created_at=datetime.utcnow()
    )
    client.mock_user_repo.get_by_email.return_value = fake_user

    # 2. Логинимся
    login_resp = client.post('/api/v1/auth/login', json={
        "email": "user@test.com", "password": "password123"
    })
    
    # Если пароль верный, должен быть 200
    assert login_resp.status_code == 200, f"Login failed: {login_resp.get_json()}"
    user_token = login_resp.get_json()["access_token"]

    # 3. Пытаемся зайти в админский метод
    headers = {"Authorization": f"Bearer {user_token}"}
    response = client.get('/api/v1/posts/admin/stats', headers=headers)
    
    # Ожидаем 403 Forbidden
    assert response.status_code == 403