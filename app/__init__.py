
import os
from flask import Flask
from app.models import init_db
from app.routes import main


def create_app():
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY",
        "findit-development-key-change-before-deployment"
    )

    init_db()
    app.register_blueprint(main)

    return app
