#!/usr/bin/env python3
"""
插入示例数据（10 条会话，每条含密钥字段，并为每条插入一条流量记录，以及在 tls_keys 表插入密钥记录）
运行:
    python insert_sample_data.py
"""
from app import create_app
from app.database import db
from app.models.session import Session
from app.models.traffic import Traffic
from app.models.keys import TLSKey
from datetime import datetime, timedelta, timezone
import random

def make_hex(n):
    return ''.join(random.choice('0123456789abcdef') for _ in range(n))

def create_sample_data():
    app = create_app()
    with app.app_context():
        # 若想清空旧数据，可取消下面注释（慎用）
        # db.session.query(Traffic).delete()
        # db.session.query(Session).delete()
        # db.session.query(TLSKey).delete()
        # db.session.commit()

        inserted_sessions = []
        now = datetime.now(timezone.utc)
        for i in range(1, 11):
            src_ip = f"192.168.1.{100 + i}"
            dst_ip = f"93.184.216.{34 + (i % 5)}"
            src_port = 10000 + i
            dst_port = 443
            client_random = f"clientrand{i:02d}{make_hex(8)}"
            tls_version = "1.3" if (i % 2 == 0) else "1.2"
            ciphers = [
                "TLS_AES_128_GCM_SHA256",
                "TLS_AES_256_GCM_SHA384",
                "TLS_CHACHA20_POLY1305_SHA256",
                "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256",
                "TLS_RSA_WITH_AES_128_CBC_SHA"
            ]
            ciphersuite = ciphers[i % len(ciphers)]
            start_time = now - timedelta(minutes=5 * i)
            end_time = start_time + timedelta(seconds=60 * (i + 1))
            session_duration = int((end_time - start_time).total_seconds())

            masterkey = make_hex(64)
            client_handshake_secret = make_hex(48)
            server_handshake_secret = make_hex(48)
            client_traffic_secret = make_hex(48)
            server_traffic_secret = make_hex(48)
            exporter_secret = make_hex(48)

            s = Session(
                src_ip=src_ip,
                src_port=src_port,
                dst_ip=dst_ip,
                dst_port=dst_port,
                client_random=client_random,
                tls_version=tls_version,
                ciphersuite=ciphersuite,
                decrypt_time=now,
                start_time=start_time,
                end_time=end_time,
                session_duration=session_duration,
                cipher_packet_name=f"cipher_pkt_{i}",
                upstream_bytes=1000 * i,
                upstream_packets=10 * i,
                downstream_bytes=2000 * i,
                downstream_packets=20 * i,
                masterkey=masterkey,
                client_handshake_secret=client_handshake_secret,
                server_handshake_secret=server_handshake_secret,
                client_traffic_secret=client_traffic_secret,
                server_traffic_secret=server_traffic_secret,
                exporter_secret=exporter_secret
            )
            db.session.add(s)
            db.session.flush()  # 获得 s.session_id

            t = Traffic(
                session_id=s.session_id,
                src_ip=src_ip,
                src_port=src_port,
                dst_ip=dst_ip,
                dst_port=dst_port,
                timestamp=start_time + timedelta(seconds=10),
                direction="client_to_server",
                seq=1 + i,
                plaintext=f"48656c6c6f-{i}"
            )
            db.session.add(t)

            # 插入或更新 keys 表（注意：keys 表可能在另一个数据库/schema）
            key = TLSKey(
                client_random=client_random,
                version="1.3" if tls_version.startswith("1.3") else "1.2",
                masterkey=masterkey,
                client_handshake_secret=client_handshake_secret,
                server_handshake_secret=server_handshake_secret,
                client_traffic_secret=client_traffic_secret,
                server_traffic_secret=server_traffic_secret,
                exporter_secret=exporter_secret
            )
            db.session.merge(key)

            inserted_sessions.append(s)

        db.session.commit()
        print(f"已插入 {len(inserted_sessions)} 条会话记录（包含密钥）以及相应的流量记录。")
        print("示例 session_ids:", [s.session_id for s in inserted_sessions])

if __name__ == "__main__":
    create_sample_data()