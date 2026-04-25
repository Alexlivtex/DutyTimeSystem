import os


class Config:
    # 数据库配置
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_USER = os.environ.get('DB_USER', 'your_username')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'your_password')
    DB_NAME = os.environ.get('DB_NAME', 'attendance_db')

    # Flask配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here')
    DEBUG = False

    # 其他配置
    JSON_AS_ASCII = False  # 支持中文