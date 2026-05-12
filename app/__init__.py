import os
from flask import Flask, render_template
from .config import config
from .extensions import db, login_manager
from .exceptions import AppError


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "default")

    app = Flask(__name__, template_folder="../templates")
    app.config.from_object(config[config_name])

    # Initialise extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Log in to save this trip."
    login_manager.login_message_category = "info"

    # User loader
    from .models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Create DB tables
    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()

    # Register blueprints
    from .blueprints.main import main_bp
    from .blueprints.auth import auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    # Error handlers
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return render_template("error.html", code=e.status_code, message=e.message), e.status_code

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("500.html"), 500

    return app
