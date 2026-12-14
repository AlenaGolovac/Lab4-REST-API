
from decimal import Decimal
from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError
)


# Схема користувача
class UserSchema(Schema):
    id = fields.Integer(dump_only=True)

    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100)
    )

    role = fields.String(dump_only=True)


# Схема реєстрації
class RegisterSchema(Schema):
    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100)
    )

    password = fields.String(
        required=True,
        load_only=True,
        validate=validate.Length(min=8, max=128)
    )


# Схема входу
class LoginSchema(Schema):
    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100)
    )

    password = fields.String(
        required=True,
        load_only=True,
        validate=validate.Length(min=1, max=128)
    )


# Схема зміни ролі
class RoleSchema(Schema):
    role = fields.String(
        required=True,
        validate=validate.OneOf(
            ["user", "auditor", "admin"]
        )
    )


# Схема категорії
class CategorySchema(Schema):
    id = fields.Integer(dump_only=True)

    name = fields.String(
        required=True,
        validate=validate.Length(min=1, max=100)
    )

    # NULL — глобальна категорія
    # user_id — персональна категорія
    user_id = fields.Integer(
        strict=True,
        allow_none=True,
        load_default=None,
        validate=validate.Range(min=1)
    )


# Схема запису про витрати
class RecordSchema(Schema):
    id = fields.Integer(dump_only=True)

    user_id = fields.Integer(
        required=True,
        strict=True,
        validate=validate.Range(min=1)
    )

    category_id = fields.Integer(
        required=True,
        strict=True,
        validate=validate.Range(min=1)
    )

    amount = fields.Decimal(
        required=True,
        places=2,
        as_string=True,
        allow_nan=False,
        validate=validate.Range(
            min=Decimal("0.01"),
            max=Decimal("9999999999.99")
        )
    )

    created_at = fields.DateTime(dump_only=True)


# Схема параметрів фільтрації записів
class RecordFilterSchema(Schema):
    user_id = fields.Integer(
        validate=validate.Range(min=1)
    )

    category_id = fields.Integer(
        validate=validate.Range(min=1)
    )

    @validates_schema
    def validate_filters(self, data, **kwargs):
        if "user_id" not in data and "category_id" not in data:
            raise ValidationError(
                "At least one query parameter "
                "('user_id' or 'category_id') "
                "is required for filtration"
            )


# Схема перегляду доступних категорій
class CategoryFilterSchema(Schema):
    user_id = fields.Integer(
        validate=validate.Range(min=1)
    )


# Об'єкти схем
user_schema = UserSchema()
users_schema = UserSchema(many=True)

register_schema = RegisterSchema()
login_schema = LoginSchema()
role_schema = RoleSchema()

category_schema = CategorySchema()
categories_schema = CategorySchema(many=True)

record_schema = RecordSchema()
records_schema = RecordSchema(many=True)

record_filter_schema = RecordFilterSchema()
category_filter_schema = CategoryFilterSchema()
