from flask import Blueprint
from app import db, login_manager

user_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/users",
    template_folder="templates",
)

from app.users.models import User


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


from app.users import views
