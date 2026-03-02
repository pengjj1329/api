from flask import Flask
from flask_cors import CORS
from .database import db
from .routes import init_routes
from .config import load_db_config

def create_app():
    """
    创建并返回 Flask 应用。
    读取 db_config.json，配置 SQLAlchemy，初始化 db 并注册路由。
    """
    app = Flask(__name__)
    CORS(app)

    # 读取数据库配置（db_config.json）
    db_cfg = load_db_config()

    user = db_cfg["user"]
    password = db_cfg["password"]
    host = db_cfg["host"]
    port = db_cfg.get("port", 3306)
    database = db_cfg["database"]

    # 拼装 SQLAlchemy URI（使用 pymysql 驱动）
    app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # 初始化数据库对象
    db.init_app(app)

    # 注册路由（在 init_routes 中把蓝图或路由函数注册到 app）
    init_routes(app)

    return app