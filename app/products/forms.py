from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    DecimalField,
    SelectField,
    IntegerField,
    FileField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Length,
    NumberRange,
    Optional,
)
from flask_wtf.file import FileAllowed


CATEGORY_CHOICES = [
    ("electronics", "Електроніка"),
    ("clothing", "Одяг"),
    ("books", "Книги"),
    ("home", "Для дому"),
]


class ProductForm(FlaskForm):
    name = StringField(
        "Назва товару",
        validators=[
            DataRequired(message="Введіть назву товару."),
            Length(min=3, max=100, message="Назва має містити від 3 до 100 символів."),
        ],
    )

    content = TextAreaField(
        "Опис",
        validators=[
            DataRequired(message="Введіть опис товару."),
            Length(min=5, max=5000, message="Опис має містити від 5 до 5000 символів."),
        ],
    )

    price = DecimalField(
        "Ціна",
        places=2,
        validators=[
            DataRequired(message="Введіть ціну."),
            NumberRange(min=0.01, message="Ціна має бути більшою за нуль."),
        ],
    )

    category = SelectField(
        "Категорія",
        choices=CATEGORY_CHOICES,
        validators=[DataRequired(message="Оберіть категорію.")],
    )

    quantity = IntegerField(
        "Кількість",
        validators=[
            DataRequired(message="Введіть кількість."),
            NumberRange(min=0, message="Кількість не може бути від'ємною."),
        ],
    )

    image = FileField(
        "Зображення товару (PNG, JPG, JPEG)",
        validators=[
            Optional(),
            FileAllowed(
                ["png", "jpg", "jpeg"],
                "Дозволені лише PNG, JPG та JPEG.",
            ),
        ],
    )

    submit = SubmitField("Зберегти товар")


class DeleteProductForm(FlaskForm):
    """CSRF-захист форми видалення товару."""
    pass
