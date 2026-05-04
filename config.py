import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "gestclinic-dev"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///gestclinic.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False