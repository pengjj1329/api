from flask import jsonify, request, current_app
from .database import db
from .models.session import Session
from .models.traffic import Traffic
from .models.keys import TLSKey
from .config import load_db_config
from sqlalchemy import case
from math import ceil

def init_routes(app):

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({
            "message": "API 服务正在运行",
            "endpoints": [
                "/api/config",
                "/api/sessions",
                "/api/traffic",
                "/api/stats"
            ]
        }), 200

    @app.route("/api/config", methods=["GET"])
    def get_config():
        """
        读取并返回当前 db_config.json 内容（仅用于调试，请注意敏感信息）
        """
        try:
            cfg = load_db_config()
            return jsonify(cfg), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/api/sessions", methods=["GET"])
    def get_sessions():
        """
        列出会话，支持分页与简单过滤
        默认会在返回中包含���话的密钥字段（masterkey / *_secret / exporter_secret）
        Query params:
          - page (默认1)
          - limit (默认20)
          - src_ip (可选)
          - dst_ip (可选)
        """
        page = max(int(request.args.get("page", 1)), 1)
        limit = max(int(request.args.get("limit", 20)), 1)
        src_ip = request.args.get("src_ip")
        dst_ip = request.args.get("dst_ip")

        q = Session.query
        if src_ip:
            q = q.filter(Session.src_ip == src_ip)
        if dst_ip:
            q = q.filter(Session.dst_ip == dst_ip)

        # 兼容 MySQL 不支持 NULLS LAST 的情况
        nulls_last_expr = case((Session.start_time == None, 1), else_=0).asc()

        total = q.count()
        items = q.order_by(nulls_last_expr, Session.start_time.desc()).offset((page-1)*limit).limit(limit).all()
        # 直接包含密钥字段
        data = [s.to_dict(include_secrets=True) for s in items]
        return jsonify({
            "data": data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "pages": ceil(total / limit) if limit else 0
            }
        }), 200

    @app.route("/api/traffic", methods=["GET"])
    def get_traffic():
        """
        列出流量记录，支持分页与按 session_id 过滤
        Query params:
          - page (默认1)
          - limit (默认50)
          - session_id (可选)
          - direction (可选: client_to_server / server_to_client)
        """
        page = max(int(request.args.get("page", 1)), 1)
        limit = max(int(request.args.get("limit", 50)), 1)
        session_id = request.args.get("session_id")
        direction = request.args.get("direction")

        q = Traffic.query
        if session_id:
            try:
                sid = int(session_id)
                q = q.filter(Traffic.session_id == sid)
            except ValueError:
                return jsonify({"error": "session_id 必须为整数"}), 400
        if direction:
            q = q.filter(Traffic.direction == direction)

        total = q.count()
        items = q.order_by(Traffic.timestamp.desc()).offset((page-1)*limit).limit(limit).all()
        data = [t.to_dict() for t in items]
        return jsonify({
            "data": data,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total
            }
        }), 200

    @app.route("/api/stats", methods=["GET"])
    def get_stats():
        """
        基本统计：会话总数、流量记录总数、上下行字节总和（基于 sessions 表的 upstream_bytes/downstream_bytes）
        """
        try:
            sessions_total = db.session.query(Session).count()
            traffic_total = db.session.query(Traffic).count()
            upstream_sum = db.session.query(db.func.coalesce(db.func.sum(Session.upstream_bytes), 0)).scalar()
            downstream_sum = db.session.query(db.func.coalesce(db.func.sum(Session.downstream_bytes), 0)).scalar()
        except Exception as e:
            return jsonify({"error": str(e)}), 500

        return jsonify({
            "sessions_total": int(sessions_total),
            "traffic_total": int(traffic_total),
            "upstream_bytes_total": int(upstream_sum or 0),
            "downstream_bytes_total": int(downstream_sum or 0)
        }), 200