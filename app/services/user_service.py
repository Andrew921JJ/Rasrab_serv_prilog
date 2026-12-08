from app.infrastructure.repositories_pg import PgUserRepository
from app.domain.errors import ErrNotFound, ErrAlreadyExists

class UserService:
    def __init__(self, user_repo: PgUserRepository):
        self.user_repo = user_repo

    def register_user(self, username: str, email: str, password_hash: str, role: str = 'user'):
        try:
            self.user_repo.get_by_email(email)
            raise ErrAlreadyExists(f"Пользователь с email {email} уже существует")
        except ErrNotFound:
            return self.user_repo.create(username, email, password_hash, role)

    def get_user_by_email(self, email: str):
        return self.user_repo.get_by_email(email)