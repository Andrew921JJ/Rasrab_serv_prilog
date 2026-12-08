from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from app.api.schemas import RegisterSchema, LoginSchema
from app.services.user_service import UserService
from app.config import config  # <--- ДОБАВЛЕН ИМПОРТ
import jwt
import datetime

auth_bp = Blueprint('auth', __name__)

def get_user_service():
    return UserService(current_app.config['USER_REPO'])

@auth_bp.route('/register', methods=['POST'])
def register():
    data = RegisterSchema(**request.get_json())
    service = get_user_service()
    
    hashed_password = generate_password_hash(data.password)
    user = service.register_user(data.username, data.email, hashed_password)
    
    return jsonify({"id": user.id, "username": user.username, "email": user.email}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = LoginSchema(**request.get_json())
    service = get_user_service()
    
    user = service.get_user_by_email(data.email)
    if not user or not check_password_hash(user.password_hash, data.password):
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Неверный email или пароль"}}), 401
    
    # Генерируем JWT (A3)
    payload = {
        "user_id": user.id,
        "role": user.role,
        # Используем config.JWT_TTL вместо current_app.config['JWT_TTL']
        "exp": datetime.datetime.utcnow() + datetime.timedelta(seconds=config.JWT_TTL)
    }
    # Используем config.JWT_SECRET вместо current_app.config['JWT_SECRET']
    token = jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")
    
    return jsonify({"access_token": token}), 200