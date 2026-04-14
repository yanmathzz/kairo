import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'kairo-dev-secret-change-in-production')

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{os.path.join(BASE_DIR, "kairo.db")}',
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Flash message categories
    FLASH_MESSAGES = True
