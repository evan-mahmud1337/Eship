"""Entry point for cPanel "Setup Python App" (Phusion Passenger).

In cPanel set: Application root = this folder, Startup file = passenger_wsgi.py,
Entry point = application.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from config.wsgi import application  # noqa: E402,F401
