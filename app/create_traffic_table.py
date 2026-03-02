#!/usr/bin/env python3
"""
数据库表创建工具 - 根据配置自动创建解密流量表，并添加与对话表的外键关联
用法：python create_decrypted_table.py --config database_config.json
支持自定义表名，自动创建不存在的数据库
"""

import json
import pymysql
import argparse
import re
from typing import Dict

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
    required_fields = ['host', 'port', 'db_user', 'db_password', 'db_name', 
                      'table_name', 'conversation_table_name']
    missing = [f for f in required_fields if f not in config]
    if missing:
        raise ValueError(f"缺少必要字段: {', '.join(missing)}")
    
    # 验证数据库名和表名格式
    if not re.match(r'^[\w]+$', config['db_name']):
        raise ValueError("数据库名只能包含字母、数字和下划线")
    if not re.match(r'^[\w]+$', config['table_name']):
        raise ValueError("流量表名只能包含字母、数字和下划线")
    if not re.match(r'^[\w]+$', config['conversation_table_name']):
        raise ValueError("对话表名只能包含字母、数字和下划线")
    
    return config

def generate_table_sql(table_name: str, conversation_table_name: str) -> str:
    """生成动态的创建表SQL语句（包含外键约束）"""
    return f"""
CREATE TABLE IF NOT EXISTS `{table_name}` (
    id INT PRIMARY KEY AUTO_INCREMENT,
    session_id INT NOT NULL COMMENT '对话序列号，外键关联对话表',
    src_ip VARCHAR(45) NOT NULL COMMENT '源IP地址',
    src_port INT UNSIGNED NOT NULL COMMENT '源端口',
    dst_ip VARCHAR(45) NOT NULL COMMENT '目的IP地址',
    dst_port INT UNSIGNED NOT NULL COMMENT '目的端口',
    timestamp TIMESTAMP(6) DEFAULT CURRENT_TIMESTAMP(6) COMMENT '解密时间戳',
    direction ENUM('client_to_server', 'server_to_client') NOT NULL COMMENT '流量方向',
    seq BIGINT UNSIGNED NOT NULL COMMENT '序列号',
    plaintext TEXT COMMENT '解密后的明文(HEX格式)',
    
    -- 索引定义
    INDEX idx_session_id (session_id),
    INDEX idx_direction (direction),
    INDEX idx_timestamp (timestamp),
    INDEX idx_src_dst (src_ip, dst_ip),
    INDEX idx_ports (src_port, dst_port),
    
    -- 外键约束
    FOREIGN KEY fk_session_id (session_id) 
        REFERENCES `{conversation_table_name}`(session_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
        
    -- 复合索引，提高查询性能
    INDEX idx_session_timestamp (session_id, timestamp),
    INDEX idx_comprehensive (src_ip, dst_ip, src_port, dst_port, timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='解密流量存储表（包含对话表外键关联）';
"""

def check_conversation_table_exists(db_config: Dict):
    """检查对话表是否存在"""
    try:
        db_name = db_config['db_name']
        conversation_table_name = db_config['conversation_table_name']
        
        # 基础连接配置
        base_conn_config = {
            'host': db_config['host'],
            'port': db_config['port'],
            'user': db_config['db_user'],
            'password': db_config['db_password'],
            'database': db_name,
            'charset': 'utf8mb4'
        }
        
        # 连接到数据库
        conn = pymysql.connect(**base_conn_config)
        
        with conn.cursor() as cursor:
            # 检查对话表是否存在
            cursor.execute(f"SHOW TABLES LIKE '{conversation_table_name}'")
            if not cursor.fetchone():
                raise RuntimeError(f"对话表 '{conversation_table_name}' 不存在，请先创建对话表")
            
            # 检查对话表是否包含session_id字段
            cursor.execute(f"""
                SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = '{db_name}' 
                AND TABLE_NAME = '{conversation_table_name}' 
                AND COLUMN_NAME = 'session_id'
            """)
            session_id_info = cursor.fetchone()
            if not session_id_info:
                raise RuntimeError(f"对话表 '{conversation_table_name}' 缺少 session_id 字段")
            
            # 验证session_id字段类型和约束
            column_name, data_type, is_nullable, column_key = session_id_info
            if data_type.lower() != 'int':
                raise RuntimeError(f"对话表 session_id 字段类型应为 INT，当前为 {data_type}")
            if is_nullable.upper() == 'YES':
                raise RuntimeError("对话表 session_id 字段应设置为 NOT NULL")
            if column_key.upper() not in ['PRI', 'UNI']:
                raise RuntimeError("对话表 session_id 字段应设置为主键或唯一索引")
                
        print(f"✓ 对话表 '{conversation_table_name}' 验证通过")
        
    except pymysql.err.OperationalError as e:
        raise RuntimeError(f"数据库连接失败: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            conn.close()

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
        conversation_table_name = db_config['conversation_table_name']
        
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
        
        # 检查对话表是否存在且结构正确
        check_conversation_table_exists(db_config)
        
        # 生成动态SQL语句
        create_table_sql = generate_table_sql(table_name, conversation_table_name)
        
        with conn.cursor() as cursor:
            # 创建表
            cursor.execute(create_table_sql)
            print(f"流量表 '{table_name}' 创建成功")
            
            # 验证表是否存在
            cursor.execute(f"SHOW TABLES LIKE '{table_name}'")
            if cursor.fetchone():
                print(f"验证通过: '{table_name}' 表已存在于 '{db_name}' 数据库中")
                
                # 显示表结构和外键信息
                cursor.execute(f"DESCRIBE `{table_name}`")
                columns = cursor.fetchall()
                print("\n表结构:")
                print("-" * 80)
                for col in columns:
                    print(f"{col[0]:<20} {col[1]:<15} {col[2]:<10} {col[4] or ''}")
                print("-" * 80)
                
                # 显示外键信息
                cursor.execute(f"""
                    SELECT CONSTRAINT_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                    WHERE TABLE_SCHEMA = '{db_name}' 
                    AND TABLE_NAME = '{table_name}'
                    AND REFERENCED_TABLE_NAME IS NOT NULL
                """)
                foreign_keys = cursor.fetchall()
                if foreign_keys:
                    print("外键约束:")
                    print("-" * 80)
                    for fk in foreign_keys:
                        print(f"外键: {fk[0]}, 字段: {fk[1]}, 引用: {fk[2]}({fk[3]})")
                    print("-" * 80)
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
        elif e.args[0] == 1215:  # 外键约束错误
            raise RuntimeError(f"外键约束创建失败: {e}")
        else:
            raise RuntimeError(f"SQL执行错误: {e}")
    finally:
        if 'conn' in locals() and conn.open:
            conn.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='创建可配置的解密流量存储表（包含对话表外键关联）')
    parser.add_argument('--config', required=True, 
                      help='数据库配置文件路径 (JSON格式)')
    args = parser.parse_args()

    try:
        print(f"正在加载配置: {args.config}")
        config = load_config(args.config)
        
        # 打印配置信息
        db_name = config['db_name']
        table_name = config['table_name']
        conversation_table_name = config['conversation_table_name']
        host_port = f"{config['host']}:{config['port']}"
        print(f"配置参数: 数据库={db_name}, 流量表={table_name}, 对话表={conversation_table_name}, 服务器={host_port}")
        
        print("配置验证通过，开始处理数据库...")
        
        # 确保数据库存在
        ensure_database_exists(config)
        
        # 现在数据库肯定存在了，准备创建表
        print(f"开始创建流量表 '{table_name}'（关联对话表 '{conversation_table_name}'）...")
        create_table(config)
        
        print("=== 操作成功 ===")
        print(f"数据库: {db_name}")
        print(f"流量表: {table_name}")
        print(f"关联对话表: {conversation_table_name}")
        print(f"解密流量存储表已创建完成，包含外键约束")
        
    except Exception as e:
        print(f"\n!!! 错误: {str(e)}")
        print("可能的原因:")
        print("- 对话表不存在或结构不正确")
        print("- 数据库用户缺少创建外键的权限")
        print("- 配置文件中的数据库凭据不正确")
        print("- 网络连接问题")
        exit(1)