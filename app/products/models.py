from __future__ import annotations

from sqlalchemy import Boolean, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app import db


class Category(db.Model):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    products: Mapped[list[Product]] = relationship(
        back_populates="category",
    )

    def __repr__(self):
        return f"<Category {self.name!r}>"


class Product(db.Model):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    category_id: Mapped[int | None] = mapped_column(
        db.ForeignKey("categories.id"),
        nullable=True,
    )
    category: Mapped[Category | None] = relationship(
        back_populates="products",
    )

    def __repr__(self):
        return f"<Product {self.name!r}: {self.price}>"
