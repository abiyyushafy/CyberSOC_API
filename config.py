import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY",
        SECRET_KEY
    )

    JWT_ACCESS_TOKEN_EXPIRES = 900
    JWT_REFRESH_TOKEN_EXPIRES = 2592000

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///cybersoc.db"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
