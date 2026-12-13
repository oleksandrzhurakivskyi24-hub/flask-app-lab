from datetime import datetime

from app import db


post_tags = db.Table(
    "post_tags",
    db.Column("post_id", db.Integer, db.ForeignKey("post.id"), primary_key=True),
    db.Column("tag_id", db.Integer, db.ForeignKey("tags.id"), primary_key=True),
)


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
    tags = db.relationship("Tag", secondary=post_tags, back_populates="posts")
    image = db.mapped_column(db.String(255))
    likes = db.relationship("Like", back_populates="post", cascade="all, delete-orphan")
    comments = db.relationship("Comment", back_populates="post", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Post {self.title!r}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.mapped_column(db.Integer, primary_key=True)
    name = db.mapped_column(db.String(50), nullable=False, unique=True)
    posts = db.relationship("Post", secondary=post_tags, back_populates="tags")

    def __repr__(self):
        return f"<Tag {self.name!r}>"


class Like(db.Model):
    __tablename__ = "likes"
    id = db.mapped_column(db.Integer, primary_key=True)
    user_id = db.mapped_column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    post_id = db.mapped_column(db.Integer, db.ForeignKey("post.id", ondelete="CASCADE"), nullable=False)
    created_at = db.mapped_column(db.DateTime, default=datetime.utcnow, nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", "post_id", name="uq_like_user_post"),)
    user = db.relationship("User")
    post = db.relationship("Post", back_populates="likes")


class Comment(db.Model):
    __tablename__ = "comments"
    id = db.mapped_column(db.Integer, primary_key=True)
    content = db.mapped_column(db.String(2000), nullable=False)
    created_at = db.mapped_column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.mapped_column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    user_id = db.mapped_column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    post_id = db.mapped_column(db.Integer, db.ForeignKey("post.id", ondelete="CASCADE"), nullable=False)
    user = db.relationship("User")
    post = db.relationship("Post", back_populates="comments")
