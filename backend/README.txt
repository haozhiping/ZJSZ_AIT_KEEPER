# ==============================================================================
# 灵犀智守 (AIT_KEEPER) 后端运维手册
# ==============================================================================

为了提高开发效率，本项目已优化 Docker 构建机制。请参考以下指令进行日常维护：

---

### 1. 高效重启方案 (修改 Python 代码后)

如果你只修改了 .py 代码或 .env 配置文件，无需重新构建镜像：

# 方案 A: 快速更新 (推荐)
# 会自动检测代码变动并应用，不影响其他服务
docker-compose up -d --no-deps backend

# 方案 B: 直接重启容器
docker-compose restart backend

---

### 2. 镜像构建方案 (修改依赖后)

如果你修改了 requirements.txt 或 requirements.base.txt：

# 1. 构建镜像（利用缓存）
docker-compose build backend

(完全禁用缓存  docker-compose build --no-cache backend )

# 2. 启动容器
docker-compose up -d --no-deps backend

(如果你每次都是“改了代码 → 构建 → 重启”，可以用 --build 参数把两步合并：
docker compose up -d --build --no-deps backend)

# 3. 查看日志，确认没有报错
docker-compose logs -f backend

---

### 3. 构建加速原理

本项目采用“依赖分离”策略：
1. requirements.base.txt: 存放 torch, transformers 等大体积、低频率变动的 AI 依赖。
2. requirements.txt: 存放业务逻辑相关、中高频率变动的普通依赖。

Dockerfile 优先缓存 base 层，只要 base 不变，后续构建将秒级完成。

---

### 4. 常用调试命令

# 查看后端实时日志
docker-compose logs -f backend

# 进入后端容器内部
docker-compose exec backend bash

# 检查所有服务状态
docker-compose ps
