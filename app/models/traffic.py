from datetime import datetime
from ..database import db

class Traffic(db.Model):
    __tablename__ = "tls_traffic1211"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    session_id = db.Column(db.Integer, nullable=False, index=True)
    src_ip = db.Column(db.String(45), nullable=False)
    src_port = db.Column(db.Integer, nullable=False)
    dst_ip = db.Column(db.String(45), nullable=False)
    dst_port = db.Column(db.Integer, nullable=False)
    # 建表脚本使用 TIMESTAMP(6) DEFAULT CURRENT_TIMESTAMP(6)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    direction = db.Column(db.Enum("client_to_server", "server_to_client"), nullable=False)
    seq = db.Column(db.BigInteger, nullable=False)
    plaintext = db.Column(db.Text)

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "src_ip": self.src_ip,
            "src_port": self.src_port,
            "dst_ip": self.dst_ip,
            "dst_port": self.dst_port,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "direction": self.direction,
            "seq": int(self.seq) if self.seq is not None else None,
            "plaintext": self.plaintext
        }