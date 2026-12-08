from flask import request, g, jsonify, current_app
import jwt
from functools import wraps

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Достаем токен из заголовка Authorization: Bearer <token>
        if 'Authorization' in request.headers:
            parts = request.headers['Authorization'].split()
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]

        if not token:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Токен отсутствует"}}), 401

        try:
            # Проверяем подпись и срок действия
            data = jwt.decode(token, current_app.config['JWT_SECRET'], algorithms=["HS256"])
            # Сохраняем данные пользователя в контекст запроса
            g.current_user = data
        except jwt.ExpiredSignatureError:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Токен истек"}}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Неверный токен"}}), 401

        return f(*args, **kwargs)
    return decorated