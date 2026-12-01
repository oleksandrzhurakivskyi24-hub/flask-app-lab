from app import bcrypt, db
from flask_login import UserMixin


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.mapped_column(db.Integer, primary_key=True)
    username = db.mapped_column(db.String(80), nullable=False, unique=True)
    email = db.mapped_column(db.String(120), nullable=False, unique=True)
    password = db.mapped_column(db.String(255), nullable=False)
    posts = db.relationship("Post", back_populates="author")

    def set_password(self, raw_password):
        self.password = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password):
        try:
            return bcrypt.check_password_hash(self.password, raw_password)
        except ValueError:
            # Older demo users may still have plain-text passwords in SQLite.
            return False

    def __repr__(self):
        return f"<User {self.username!r}>"
