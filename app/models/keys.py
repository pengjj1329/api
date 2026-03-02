from datetime import datetime, timezone
from ..database import db

# 尝试从配置文件读取 keys 所在的数据库（schema）和���名，
# 如果读取失败则使用默认值（表名 tls_keys1211，schema 为空 - 即当前数据库）。
try:
    from ..config import load_db_config
    _cfg = load_db_config()
    KEYS_SCHEMA = _cfg.get("keys_database") or _cfg.get("keys_db") or None
    KEYS_TABLE = _cfg.get("keys_table") or "tls_keys1211"
except Exception:
    KEYS_SCHEMA = None
    KEYS_TABLE = "tls_keys1211"

class TLSKey(db.Model):
    # 如果 keys 在另一个数据库（MySQL 中即 schema），设置 __table_args__ 指定 schema
    __tablename__ = KEYS_TABLE
    __table_args__ = ({"schema": KEYS_SCHEMA} if KEYS_SCHEMA else {})

    client_random = db.Column(db.String(64), primary_key=True)
    version = db.Column(db.Enum("1.2", "1.3"))
    masterkey = db.Column(db.String(96))
    client_handshake_secret = db.Column(db.String(96))
    server_handshake_secret = db.Column(db.String(96))
    client_traffic_secret = db.Column(db.String(96))
    server_traffic_secret = db.Column(db.String(96))
    exporter_secret = db.Column(db.String(96))
    created_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_time = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self, include_secrets=True):
        d = {
            "client_random": self.client_random,
            "version": self.version,
            "created_time": self.created_time.isoformat() if self.created_time else None,
            "updated_time": self.updated_time.isoformat() if self.updated_time else None,
        }
        if include_secrets:
            d.update({
                "masterkey": self.masterkey,
                "client_handshake_secret": self.client_handshake_secret,
                "server_handshake_secret": self.server_handshake_secret,
                "client_traffic_secret": self.client_traffic_secret,
                "server_traffic_secret": self.server_traffic_secret,
                "exporter_secret": self.exporter_secret,
            })
        return d