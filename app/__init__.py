from flask import Flask, jsonify, request, g
from flask_migrate import Migrate
from .config import Config, config
from .db import init_db_with_retries, db
import atexit
import jwt
import time
import logging
import os

# Настройка логирования (Ф2)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    init_db_with_retries(app)
    migrate.init_app(app, db)

    from . import models

    # Инициализация репозиториев
    from .infrastructure.repositories_pg import PgUserRepository, PgPostRepository
    from psycopg_pool import ConnectionPool

    conninfo = (
        f"host={os.getenv('DB_HOST', 'db')} port={os.getenv('DB_PORT', 5432)} "
        f"user={os.getenv('DB_USER', 'app')} password={os.getenv('DB_PASSWORD', 'supersecret')} "
        f"dbname={os.getenv('DB_NAME', 'appdb')}"
    )

    pool = ConnectionPool(conninfo=conninfo, min_size=1, max_size=10)
    pool.open()
    app.config['DB_POOL'] = pool

    @atexit.register
    def close_db_pool():
        if not pool.closed:
            pool.close()

    app.config['USER_REPO'] = PgUserRepository(pool)
    app.config['POST_REPO'] = PgPostRepository(pool)

    # Регистрация Blueprints
    from .api.health import health_bp
    from .api.auth import auth_bp
    from .api.users import users_bp
    from .api.rooms import rooms_bp
    from .api.posts import posts_bp

    app.register_blueprint(health_bp, url_prefix='/api/v1')
    app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
    app.register_blueprint(users_bp, url_prefix='/api/v1/users')
    app.register_blueprint(rooms_bp, url_prefix='/api/v1/rooms')
    app.register_blueprint(posts_bp, url_prefix='/api/v1/posts')

    # Обработчики ошибок
    from .api.error_handlers import register_error_handlers
    register_error_handlers(app)

    # --- Middleware для логирования (Ф2) ---
    @app.before_request
    def start_timer():
        g.start_time = time.time()

    @app.after_request
    def log_request(response):
        # Пропускаем логирование health, чтобы не засорять
        if request.path.startswith('/api/v1/health'):
            return response
            
        duration = time.time() - g.get('start_time', time.time())
        req_id = g.get('request_id', 'unknown')
        logger.info(f"[{req_id}] {request.method} {request.path} - {response.status_code} ({duration:.3f}s)")
        return response

    # --- Middleware для проверки токена (А5) ---
    @app.before_request
    def require_auth():
        public_paths = [
            '/api/v1/auth/register',
            '/api/v1/auth/login',
            '/api/v1/health'
        ]
        if request.path in public_paths:
            return None

        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Требуется токен"}}), 401

        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != 'Bearer':
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Неверный формат заголовка"}}), 401

        token = parts[1]

        try:
            payload = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"])
            g.current_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Токен истек"}}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Неверный токен"}}), 401

    return app