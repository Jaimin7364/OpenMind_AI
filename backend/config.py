"""Environment-backed application settings."""

import os

APP_NAME = "OpenMind AI"
APP_VERSION = "0.1.0"
APP_ENV = os.getenv("APP_ENV", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
