1  get_config() 读取数据库配置
API：GET /api/config

功能：返回当前服务使用的数据库配置（用于调试，请注意不要在生产环境公开敏感信息）

返回实例
```json
{
  "host": "localhost",
  "port": 3306,
  "user": "root",
  "password": "200209",
  "database": "tls_traffic",
  "session_table": "tls_session1211",
  "traffic_table": "tls_traffic1211",
  "keys_database": "tls_keys",
  "keys_table": "tls_keys1211"
}
```

2  get_sessions() 获取会话列表（包含密钥信息）
API：GET /api/sessions

功能：从会话表中分页查询会话信息。**响应中直接包含密钥字段**（masterkey、client_handshake_secret、server_handshake_secret、client_traffic_secret、server_traffic_secret、exporter_secret）。

请求参数（Query）：
- page: 页码，默认 1
- limit: 每页条数，默认 20
- src_ip: 可选，按源 IP 过滤
- dst_ip: 可选，按目的 IP 过滤

返回实例
```json
{
  "data": [
    {
      "session_id": 1,
      "src_ip": "192.168.1.101",
      "src_port": 10001,
      "dst_ip": "93.184.216.34",
      "dst_port": 443,
      "client_random": "clientrand01abcdef12",
      "tls_version": "1.3",
      "ciphersuite": "TLS_AES_128_GCM_SHA256",
      "decrypt_time": "2026-01-30T07:12:34.123456",
      "start_time": "2026-01-30T07:07:34.123456",
      "end_time": "2026-01-30T07:08:34.123456",
      "session_duration": 60,
      "cipher_packet_name": "cipher_pkt_1",
      "upstream_bytes": 1000,
      "upstream_packets": 10,
      "downstream_bytes": 2000,
      "downstream_packets": 20,
      "masterkey": "a1b2c3d4... (示例 hex)",
      "client_handshake_secret": "f1e2d3c4... (示例 hex)",
      "server_handshake_secret": "11121314... (示例 hex)",
      "client_traffic_secret": "abcdabcd... (示例 hex)",
      "server_traffic_secret": "12341234... (示例 hex)",
      "exporter_secret": "deadbeef... (示例 hex)"
    },
    ...
  ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 10,
    "pages": 1
  }
}
```

3  get_traffic() 获取解密流量记录
API：GET /api/traffic

功能：分页列出解密后的流量记录，可按 session_id 或 direction 过滤。

请求参数（Query）：
- page: 页码，默认 1
- limit: 每页条数，默认 50
- session_id: 可选，整数，会话 ID，用于只查看某个会话的流量
- direction: 可选，流向过滤: "client_to_server" 或 "server_to_client"

返回实例
```json
{
  "data": [
    {
      "id": 1,
      "session_id": 1,
      "src_ip": "192.168.1.101",
      "src_port": 10001,
      "dst_ip": "93.184.216.34",
      "dst_port": 443,
      "timestamp": "2026-01-30T07:07:44.123456",
      "direction": "client_to_server",
      "seq": 1,
      "plaintext": "48656c6c6f-1"
    },
    ...
  ],
  "pagination": {
    "page": 1,
    "limit": 50,
    "total": 10
  }
}
```

4  get_stats() 获取基本统计
API：GET /api/stats

功能：返回会话总数、流量记录总数和会话表上下行字节总和。

返回实例
```json
{
  "sessions_total": 10,
  "traffic_total": 10,
  "upstream_bytes_total": 55000,
  "downstream_bytes_total": 110000
}
```