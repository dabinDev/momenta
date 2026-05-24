# AGENTS.md

> 生产环境完整配置参考文档。记录了拾光视频项目在腾讯云 CVM 上的全部部署细节。

---

## 1. 服务器信息

| 项目 | 值 |
|---|---|
| 服务器 IP | `43.155.249.112` |
| 操作系统 | CentOS (腾讯云 CVM) |
| SSH 用户 | `root` |
| SSH 密钥 | `G:/my-linux/43.155.249.112/shouer.pem` |
| SSH 连接命令 | `ssh -i G:/my-linux/43.155.249.112/shouer.pem root@43.155.249.112` |

---

## 2. 域名与 DNS

所有 A 记录均指向 `43.155.249.112`，TTL 600 秒。

| 域名 | 用途 | DNS 状态 |
|---|---|---|
| `cylonai.cn` | 主域名（未配置 Nginx） | 已生效 |
| `api.cylonai.cn` | 后端 API | 已生效 |
| `memo.cylonai.cn` | H5 网页版 + Admin 管理后台 | 已生效 |
| `file.cylonai.cn` | APK/文件下载 | 已生效 |
| `token.cylonai.cn` | Sub2API 订阅服务 | 已生效 |

SSL 证书托管在腾讯云，到期时间均为 2026-07-07 或 2026-08-08。证书文件已部署到服务器 `/opt/nginx/ssl/` 目录。

---

## 3. 防火墙规则

| 端口 | 协议 | 策略 | 说明 |
|---|---|---|---|
| 22 | TCP | 允许 | SSH |
| 80 | TCP | 允许 | HTTP（301→HTTPS） |
| 443 | TCP | 允许 | HTTPS |
| 3389 | TCP/UDP | 允许 | Windows 远程桌面 |
| 18080 | TCP | 允许 | Sub2API 直连 |
| ICMP | ALL | 允许 | Ping |

> 注意：端口 10099 未开放公网访问，仅通过 Nginx 反向代理暴露。

---

## 4. Docker 架构

使用两个独立的 docker-compose 管理，共享 `nginx-net` 网络。

### 4.1 拾光视频服务 (`/opt/nginx/docker-compose.yml`)

```yaml
services:
  nginx:
    image: nginx:alpine
    container_name: nginx-token
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./conf.d:/etc/nginx/conf.d:ro
      - ./ssl:/etc/nginx/ssl:ro
      - ./memo/app:/etc/nginx/static/app:ro
      - ./memo/admin:/etc/nginx/static/admin:ro
      - ./files:/etc/nginx/static/files:ro
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      - momenta-backend
    networks:
      - nginx-net

  momenta-backend:
    build:
      context: /opt/momenta/backend
      dockerfile: Dockerfile.prod
    container_name: momenta-backend
    restart: unless-stopped
    ports:
      - "10099:10099"
    volumes:
      - /opt/momenta/backend/media:/app/media
      - /opt/momenta/backend/db.sqlite3:/app/db.sqlite3
    env_file:
      - /opt/momenta/backend/.env.production
    networks:
      - nginx-net

networks:
  nginx-net:
    driver: bridge
```

### 4.2 Sub2API 服务（独立 compose）

| 容器 | 镜像 | 端口 |
|---|---|---|
| `sub2api` | `weishaw/sub2api:latest` | 18080→8080 |
| `sub2api-postgres` | `postgres:16-alpine` | 5432（内部） |
| `sub2api-redis` | `redis:7-alpine` | 6379（内部） |

### 4.3 容器状态一览

| 容器名 | 镜像 | 宿主端口 | 网络 |
|---|---|---|---|
| `nginx-token` | nginx:alpine | 80, 443 | nginx-net |
| `momenta-backend` | nginx-momenta-backend | 10099 | nginx-net |
| `sub2api` | weishaw/sub2api:latest | 18080 | sub2api-net |
| `sub2api-postgres` | postgres:16-alpine | — | sub2api-net |
| `sub2api-redis` | redis:7-alpine | — | sub2api-net |

---

## 5. 后端配置

### 5.1 Dockerfile.prod (`/opt/momenta/backend/Dockerfile.prod`)

```dockerfile
FROM python:3.11-slim-bullseye

WORKDIR /app

RUN sed -i "s@http://.*.debian.org@http://mirrors.ustc.edu.cn@g" /etc/apt/sources.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends gcc python3-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

EXPOSE 10099

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "10099"]
```

### 5.2 环境变量 (`/opt/momenta/backend/.env.production`)

```env
DB_ENGINE=sqlite
DB_NAME=/app/db.sqlite3
SERVER_BASE_URL=https://api.cylonai.cn
PUBLIC_BASE_URL=https://api.cylonai.cn
RELEASE_PACKAGE_PUBLIC_BASE_URL=https://file.cylonai.cn
GENERATED_VIDEO_STORAGE_BACKEND=local
GENERATED_VIDEO_KEEP_LOCAL_COPY=true
```

### 5.3 数据库

- **类型**：SQLite
- **文件**：`/opt/momenta/backend/db.sqlite3`（挂载到容器 `/app/db.sqlite3`）
- **大小**：~48MB
- **表结构**：

| 表名 | 行数 | 说明 |
|---|---|---|
| `user` | 11 | 用户表 |
| `role` | 4 | 角色表 |
| `menu` | 20 | 菜单表 |
| `api` | 97 | API 权限表 |
| `video_task` | 63 | 视频任务 |
| `video_task_asset` | 111 | 视频素材 |
| `invite_code` | 22 | 邀请码 |
| `ai_model_catalog` | 154 | AI 模型目录 |
| `point_ledger` | 39 | 积分流水 |
| `recharge_order` | 1 | 充值订单 |
| `app_release` | 2 | 应用版本 |
| `auditlog` | 5415 | 审计日志 |
| `voice_transcription_log` | 30 | 语音转写日志 |
| `user_app_config` | 4 | 用户配置 |
| `platform_ai_config` | 1 | 平台 AI 配置 |

- **管理员账户**：用户名 `admin`，邮箱 `admin@admin.com`，密码为 pbkdf2-sha256 哈希存储。

### 5.4 目录结构

```
/opt/momenta/backend/
├── app/                    # FastAPI 应用代码
├── migrations/             # Aerich 数据库迁移
├── scripts/                # 工具脚本
├── media/                  # 生成的视频/媒体文件（持久化卷）
├── db.sqlite3              # SQLite 数据库（持久化卷）
├── Dockerfile.prod         # 生产 Docker 构建文件
├── .env.production         # 生产环境变量
├── requirements.txt        # Python 依赖
├── pyproject.toml          # 项目配置
└── run.py                  # 本地开发启动入口
```

---

## 6. 前端配置

### 6.1 H5 网页版 (`elderly-video-app/`)

- **技术栈**：Vue 3 + Vite + Pinia
- **开发端口**：3000
- **API 代理**：开发时 `/api` 和 `/media` 代理到 `http://127.0.0.1:10099`
- **生产部署**：静态文件部署到 `/opt/nginx/memo/app/`，通过 Nginx 的 `memo.cylonai.cn.conf` 中的 `/api/` 和 `/media/` location 代理到后端
- **构建命令**：`npm run build`，输出到 `dist/`

### 6.2 Admin 管理后台 (`frontend/`)

- **技术栈**：Vue 3 + Vite + Naive UI + Pinia + UnoCSS
- **开发端口**：3100
- **生产部署**：静态文件部署到 `/opt/nginx/memo/admin/`，通过 `memo.cylonai.cn/admin/` 访问
- **构建命令**：`npm run build`，输出到 `dist/`
- **Base Path**：`/admin/`（通过 `window.__APP_BASE__` 注入）

---

## 7. Nginx 配置

所有配置文件在 `/opt/nginx/conf.d/`，通过 Docker volume 挂载到 Nginx 容器。

### 7.1 api.cylonai.cn — 后端 API

```nginx
server {
    listen 80;
    server_name api.cylonai.cn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name api.cylonai.cn;
    client_max_body_size 100m;

    ssl_certificate /etc/nginx/ssl/api.cylonai.cn_bundle.pem;
    ssl_certificate_key /etc/nginx/ssl/api.cylonai.cn.key;
    ssl_session_timeout 5m;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    location / {
        proxy_pass http://momenta-backend:10099;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 7.2 memo.cylonai.cn — H5 + Admin

```nginx
server {
    listen 80;
    server_name memo.cylonai.cn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name memo.cylonai.cn;
    client_max_body_size 100m;

    ssl_certificate /etc/nginx/ssl/memo.cylonai.cn_bundle.pem;
    ssl_certificate_key /etc/nginx/ssl/memo.cylonai.cn.key;
    ssl_session_timeout 5m;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # H5 和 Admin 的 API 请求代理到后端
    location /api/ {
        proxy_pass http://momenta-backend:10099/api/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /media/ {
        proxy_pass http://momenta-backend:10099/media/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Admin 管理后台
    location = /admin {
        return 301 /admin/;
    }

    location /admin/ {
        alias /etc/nginx/static/admin/;
        try_files $uri $uri/ /admin/index.html;
    }

    # H5 网页版（兜底）
    location / {
        root /etc/nginx/static/app;
        try_files $uri $uri/ /index.html;
    }
}
```

### 7.3 file.cylonai.cn — 文件下载

```nginx
server {
    listen 80;
    server_name file.cylonai.cn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name file.cylonai.cn;
    client_max_body_size 100m;

    ssl_certificate /etc/nginx/ssl/file.cylonai.cn_bundle.pem;
    ssl_certificate_key /etc/nginx/ssl/file.cylonai.cn.key;
    ssl_session_timeout 5m;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    location /api/app/releases/files/ {
        proxy_pass http://momenta-backend:10099/api/app/releases/files/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /file/ {
        alias /etc/nginx/static/files/;
        default_type application/octet-stream;
        add_header Content-Disposition "attachment";
        try_files $uri =404;
    }

    location / {
        return 404;
    }
}
```

### 7.4 token.cylonai.cn — Sub2API

```nginx
server {
    listen 80;
    server_name token.cylonai.cn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name token.cylonai.cn;
    client_max_body_size 100m;

    ssl_certificate /etc/nginx/ssl/token.cylonai.cn_bundle.pem;
    ssl_certificate_key /etc/nginx/ssl/token.cylonai.cn.key;
    ssl_session_timeout 5m;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    location / {
        proxy_pass http://host.docker.internal:18080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 8. 服务器目录结构

```
/opt/
├── nginx/                          # Nginx Docker compose 根目录
│   ├── docker-compose.yml          # 主 compose 文件（nginx + momenta-backend）
│   ├── conf.d/                     # Nginx 配置文件
│   │   ├── api.cylonai.cn.conf
│   │   ├── file.cylonai.cn.conf
│   │   ├── memo.cylonai.cn.conf
│   │   └── token.cylonai.cn.conf
│   ├── ssl/                        # SSL 证书文件
│   │   ├── api.cylonai.cn_bundle.pem / .key
│   │   ├── file.cylonai.cn_bundle.pem / .key
│   │   ├── memo.cylonai.cn_bundle.pem / .key
│   │   └── token.cylonai.cn_bundle.pem / .key
│   ├── memo/                       # 静态文件
│   │   ├── app/                    # H5 网页版 dist
│   │   └── admin/                  # Admin 后台 dist
│   └── files/                      # APK/下载文件
│
└── momenta/                        # 拾光视频项目
    ├── backend/                    # 后端代码 + 运行时数据
    │   ├── app/                    # FastAPI 源码
    │   ├── db.sqlite3              # SQLite 数据库
    │   ├── media/                  # 生成的媒体文件
    │   ├── .env.production         # 生产环境变量
    │   └── Dockerfile.prod         # Docker 构建文件
    ├── elderly-video-app/          # H5 源码（已部署 dist 到 /opt/nginx/memo/app/）
    └── admin/                      # Admin 源码（已部署 dist 到 /opt/nginx/memo/admin/）
```

---

## 9. 部署流程

### 9.1 本地打包

```powershell
# 在项目根目录执行
cd elderly-video-app && npm run build     # 构建 H5
cd frontend && npm run build              # 构建 Admin
powershell -File build-deploy-stage.ps1   # 打包到 .deploy-stage/
```

### 9.2 上传到服务器

```bash
scp -i G:/my-linux/43.155.249.112/shouer.pem -r .deploy-stage/* root@43.155.249.112:/opt/momenta/
```

### 9.3 部署静态文件

```bash
ssh -i G:/my-linux/43.155.249.112/shouer.pem root@43.155.249.112 \
  "rm -rf /opt/nginx/memo/app/* && cp -r /opt/momenta/elderly-video-app/dist/* /opt/nginx/memo/app/ && \
   rm -rf /opt/nginx/memo/admin/* && cp -r /opt/momenta/admin/* /opt/nginx/memo/admin/"
```

### 9.4 重新构建并重启后端

```bash
ssh -i G:/my-linux/43.155.249.112/shouer.pem root@43.155.249.112 \
  "cd /opt/nginx && docker compose up -d --build momenta-backend"
```

### 9.5 重载 Nginx

```bash
ssh -i G:/my-linux/43.155.249.112/shouer.pem root@43.155.249.112 \
  "docker exec nginx-token nginx -s reload"
```

---

## 10. 访问地址汇总

| 服务 | 地址 | 状态 |
|---|---|---|
| H5 网页版 | https://memo.cylonai.cn | 正常 |
| Admin 管理后台 | https://memo.cylonai.cn/admin/ | 正常 |
| API 接口 | https://api.cylonai.cn/ | 正常 |
| API 文档 | https://api.cylonai.cn/docs | 正常 |
| 版本发布文件 | https://file.cylonai.cn/ | 正常 |
| Sub2API | https://token.cylonai.cn | 正常 |
| 主域名 | https://cylonai.cn | DNS 已解析，Nginx 未配置 |
