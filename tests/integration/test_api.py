import pytest
from unittest.mock import MagicMock
from app import create_app
from app.domain.errors import ErrNotFound

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    app.config['POST_REPO'] = MagicMock()
    
    # Отключаем middleware require_auth для этих тестов
    # (они проверяют валидацию и ошибки, а не авторизацию)
    app.before_request_funcs[None] = [
        f for f in app.before_request_funcs.get(None, [])
        if f.__name__ != 'require_auth'
    ]
    
    with app.test_client() as client:
        yield client

def test_validation_error(client):
    # B8: Ошибка валидации (пустой title)
    response = client.post('/api/v1/posts/', json={
        "title": "", # Слишком короткий
        "content": "Valid content here",
        "author_id": "123e4567-e89b-12d3-a456-426614174000"
    })
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert "details" in data["error"]

def test_not_found(client):
    # B8: 404
    client.application.config['POST_REPO'].get_by_id.side_effect = ErrNotFound("Пост не найден")
    
    response = client.get('/api/v1/posts/123e4567-e89b-12d3-a456-426614174000')
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "NOT_FOUND"

def test_internal_server_error(client):
    # B8: 500 без раскрытия подробностей
    client.application.config['POST_REPO'].get_by_id.side_effect = Exception("Секретная информация")
    
    response = client.get('/api/v1/posts/123e4567-e89b-12d3-a456-426614174000')
    assert response.status_code == 500
    data = response.get_json()
    assert data["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "Секретная информация" not in data["error"]["message"]

def test_unknown_field(client):
    # B4: Неизвестное поле в JSON
    response = client.post('/api/v1/posts/', json={
        "title": "Valid Title",
        "content": "Valid content here",
        "author_id": "123e4567-e89b-12d3-a456-426614174000",
        "hacker_field": "attack" # Лишнее поле
    })
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "VALIDATION_ERROR"