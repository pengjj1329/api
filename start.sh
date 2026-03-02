#!/bin/sh
# 启动脚本：等待数据库 => 可选初始化数据库 => 启动 Flask
set -e

echo "[start.sh] 等待数据库 $DB_HOST:$DB_PORT ..."
python /app/wait_for_db.py --host "$DB_HOST" --port "$DB_PORT" --user "$DB_USER" --password "$DB_PASSWORD"
echo "[start.sh] 数据库已就绪"

if [ "$INIT_DB" = "true" ]; then
  echo "[start.sh] INIT_DB=true，开始初始化数据库表（运行建表脚本）..."
  # 这里假设 create_*_table.py 和相应的 json 配置都在项目根目录
  python /app/create_session_table.py --config /app/create_session_datatable.json
  python /app/create_traffic_table.py --config /app/create_traffic_datatable.json
  python /app/create_key_table.py --config /app/create_key_datatable.json

  echo "[start.sh] 插入示例数据..."
  python /app/insert_sample_data.py
  echo "[start.sh] 初始化完成"
fi

echo "[start.sh] 启动 Flask 应用"
exec python /app/run.py