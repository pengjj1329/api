#!/usr/bin/env python3
"""
灵活的TLS密钥存储工具 - 按配置创建数据库和表
用法：python create_custom_tls_table.py --config tls_keys_config.json
"""

import json
import pymysql
import argparse
import re
import sys
from typing import Dict  # 添加这行导入

def load_config(config_path: str) -> Dict:
    """加载并验证数据库配置"""
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"配置文件 {config_path} 不存在")
    except json.JSONDecodeError:
        raise ValueError("配置文件格式错误，必须为合法JSON")

    # 必须字段列表
    required_fields = ['host', 'port', 'db_user', 'db_password', 'db_name', 'table_name']
    missing = [f for f in required_fields if f not in config]
    if missing:
        raise ValueError(f"缺少必要字段: {', '.join(missing)}")
    
    # 验证数据库名和表名格式
    if not re.match(r'^[\w]+$', config['db_name']):
        raise ValueError("数据库名只能包含字母、数字和下划线")
    if not re.match(r'^[\w]+$', config['table_name']):
        raise ValueError("表名只能包含字母、数字和下划线")
    
    return config

def generate_table_sql(db_name: str, table_name: str) -> str:
    """生成动态的创建表SQL语句"""
    return f"""
    CREATE TABLE IF NOT EXISTS `{db_name}`.`{table_name}` (
        client_random VARCHAR(64) PRIMARY KEY COMMENT '客户端随机数 (唯一标识)',
        version ENUM('1.2', '1.3') NOT NULL COMMENT 'TLS协议版本',
        masterkey VARCHAR(96) COMMENT '主密钥(TLS 1.2)',
        client_handshake_secret VARCHAR(96) COMMENT '客户端握手密钥(TLS 1.3)',
        server_handshake_secret VARCHAR(96) COMMENT '服务端握手密钥(TLS 1.3)',
        client_traffic_secret VARCHAR(96) COMMENT '客户端流量密钥(TLS 1.3)',
        server_traffic_secret VARCHAR(96) COMMENT '服务端流量密钥(TLS 1.3)',
        exporter_secret VARCHAR(96) COMMENT '导出密钥(TLS 1.3)',
        created_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
        updated_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最后更新时间'
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='TLS会话密钥存储表';
    """

def ensure_database_exists(db_config: Dict):
    """确保数据库存在，不存在则创建"""
    try:
        # 基础连接配置（不包含数据库名）
        base_conn_config = {
            'host': db_config['host'],
            'port': db_config['port'],
            'user': db_config['db_user'],
            'password': db_config['db_password'],
            'charset': 'utf8mb4'
        }
        
        # 获取数据库名和表名
        db_name = db_config['db_name']
        table_name = db_config['table_name']
        
        # 连接到MySQL服务器（不指定数据库）
        conn = pymysql.connect(**base_conn_config)
        
        with conn.cursor() as cursor:
            # 检查数据库是否存在
            cursor.execute(f"SHOW DATABASES LIKE '{db_name}'")
            if cursor.fetchone() is None:
                print(f"数据库 '{db_name}' 不存在，正在创建...")
                cursor.execute(f"CREATE DATABASE `{db_name}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                conn.commit()
                print(f"数据库 '{db_name}' 创建成功")
            else:
                print(f"数据库 '{db_name}' 已存在")
                
    except pymysql.err.OperationalError as e:
        raise RuntimeError(f"数据库连接失败: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            conn.close()

def create_table(db_config: Dict):
    """执行建表操作"""
    try:
        # 获取数据库名和表名
        db_name = db_config['db_name']
        table_name = db_config['table_name']
        
        # 基础连接配置
        base_conn_config = {
            'host': db_config['host'],
            'port': db_config['port'],
            'user': db_config['db_user'],
            'password': db_config['db_password'],
            'charset': 'utf8mb4'
        }
        
        # 连接到MySQL服务器并选择数据库
        conn = pymysql.connect(database=db_name, **base_conn_config)
        
        # 生成动态SQL语句
        create_table_sql = generate_table_sql(db_name, table_name)
        
        with conn.cursor() as cursor:
            # 创建表
            cursor.execute(create_table_sql)
            print(f"表 '{table_name}' 创建成功")
            
            # 验证表是否存在
            cursor.execute(f"SHOW TABLES IN `{db_name}` LIKE '{table_name}'")
            if cursor.fetchone():
                print(f"验证通过: '{table_name}' 表已存在于 '{db_name}' 数据库中")
            else:
                raise RuntimeError(f"表创建后验证失败")
                
        conn.commit()
        
    except pymysql.err.OperationalError as e:
        raise RuntimeError(f"数据库连接失败: {e}")
    except pymysql.err.ProgrammingError as e:
        if e.args[0] == 1146:  # 表不存在的错误代码
            raise RuntimeError(f"表创建失败，请检查权限")
        else:
            raise RuntimeError(f"SQL执行错误: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            conn.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='创建可配置的TLS密钥存储库和表')
    parser.add_argument('--config', required=True, 
                      help='数据库配置文件路径 (JSON格式)')
    args = parser.parse_args()

    try:
        print(f"正在加载配置: {args.config}")
        config = load_config(args.config)
        
        # 打印配置信息
        db_name = config['db_name']
        table_name = config['table_name']
        host_port = f"{config['host']}:{config['port']}"
        print(f"配置参数: 数据库={db_name}, 表={table_name}, 服务器={host_port}")
        
        print("配置验证通过，开始处理数据库...")
        
        # 确保数据库存在
        ensure_database_exists(config)
        
        # 现在数据库肯定存在了，准备创建表
        print(f"开始创建表 '{table_name}'...")
        create_table(config)
        
        print("=== TLS密钥存储库和表创建成功 ===")
        print(f"数据库: {db_name}")
        print(f"表名: {table_name}")
        print(f"新增时间字段: created_time (创建时间), updated_time (更新时间)")
        print(f"架构已准备就绪，可以开始存储TLS会话密钥")
        
    except Exception as e:
        print(f"\n!!! 错误: {str(e)}")
        print("可能的原因:")
        print("- 数据库用户缺少创建数据库的权限")
        print("- 配置文件中的数据库凭据不正确")
        print("- 网络连接问题")
        sys.exit(1)