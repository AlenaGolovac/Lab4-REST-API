
from functools import wraps

from passlib.hash import argon2
from flask import jsonify
from flask_jwt_extended import (
    jwt_required,
    get_jwt,
    get_jwt_identity
)

from models import db, User


# Допустимі ролі користувачів
ROLES = ("user", "auditor", "admin")


def hash_password(password: str) -> str:
    """Генерація Argon2id-хешу пароля."""
    return argon2.using(type="ID").hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Перевірка відповідності пароля збереженому хешу."""
    return argon2.verify(password, hashed)


def get_current_user_id():
    """Отримання ідентифікатора користувача з JWT."""
    return int(get_jwt_identity())


def get_current_roles():
    """Отримання ролей користувача з JWT."""
    return get_jwt().get("roles", [])


def is_admin():
    """Перевірка наявності адміністративної ролі."""
    return "admin" in get_current_roles()


def is_auditor():
    """Перевірка наявності ролі аудитора."""
    return "auditor" in get_current_roles()


def roles_required(*required_roles):
    """Декоратор перевірки ролей доступу (RBAC)."""

    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):

            user_roles = get_current_roles()

            user = db.session.get(
                User,
                get_current_user_id()
            )

            if user is None:
                return jsonify({
                    "error": "unauthorized",
                    "message": "User no longer exists"
                }), 401

            if user_roles != [user.role]:
                return jsonify({
                    "error": "unauthorized",
                    "message": "User role has changed. Login again."
                }), 401

            if not any(
                role in user_roles
                for role in required_roles
            ):
                return jsonify({
                    "error": "forbidden",
                    "message": "Access denied: insufficient privileges"
                }), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator
