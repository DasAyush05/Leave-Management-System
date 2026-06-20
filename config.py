import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = "leave_management_secret_key_2026"

    SQLALCHEMY_DATABASE_URI = "sqlite:///leave.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

    MAX_CONTENT_LENGTH = 2 * 1024 * 1024

    ALLOWED_EXTENSIONS = {"pdf"}