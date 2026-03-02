#!/usr/bin/env python3
"""
对话表创建工具 - 根据配置自动创建TLS对话记录表
用法：python create_conversation_table.py --config database_config.json
支持自定义表名，自动创建不存在的数据库
"""

import json
import pymysql
import argparse
import re
from typing import Dict
from datetime import datetime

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

def generate_table_sql(table_name: str) -> str:
    """生成动态的创建TLS对话表SQL语句"""
    # 获取当前时间作为建表时间戳
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    return f"""
CREATE TABLE IF NOT EXISTS `{table_name}` (
    session_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '对话序列号',
    src_ip VARCHAR(45) NOT NULL COMMENT '源IP地址',
    src_port INT UNSIGNED NOT NULL COMMENT '源端口',
    dst_ip VARCHAR(45) NOT NULL COMMENT '目的IP地址', 
    dst_port INT UNSIGNED NOT NULL COMMENT '目的端口',
    client_random VARCHAR(128) COMMENT '客户端随机数',
    tls_version VARCHAR(20) COMMENT 'TLS版本',
    ciphersuite VARCHAR(50) COMMENT '加密套件',
    decrypt_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '记录插入时间（自动生成）',
    start_time TIMESTAMP NULL COMMENT '对话开始时间',
    end_time TIMESTAMP NULL COMMENT '对话结束时间',
    session_duration INT UNSIGNED COMMENT '会话时长（秒）',
    
    -- 流量统计字段
    cipher_packet_name VARCHAR(255) COMMENT '密文数据包名称',
    upstream_bytes BIGINT UNSIGNED DEFAULT 0 COMMENT '上行流量字节数',
    upstream_packets INT UNSIGNED DEFAULT 0 COMMENT '上行包数',
    downstream_bytes BIGINT UNSIGNED DEFAULT 0 COMMENT '下行流量字节数',
    downstream_packets INT UNSIGNED DEFAULT 0 COMMENT '下行包数',
    
    -- TLS 1.2 密钥
    masterkey VARCHAR(96) COMMENT '主密钥(TLS 1.2)',
    
    -- TLS 1.3 密钥
    client_handshake_secret VARCHAR(96) COMMENT '客户端握手密钥(TLS 1.3)',
    server_handshake_secret VARCHAR(96) COMMENT '服务端握手密钥(TLS 1.3)',
    client_traffic_secret VARCHAR(96) COMMENT '客户端流量密钥(TLS 1.3)',
    server_traffic_secret VARCHAR(96) COMMENT '服务端流量密钥(TLS 1.3)',
    exporter_secret VARCHAR(96) COMMENT '导出密钥(TLS 1.3)',
    
    -- 索引
    INDEX idx_src_ip (src_ip),
    INDEX idx_dst_ip (dst_ip),
    INDEX idx_ports (src_port, dst_port),
    INDEX idx_tls_version (tls_version),
    INDEX idx_ciphersuite (ciphersuite),
    INDEX idx_start_time (start_time),
    INDEX idx_end_time (end_time),
    INDEX idx_session_duration (session_duration),
    INDEX idx_upstream_bytes (upstream_bytes),
    INDEX idx_downstream_bytes (downstream_bytes)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='TLS对话记录表';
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
        
        # 获取数据库名
        db_name = db_config['db_name']
        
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
        raise RuntimeError(f"数据库连接失败: {e}\n请检查：\n"
                         f"- 主机端口 {base_conn_config['host']}:{base_conn_config['port']} 是否可达\n"
                         f"- 用户名密码是否正确\n"
                         f"- 用户是否有CREATE权限")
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
        
        with conn.cursor() as cursor:
            # 检查表是否存在
            cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
            table_exists = cursor.fetchone() is not None
            
            if table_exists:
                print(f"表 '{table_name}' 已存在，正在删除...")
                cursor.execute(f"DROP TABLE `{table_name}`")
                print(f"表 '{table_name}' 删除成功")
            
            # 生成动态SQL语句
            create_table_sql = generate_table_sql(table_name)
            
            # 创建新表
            cursor.execute(create_table_sql)
            print(f"TLS对话表 '{table_name}' 创建成功")
            
            # 验证表是否存在
            cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
            if cursor.fetchone():
                print(f"验证通过: '{table_name}' 表已存在于 '{db_name}' 数据库中")
                
                # 显示表结构
                cursor.execute(f"DESCRIBE `{table_name}`")
                columns = cursor.fetchall()
                print("\n表结构:")
                print("-" * 120)
                print(f"{'字段名':<25} {'类型':<20} {'允许空':<8} {'键':<8} {'默认值':<15} {'备注'}")
                print("-" * 120)
                for col in columns:
                    default_val = str(col[4] or 'NULL')
                    if default_val == 'CURRENT_TIMESTAMP':
                        default_val = '自动生成'
                    print(f"{col[0]:<25} {col[1]:<20} {col[2]:<8} {col[3]:<8} {default_val:<15} {col[5] or ''}")
                print("-" * 120)
                
                # 显示新增字段统计
                print(f"\n字段统计:")
                print(f"- 基础信息字段: 7个")
                print(f"- 时间相关字段: 4个")
                print(f"- 流量统计字段: 5个")
                print(f"- 密钥相关字段: 6个")
                print(f"- 总计: {len(columns)} 个字段")
            else:
                raise RuntimeError(f"表创建后验证失败")
                
        conn.commit()
        
    except pymysql.err.OperationalError as e:
        raise RuntimeError(f"数据库连接失败: {e}")
    except pymysql.err.ProgrammingError as e:
        if e.args[0] == 1049:  # 数据库不存在的错误代码
            raise RuntimeError(f"数据库 '{db_name}' 不存在，请先确保数据库存在")
        elif e.args[0] == 1146:  # 表不存在的错误代码
            raise RuntimeError(f"表创建失败，请检查权限")
        else:
            raise RuntimeError(f"SQL执行错误: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            conn.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='创建可配置的TLS对话记录表')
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
        print(f"开始创建TLS对话表 '{table_name}'...")
        create_table(config)
        
        print("\n=== 操作成功 ===")
        print(f"数据库: {db_name}")
        print(f"表名: {table_name}")
        print(f"新增字段:")
        print(f"  - 密文数据包名称 (cipher_packet_name)")
        print(f"  - 上行流量字节数 (upstream_bytes)")
        print(f"  - 上行包数 (upstream_packets)")
        print(f"  - 下行流量字节数 (downstream_bytes)")
        print(f"  - 下行包数 (downstream_packets)")
        print(f"  - 会话时长 (session_duration)")
        print(f"  - TLS 1.2/1.3 密钥字段 (6个)")
        print(f"TLS对话记录表已创建完成")
        print(f"操作时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except Exception as e:
        print(f"\n!!! 错误: {str(e)}")
        print("可能的原因:")
        print("- 数据库用户缺少创建数据库/表的权限")
        print("- 配置文件中的数据库凭据不正确")
        print("- 网络连接问题")
        exit(1)