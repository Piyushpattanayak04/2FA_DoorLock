import logging
import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

from config.settings import get_settings
from routes.access_routes import access_bp
from routes.auth_routes import auth_bp
from routes.device_routes import device_bp
from routes.logs_routes import logs_bp
from routes.otp_routes import otp_bp
from routes.user_routes import user_bp


load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__)

    # Allow frontend clients to call the API in development.
    CORS(app)

    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(device_bp)
    app.register_blueprint(otp_bp)
    app.register_blueprint(access_bp)
    app.register_blueprint(logs_bp)

    @app.get("/health")
    def health_check():
        return {"status": "ok"}, 200

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
