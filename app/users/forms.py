from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField, TextAreaField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from wtforms import FileField
from flask_wtf.file import FileAllowed

from app import db
from app.users.models import User


class RegistrationForm(FlaskForm):
    username = StringField(
        "Ім'я користувача",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired(message="Введіть ім'я користувача."),
            Length(min=3, max=80, message="Ім'я має містити від 3 до 80 символів."),
        ],
    )
    email = StringField(
        "Електронна пошта",
        filters=[lambda value: value.strip().lower() if value else value],
        validators=[
            DataRequired(message="Введіть електронну пошту."),
            Email(message="Введіть коректну електронну пошту."),
            Length(max=120, message="Електронна пошта задовга."),
        ],
    )
    password = PasswordField(
        "Пароль",
        validators=[
            DataRequired(message="Введіть пароль."),
            Length(min=8, message="Пароль має містити щонайменше 8 символів."),
        ],
    )
    confirm_password = PasswordField(
        "Підтвердіть пароль",
        validators=[
            DataRequired(message="Підтвердіть пароль."),
            EqualTo("password", message="Паролі мають збігатися."),
        ],
    )
    submit = SubmitField("Зареєструватися")

    def validate_username(self, field):
        existing_user = db.session.scalar(
            db.select(User.id).where(User.username == field.data)
        )
        if existing_user is not None:
            raise ValidationError("Це ім'я користувача вже зайняте.")

    def validate_email(self, field):
        existing_user = db.session.scalar(
            db.select(User.id).where(User.email == field.data)
        )
        if existing_user is not None:
            raise ValidationError("Ця електронна пошта вже зареєстрована.")


class ProfileForm(FlaskForm):
    username = StringField("Ім’я користувача", validators=[DataRequired(), Length(min=3, max=80)])
    bio = TextAreaField("Про себе", validators=[Length(max=500)])
    email_notifications = BooleanField("Отримувати email-сповіщення")
    avatar = FileField("Фото профілю", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Дозволені PNG, JPG, JPEG та WEBP.")])
    submit = SubmitField("Зберегти профіль")
