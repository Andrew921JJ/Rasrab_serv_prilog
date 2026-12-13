import pytest
from app import create_app
from unittest.mock import MagicMock
from uuid import uuid4

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_full_user_scenario(client):
    unique_email = f"e2e_{uuid4().hex[:8]}@test.com"
    unique_username = f"user_{uuid4().hex[:8]}"
    
    # 1. Регистрация
    reg_resp = client.post('/api/v1/auth/register', json={
        "username": unique_username, 
        "email": unique_email, 
        "password": "password123"
    })
    assert reg_resp.status_code == 201, f"Register failed: {reg_resp.get_json()}"
    
    # Извлекаем ID созданного пользователя из ответа
    user_id = reg_resp.get_json()["id"]  # <--- ВАЖНО
    
    # 2. Вход
    login_resp = client.post('/api/v1/auth/login', json={
        "email": unique_email, 
        "password": "password123"
    })
    assert login_resp.status_code == 200, f"Login failed: {login_resp.get_json()}"
    token = login_resp.get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Создание поста с реальным author_id
    post_resp = client.post('/api/v1/posts/', headers=headers, json={
        "title": "E2E Post", 
        "content": "This is a test content for E2E",
        "author_id": user_id  # <--- Используем реальный ID
    })
    assert post_resp.status_code == 201, f"Post creation failed: {post_resp.get_json()}"
    post_id = post_resp.get_json()["id"]
    
    # 4. Чтение списка
    list_resp = client.get('/api/v1/posts/', headers=headers)
    assert list_resp.status_code == 200
    assert any(p['id'] == post_id for p in list_resp.get_json())
    
    # 5. Удаление
    del_resp = client.delete(f'/api/v1/posts/{post_id}', headers=headers)
    assert del_resp.status_code == 204
    
    # 6. Проверка, что после удаления 404
    get_resp = client.get(f'/api/v1/posts/{post_id}', headers=headers)
    assert get_resp.status_code == 404