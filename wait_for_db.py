#!/usr/bin/env python3
"""
简单的等待 MySQL 可用脚本。
用法: python wait_for_db.py --host db --port 3306 --user root --password 200209
"""
import argparse
import time
import pymysql

def wait(host, port, user, password, retries=30, delay=2):
    for i in range(retries):
        try:
            conn = pymysql.connect(host=host, port=port, user=user, password=password, connect_timeout=5)
            conn.close()
            print(f"[wait_for_db] 已连接到数据库 {host}:{port}")
            return True
        except Exception as e:
            print(f"[wait_for_db] 第 {i+1}/{retries} 次尝试连接失败: {e}")
            time.sleep(delay)
    raise SystemExit(f"[wait_for_db] 无法连接到 {host}:{port}，超时退出")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    wait(args.host, args.port, args.user, args.password)