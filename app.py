
from datetime import datetime, timezone
from flask import Flask, request, jsonify
from flask_jwt_extended import create_access_token
from marshmallow import ValidationError
from sqlalchemy import or_, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from config import Config
from extensions import migrate, jwt
from auth import (
    hash_password,
    verify_password,
    roles_required,
    get_current_user_id,
    is_admin,
    is_auditor
)
from models import db, User, Category, Record
from schemas import (
    user_schema,
    users_schema,
    register_schema,
    login_schema,
    role_schema,
    category_schema,
    categories_schema,
    record_schema,
    records_schema,
    record_filter_schema,
    category_filter_schema
)


app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate.init_app(app, db)
jwt.init_app(app)


# =========================
# ERROR HANDLING
# =========================

def error_response(error, message, status):
    return jsonify({
        "error": error,
        "message": message
    }), status


@jwt.unauthorized_loader
def handle_missing_token(reason):
    return error_response(
        "unauthorized",
        "Access token is required",
        401
    )


@jwt.invalid_token_loader
def handle_invalid_token(reason):
    return error_response(
        "unauthorized",
        "Invalid access token",
        401
    )


@jwt.expired_token_loader
def handle_expired_token(jwt_header, jwt_payload):
    return error_response(
        "unauthorized",
        "Access token has expired",
        401
    )


@app.errorhandler(ValidationError)
def handle_validation_error(err):
    return jsonify({
        "error": "validation_error",
        "errors": err.messages
    }), 400


@app.errorhandler(BadRequest)
@app.errorhandler(UnsupportedMediaType)
def handle_bad_request(err):
    return error_response(
        "invalid_request",
        "Invalid JSON data",
        400
    )


@app.errorhandler(IntegrityError)
def handle_integrity_error(err):
    db.session.rollback()

    return error_response(
        "integrity_error",
        "Database integrity constraint violated",
        400
    )


# =========================
# AUTHENTICATION
# =========================

@app.post("/register")
def register():
    data = register_schema.load(request.get_json())

    name = data["name"].strip()

    if not name:
        raise ValidationError({
            "name": ["Name must not be blank."]
        })

    if User.query.filter_by(name=name).first() is not None:
        return error_response(
            "conflict",
            "Username already exists",
            409
        )

    user = User(
        name=name,
        password_hash=hash_password(data["password"]),
        role="user"
    )

    db.session.add(user)

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        return error_response(
            "conflict",
            "Username already exists",
            409
        )

    return jsonify(user_schema.dump(user)), 201


@app.post("/login")
def login():
    data = login_schema.load(request.get_json())

    name = data["name"].strip()

    user = User.query.filter_by(name=name).first()

    if user is None or not verify_password(
        data["password"],
        user.password_hash
    ):
        return error_response(
            "unauthorized",
            "Invalid username or password",
            401
        )

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            "roles": [user.role]
        }
    )

    return jsonify({
        "access_token": access_token,
        "token_type": "Bearer"
    }), 200


# =========================
# USER
# =========================

@app.get("/users")
@roles_required("auditor", "admin")
def get_users():
    users = User.query.order_by(User.id).all()

    return jsonify(users_schema.dump(users)), 200


@app.get("/user/<int:user_id>")
@roles_required("user", "auditor", "admin")
def get_user(user_id):

    if not is_admin() and not is_auditor():
        if user_id != get_current_user_id():
            return error_response(
                "not_found",
                "User not found",
                404
            )

    user = db.session.get(User, user_id)

    if user is None:
        return error_response(
            "not_found",
            "User not found",
            404
        )

    return jsonify(user_schema.dump(user)), 200


@app.patch("/user/<int:user_id>/role")
@roles_required("admin")
def update_user_role(user_id):
    data = role_schema.load(request.get_json())

    user = db.session.get(User, user_id)

    if user is None:
        return error_response(
            "not_found",
            "User not found",
            404
        )

    user.role = data["role"]

    db.session.commit()

    return jsonify(user_schema.dump(user)), 200


@app.delete("/user/<int:user_id>")
@roles_required("admin")
def delete_user(user_id):
    user = db.session.get(User, user_id)

    if user is None:
        return error_response(
            "not_found",
            "User not found",
            404
        )

    db.session.delete(user)
    db.session.commit()

    return "", 204


# =========================
# CATEGORY
# =========================

@app.get("/category")
@roles_required("user", "auditor", "admin")
def get_categories():
    filters = category_filter_schema.load(
        request.args.to_dict()
    )

    user_id = filters.get("user_id")

    if not is_admin() and not is_auditor():

        current_user_id = get_current_user_id()

        if user_id is not None and user_id != current_user_id:
            return error_response(
                "not_found",
                "User not found",
                404
            )

        user_id = current_user_id

    query = Category.query

    if user_id is not None:

        if db.session.get(User, user_id) is None:
            return error_response(
                "not_found",
                "User not found",
                404
            )

        query = query.filter(
            or_(
                Category.user_id.is_(None),
                Category.user_id == user_id
            )
        )

    categories = query.order_by(Category.id).all()

    return jsonify(categories_schema.dump(categories)), 200


@app.post("/category")
@roles_required("user", "admin")
def create_category():
    data = category_schema.load(request.get_json())

    if not data["name"].strip():
        raise ValidationError({
            "name": ["Name must not be blank."]
        })

    data["name"] = data["name"].strip()

    current_user_id = get_current_user_id()
    user_id = data.get("user_id")

    if not is_admin():

        if user_id is not None and user_id != current_user_id:
            return error_response(
                "not_found",
                "User not found",
                404
            )

        user_id = current_user_id

    elif user_id is None:
        user_id = current_user_id

    if db.session.get(User, user_id) is None:
        return error_response(
            "not_found",
            "User not found",
            404
        )

    category = Category(
        name=data["name"],
        user_id=user_id
    )

    db.session.add(category)
    db.session.commit()

    return jsonify(category_schema.dump(category)), 201


@app.post("/category/global")
@roles_required("admin")
def create_global_category():
    data = category_schema.load(request.get_json())

    name = data["name"].strip()

    if not name:
        raise ValidationError({
            "name": ["Name must not be blank."]
        })

    if data.get("user_id") is not None:
        raise ValidationError({
            "user_id": [
                "Global category must not have an owner."
            ]
        })

    category = Category(
        name=name,
        user_id=None
    )

    db.session.add(category)
    db.session.commit()

    return jsonify(category_schema.dump(category)), 201


@app.delete("/category/<int:category_id>")
@roles_required("user", "admin")
def delete_category(category_id):

    category = db.session.get(
        Category,
        category_id
    )

    if category is None:
        return error_response(
            "not_found",
            "Category not found",
            404
        )

    if not is_admin():

        if category.user_id is None:
            return error_response(
                "forbidden",
                "Only admin can delete global categories",
                403
            )

        if category.user_id != get_current_user_id():
            return error_response(
                "not_found",
                "Category not found",
                404
            )

    db.session.delete(category)
    db.session.commit()

    return "", 204


# =========================
# RECORD
# =========================

@app.post("/record")
@roles_required("user", "admin")
def create_record():

    payload = request.get_json()

    if isinstance(payload, dict):
        payload.setdefault(
            "user_id",
            get_current_user_id()
        )

    data = record_schema.load(payload)

    if not is_admin():
        if data["user_id"] != get_current_user_id():
            return error_response(
                "not_found",
                "User not found",
                404
            )

    user = db.session.get(
        User,
        data["user_id"]
    )

    if user is None:
        return error_response(
            "not_found",
            "User not found",
            404
        )

    category = db.session.get(
        Category,
        data["category_id"]
    )

    if category is None:
        return error_response(
            "not_found",
            "Category not found",
            404
        )

    if (
        category.user_id is not None
        and category.user_id != user.id
    ):
        if not is_admin():
            return error_response(
                "not_found",
                "Category not found",
                404
            )

        return error_response(
            "invalid_request",
            "Category does not belong to record owner",
            400
        )

    record = Record(**data)

    db.session.add(record)
    db.session.commit()

    return jsonify(record_schema.dump(record)), 201


@app.get("/record/<int:record_id>")
@roles_required("user", "auditor", "admin")
def get_record(record_id):

    record = db.session.get(
        Record,
        record_id
    )

    if record is None:
        return error_response(
            "not_found",
            "Record not found",
            404
        )

    if not is_admin() and not is_auditor():
        if record.user_id != get_current_user_id():
            return error_response(
                "not_found",
                "Record not found",
                404
            )

    return jsonify(record_schema.dump(record)), 200


@app.delete("/record/<int:record_id>")
@roles_required("user", "admin")
def delete_record(record_id):

    record = db.session.get(
        Record,
        record_id
    )

    if record is None:
        return error_response(
            "not_found",
            "Record not found",
            404
        )

    if not is_admin():
        if record.user_id != get_current_user_id():
            return error_response(
                "not_found",
                "Record not found",
                404
            )

    db.session.delete(record)
    db.session.commit()

    return "", 204


@app.get("/record")
@roles_required("user", "auditor", "admin")
def get_records():

    params = request.args.to_dict()

    if not params:
        filters = {}
    else:
        filters = record_filter_schema.load(params)

    query = Record.query

    if not is_admin() and not is_auditor():

        current_user_id = get_current_user_id()

        if (
            "user_id" in filters
            and filters["user_id"] != current_user_id
        ):
            return error_response(
                "not_found",
                "User not found",
                404
            )

        query = query.filter_by(
            user_id=current_user_id
        )

    elif "user_id" in filters:

        query = query.filter_by(
            user_id=filters["user_id"]
        )

    if "category_id" in filters:

        category = db.session.get(
            Category,
            filters["category_id"]
        )

        if category is None:
            return error_response(
                "not_found",
                "Category not found",
                404
            )

        if not is_admin() and not is_auditor():

            if (
                category.user_id is not None
                and category.user_id != get_current_user_id()
            ):
                return error_response(
                    "not_found",
                    "Category not found",
                    404
                )

        query = query.filter_by(
            category_id=filters["category_id"]
        )

    records = query.order_by(Record.id).all()

    return jsonify(records_schema.dump(records)), 200


# =========================
# APPLICATION START
# =========================


# =========================
# HEALTH CHECK
# =========================

@app.get("/healthz/live")
def health_live():
    return jsonify({
        "status": "alive",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.get("/healthz/ready")
def health_ready():
    try:
        db.session.execute(text("SELECT 1"))

        return jsonify({
            "status": "ready",
            "database": "connected"
        }), 200

    except SQLAlchemyError:
        db.session.rollback()

        return jsonify({
            "status": "not_ready",
            "database": "unavailable"
        }), 503


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5001,
        debug=False
    )
