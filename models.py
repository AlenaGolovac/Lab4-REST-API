
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


# Модель користувача
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user",
        server_default="user"
    )

    categories = db.relationship(
        "Category",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    records = db.relationship(
        "Record",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    __table_args__ = (
        db.UniqueConstraint(
            "name",
            name="uq_users_name"
        ),
        db.CheckConstraint(
            "role IN ('user', 'auditor', 'admin')",
            name="check_valid_user_role"
        ),
    )


# Модель категорії витрат
class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

    # NULL — глобальна категорія
    # user_id — персональна категорія
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    user = db.relationship(
        "User",
        back_populates="categories"
    )

    records = db.relationship(
        "Record",
        back_populates="category",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


# Модель запису про витрати
class Record(db.Model):
    __tablename__ = "records"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    category_id = db.Column(
        db.Integer,
        db.ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    user = db.relationship(
        "User",
        back_populates="records"
    )

    category = db.relationship(
        "Category",
        back_populates="records"
    )

    __table_args__ = (
        db.CheckConstraint(
            "amount > 0",
            name="check_positive_amount"
        ),
    )
