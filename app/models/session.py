from datetime import datetime
from ..database import db

# 与 create_session_table.py 保持字段和表名一致
class Session(db.Model):
    __tablename__ = "tls_session1211"

    session_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    src_ip = db.Column(db.String(45), nullable=False)
    src_port = db.Column(db.Integer, nullable=False)
    dst_ip = db.Column(db.String(45), nullable=False)
    dst_port = db.Column(db.Integer, nullable=False)
    client_random = db.Column(db.String(128))
    tls_version = db.Column(db.String(20))
    ciphersuite = db.Column(db.String(50))
    # decrypt_time 在建表脚本里是 TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    decrypt_time = db.Column(db.DateTime, default=datetime.utcnow)
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    session_duration = db.Column(db.Integer, nullable=True)

    # 流量统计字段
    cipher_packet_name = db.Column(db.String(255))
    upstream_bytes = db.Column(db.BigInteger, default=0)
    upstream_packets = db.Column(db.Integer, default=0)
    downstream_bytes = db.Column(db.BigInteger, default=0)
    downstream_packets = db.Column(db.Integer, default=0)

    # TLS 密钥字段（按你的脚本）
    masterkey = db.Column(db.String(96))
    client_handshake_secret = db.Column(db.String(96))
    server_handshake_secret = db.Column(db.String(96))
    client_traffic_secret = db.Column(db.String(96))
    server_traffic_secret = db.Column(db.String(96))
    exporter_secret = db.Column(db.String(96))

    def to_dict(self, include_secrets=False):
        """
        转为 dict。默认不包含密钥字段（安全）。
        字段名与建表脚本一致。
        """
        d = {
            "session_id": self.session_id,
            "src_ip": self.src_ip,
            "src_port": self.src_port,
            "dst_ip": self.dst_ip,
            "dst_port": self.dst_port,
            "client_random": self.client_random,
            "tls_version": self.tls_version,
            "ciphersuite": self.ciphersuite,
            "decrypt_time": self.decrypt_time.isoformat() if self.decrypt_time else None,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "session_duration": self.session_duration,
            "cipher_packet_name": self.cipher_packet_name,
            "upstream_bytes": int(self.upstream_bytes or 0),
            "upstream_packets": int(self.upstream_packets or 0),
            "downstream_bytes": int(self.downstream_bytes or 0),
            "downstream_packets": int(self.downstream_packets or 0),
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