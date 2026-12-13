import os

from flask import Blueprint, Flask, render_template
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_wtf.csrf import generate_csrf
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData

metadata = MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)
db = SQLAlchemy(metadata=metadata)
migrate = Migrate()
bcrypt = Bcrypt()
login_manager = LoginManager()
main_bp = Blueprint("main", __name__)


def create_app(config_name="development"):
    """Create and configure a Flask application instance."""
    from app.config import config_by_name

    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    config_class = config_by_name.get(config_name, config_by_name["development"])
    app.config.from_object(config_class)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
    app.config["SQLALCHEMY_ECHO"] = config_name == "development"

    bcrypt.init_app(app)
    login_manager.login_view = "users.login"
    login_manager.login_message = "Спочатку увійдіть у систему."
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)

    from app import views
    from app.users import user_bp
    from app.products import products_bp
    from app.posts import post_bp
    from app.posts import models  # Register ORM models in SQLAlchemy metadata.

    app.register_blueprint(main_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(post_bp)

    @app.context_processor
    def inject_csrf_token():
        return {"csrf_token": generate_csrf}

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html"), 404

    return app
