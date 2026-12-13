from app import bcrypt, db
from flask_login import UserMixin


follows = db.Table(
    "follows",
    db.Column("follower_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("followed_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.CheckConstraint("follower_id != followed_id", name="no_self_follow"),
)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.mapped_column(db.Integer, primary_key=True)
    username = db.mapped_column(db.String(80), nullable=False, unique=True)
    email = db.mapped_column(db.String(120), nullable=False, unique=True)
    password = db.mapped_column(db.String(255), nullable=False)
    bio = db.mapped_column(db.String(500), nullable=False, default="")
    avatar = db.mapped_column(db.String(255))
    is_admin = db.mapped_column(db.Boolean, nullable=False, default=False)
    email_notifications = db.mapped_column(db.Boolean, nullable=False, default=True)
    posts = db.relationship("Post", back_populates="author")
    following = db.relationship(
        "User", secondary=follows,
        primaryjoin=id == follows.c.follower_id,
        secondaryjoin=id == follows.c.followed_id,
        back_populates="followers",
    )
    followers = db.relationship(
        "User", secondary=follows,
        primaryjoin=id == follows.c.followed_id,
        secondaryjoin=id == follows.c.follower_id,
        back_populates="following",
    )

    @property
    def is_active(self):
        return True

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
