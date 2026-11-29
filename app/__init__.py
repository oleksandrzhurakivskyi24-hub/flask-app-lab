import os

from flask import Blueprint, Flask, render_template
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
main_bp = Blueprint("main", __name__)


def create_app(config_name="development"):
    """Create and configure a Flask application instance."""
    from app.config import config_by_name

    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    config_class = config_by_name.get(config_name, config_by_name["development"])
    app.config.from_object(config_class)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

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

    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("404.html"), 404

    return app
