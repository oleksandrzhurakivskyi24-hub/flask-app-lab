from datetime import datetime

from app import db


class Post(db.Model):
    id = db.mapped_column(db.Integer, primary_key=True)
    title = db.mapped_column(db.String(150), nullable=False)
    content = db.mapped_column(db.Text, nullable=False)
    posted = db.mapped_column(db.DateTime, default=datetime.utcnow)
    category = db.mapped_column(
        db.Enum(
            "news",
            "publication",
            "tech",
            "other",
            name="post_category",
            native_enum=False,
        ),
    )
    is_active = db.mapped_column(db.Boolean, default=True)
    author_id = db.mapped_column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
    )
    author = db.relationship("User", back_populates="posts")

    def __repr__(self):
        return f"<Post {self.title!r}>"
