"""WSGI entry point, e.g. ``gunicorn terrascope.wsgi:app``."""

from terrascope.app import create_app

app = create_app()
