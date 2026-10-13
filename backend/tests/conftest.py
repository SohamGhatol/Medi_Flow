import pytest
import os
import werkzeug

if not hasattr(werkzeug, "__version__"):
    try:
        import importlib.metadata
        werkzeug.__version__ = importlib.metadata.version("werkzeug")
    except Exception:
        werkzeug.__version__ = "3.1.3"

from app import create_app
from config import TestingConfig
from models import db


@pytest.fixture()
def app():
    # If TEST_DATABASE_URL is provided, use it; else fallback to development database or in-memory
    test_db = os.getenv("TEST_DATABASE_URL")
    if test_db:
        TestingConfig.SQLALCHEMY_DATABASE_URI = test_db
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
