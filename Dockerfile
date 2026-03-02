# 基于 Python 3.11 slim 镜像
FROM python:3.11-slim

# 安装系统依赖（用于 mysql 客户端和编译）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制并安装 Python 依赖
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 复制项目文件
COPY . /app

# 给启动脚本执行权限
RUN chmod +x /app/start.sh

# 暴露端口
EXPOSE 5000

# 默认环境变量（可由 docker-compose 覆盖）
ENV DB_CONFIG=/app/db_config.json
ENV DB_HOST=db
ENV DB_PORT=3306
ENV DB_USER=root
ENV DB_PASSWORD=200209
ENV INIT_DB=false

# 启动脚本（会等待 DB，并按需要初始化）
CMD ["./start.sh"]