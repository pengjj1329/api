import json
from pathlib import Path
from typing import Dict
import os

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "db_config.json"

def load_db_config(path: str = None) -> Dict:
    """
    读取数据库配置 JSON。默认读取项目根目录下的 db_config.json。
    你也可以通过环境变量 DB_CONFIG 指定其它路径。
    """
    cfg_path = Path(os.environ.get("DB_CONFIG", path or DEFAULT_CONFIG))
    if not cfg_path.exists():
        raise FileNotFoundError(f"数据库配置文件未找到: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as f:
        cfg = json.load(f)
    # 校验常用字段
    required = ["host", "port", "user", "password", "database", "session_table", "traffic_table"]
    missing = [k for k in required if k not in cfg]
    if missing:
        raise ValueError(f"db_config.json 缺少字段: {missing}")
    return cfg