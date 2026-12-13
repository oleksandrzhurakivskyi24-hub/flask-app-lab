from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DateTimeLocalField,
    SelectField,
    SelectMultipleField,
    StringField,
)
from wtforms import SubmitField, TextAreaField
from wtforms import FileField
from flask_wtf.file import FileAllowed
from wtforms.validators import DataRequired, Length


CATEGORY_CHOICES = [
    ("news", "Новина"),
    ("publication", "Публікація"),
    ("tech", "Технології"),
    ("other", "Інше"),
]


class PostForm(FlaskForm):
    title = StringField(
        "Заголовок",
        validators=[
            DataRequired(message="Введіть заголовок."),
            Length(max=150, message="Заголовок має містити не більше 150 символів."),
        ],
    )
    content = TextAreaField(
        "Текст поста",
        validators=[DataRequired(message="Введіть текст поста.")],
    )
    enabled = BooleanField("Показувати пост", default=True)
    publish_date = DateTimeLocalField(
        "Дата та час публікації",
        format="%Y-%m-%dT%H:%M",
        default=datetime.utcnow,
        validators=[DataRequired(message="Оберіть дату та час публікації.")],
    )
    category = SelectField(
        "Категорія",
        choices=CATEGORY_CHOICES,
        validators=[DataRequired(message="Оберіть категорію.")],
    )
    author_id = SelectField(
        "Автор",
        coerce=int,
        validators=[DataRequired(message="Оберіть автора.")],
    )
    tags = SelectMultipleField("Теги", coerce=int)
    image = FileField("Зображення", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Дозволені PNG, JPG, JPEG та WEBP.")])
    submit = SubmitField("Зберегти")


class DeletePostForm(FlaskForm):
    pass


class CommentForm(FlaskForm):
    content = TextAreaField("Коментар", validators=[DataRequired(), Length(max=2000)])
    submit = SubmitField("Надіслати")
