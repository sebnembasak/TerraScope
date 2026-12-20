"""WSGI entry point, e.g. ``gunicorn wsgi:app`` or ``flask --app wsgi run``."""

from main import create_app

app = create_app()
