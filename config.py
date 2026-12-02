import os

class Config:
    SECRET_KEY = "sara-film-secret-2024"
    
    # مسیر دیتابیس
    basedir = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'sara_film.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # مسیر آپلود عکس‌ها (درست برای ویندوز)
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024