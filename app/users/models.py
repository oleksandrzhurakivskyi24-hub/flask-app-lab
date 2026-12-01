from app import db


class User(db.Model):
    __tablename__ = "users"

    id = db.mapped_column(db.Integer, primary_key=True)
    username = db.mapped_column(db.String(80), nullable=False, unique=True)
    email = db.mapped_column(db.String(120), nullable=False, unique=True)
    password = db.mapped_column(db.String(255), nullable=False)
    posts = db.relationship("Post", back_populates="author")

    def __repr__(self):
        return f"<User {self.username!r}>"
