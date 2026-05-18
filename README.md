# 灵犀智守 (AIT_KEEPER) —— 企业级 Agent + RAG 一体化解决方案

本项目是一款深度融合 **LangChain 1.x**、**LangGraph 1.x** 与 **BGE-M3** 语义模型的工业级 AI 助手系统。它不仅提供了高精度的 RAG（检索增强生成）能力，还通过多模态路由编排实现了意图识别、在线搜索、知识图谱查询及多模态输出的闭环链路。

---

## 🏗️ 系统架构

本项目采用模块化双引擎架构，确保了数据入库与线上检索的高效隔离与协同：

- **数据导入引擎 (Import Engine)**: 负责 PDF/Markdown 转换、多模态图片提取、智能切片及向量入库。
- **对话检索引擎 (Query Engine)**: 集成 HyDE 假设检索、MCP 联网搜索及 Rerank 重排，支持 SSE 流式稳定输出。

---

## 🚀 快速部署

### 方案 A：Docker 容器化一键部署 (推荐)

本项目支持全栈容器化，通过 Docker 即可快速搭建全套工业级基础设施（含 Milvus, Neo4j, MongoDB 等）。

1.  **准备环境**：
    ```bash
    cd backend
    cp .env.example .env
    # 编辑 .env 配置文件，填写您的 API Key
    ```
2.  **启动服务**：
    建议分为两步执行，第一步强制重新构建后端服务镜像（确保最新依赖被打包），第二步启动整个环境：
    ```bash
    # 1. 强制无缓存构建后端镜像（解决修改依赖后不生效的问题）
    docker compose build --no-cache backend
    
    # 2. 启动服务（会自动启动 MySQL、Milvus、Neo4j 等基础设施及 backend）
    docker compose up -d

    # 改了相关代码及数据表结构后重启：docker restart ait_keeper_backend
    ```
    本方案将一键启动 8 个核心容器服务：
    - **ait_keeper_mysql**: 存储用户信息、会话元数据等结构化数据。
    - **ait_keeper_backend**: 后端 API 网关，集成多模态 Agent 与 RAG 核心逻辑。
    - **milvus-standalone**: 向量数据库，负责百万级知识向量的高效检索。
    - **milvus-minio**: 对象存储，存放原始 PDF 文档、解析图片及向量数据。
    - **milvus-etcd**: Milvus 的元数据存储与一致性协调中心。
    - **ait_keeper_neo4j**: 图数据库，构建实体间复杂关联的知识图谱。
    - **ait_keeper_mongodb**: 存储对话历史明细、文档分片数据等非结构化信息。
    - **ait_keeper_redis**: 高性能缓存，加速对话状态追踪与并发处理。

3.  **访问入口**：
    - 后端统一网关：`http://localhost:8000`
    - API 交互文档：`http://localhost:8000/docs`
    - 数据导入界面：`http://localhost:8000/api/v1/import.html`

    > [!TIP]
    > **演示小技巧**：注册时请确保密码符合“大小写字母+数字+至少8位”的规则（如 `Abc123456`），否则注册按钮会因安全性校验而保持禁用。

### 🗄️ 数据库管理与迁移

本项目采用自动化与手动相结合的数据库管理方式：

- **自动初始化**：后端服务启动时会通过 `SQLAlchemy` 自动检查并创建缺失的表（Users, Conversations 等）。您无需手动执行 SQL。
- **手动参考**：如果您需要了解表结构或手动建表，请参考 `backend/infra/mysql/init.sql`。
- **字段变更**：若您后续修改了 `app/models/` 中的模型字段，建议：
  1. **简单场景**：直接在数据库中通过 SQL 命令 `ALTER TABLE ... ADD COLUMN ...` 修改。
  2. **专业场景**：本项目预留了 `Alembic` 迁移支持，可通过 `alembic revision --autogenerate` 生成迁移脚本。

---

### 方案 B：本地开发环境

#### 1. 后端服务 (Backend)
- **环境**：Python 3.10+
- **启动**：
  ```bash
  cd backend
  pip install -r requirements.txt
  python main.py
  ```

#### 2. 前端门户 (Frontend)
- **环境**：Node.js 20.x+ (LTS)
- **启动**：
  ```bash
  cd frontend
  npm install
  npm run dev
  ```

---

## 🛠️ Docker 日常运维命令全集

为了保持 README 的简洁度，我们将开发与运维中常用的 Docker 命令（构建、启动、清理、磁盘瘦身等）整理在下方代码块中，您可以按需复制在 Windows PowerShell 环境中执行：

```powershell
# ====================================================
# Docker 日常命令全集（构建/启动/清理/磁盘瘦身）
# 按需复制对应部分执行（Windows PowerShell 环境）
# ====================================================

# ================== 一、构建与启动 ==================

# 1. 只构建镜像，不重启容器
docker compose build backend

# 2. 构建并只重启 backend，不动其他服务（最常用）
docker compose up -d --build --no-deps backend

# 3. 构建并重启 backend，连带重启所有依赖它的服务
docker compose up -d --build backend

# 4. 全量重建并启动所有服务
docker compose up -d --build

# 5. 强制不用缓存构建并重启 backend（解决“改了却没生效”的问题）
# 方式A：分两步
docker compose build --no-cache backend
docker compose up -d --no-deps backend

# 方式B：一步到位
docker compose up -d --build --no-cache --no-deps backend

# 6. 容器名冲突时，删掉冲突容器并启动
# 注意：把下面容器名替换成你实际报错里的名字
docker rm -f ffa3a11af571_ait_keeper_backend
docker compose up -d --build --no-deps backend

# 7. 彻底停掉整个项目，然后重新启动全部服务
docker compose down
docker compose up -d --build


# ================== 二、磁盘清理 ==================

# 查看磁盘占用概览（先看家底）
docker system df

# 安全清理：删除所有停止的容器、无用的网络、悬空镜像、构建缓存（不影响正在运行的服务）
docker system prune -f

# 删除所有未被容器使用的镜像（慎用：后面如果要用需要重新拉取）
docker image prune -a -f

# 清理无用的匿名数据卷（释放微小但杂乱的卷）
docker volume prune -f

# 清理构建缓存（若已用 system prune 则通常无需重复）
docker builder prune -f

# 一键彻底清理（包括所有未使用的镜像、卷，非常彻底，慎用）
docker system prune -a --volumes -f


# ================== 三、Windows 虚拟磁盘瘦身 ==================
# 说明：Docker Desktop 在 Windows 上使用虚拟磁盘文件（vhdx），
# 即使内部清理了数据，该文件也不会自动缩小，需要手动压缩。
# 执行本部分前，请先完成第二部分（docker system prune 等），
# 然后退出 Docker Desktop（任务栏图标右键 → Quit Docker Desktop），
# 并在管理员 PowerShell 中执行以下命令。

# 1. 查找 Docker 虚拟磁盘文件，找出大文件所在路径
Get-ChildItem -Path "$env:LOCALAPPDATA\Docker\wsl" -Recurse -Filter "*.vhdx" | Select-Object FullName, @{Name="SizeGB";Expression={[math]::Round($_.Length/1GB,2)}} | Sort-Object SizeGB -Descending

# 2. 根据上一步找到的大文件路径，替换下面命令中的路径，然后在 Diskpart 中逐行执行
# 例如常见路径：
#   - 新版 Docker Desktop：C:\Users\你的用户名\AppData\Local\Docker\wsl\disk\docker_data.vhdx
#   - 旧版: C:\Users\你的用户名\AppData\Local\Docker\wsl\data\ext4.vhdx
# 注意：以下命令需要在 diskpart 内部逐行输入，不可直接复制整段 to PowerShell
diskpart
select vdisk file="C:\Users\PC\AppData\Local\Docker\wsl\disk\docker_data.vhdx"   # 改成你的路径
attach vdisk readonly
compact vdisk
detach vdisk
exit

# 3. 压缩完成后验证效果
# 重新查看文件大小
Get-ChildItem -Path "C:\Users\PC\AppData\Local\Docker\wsl\disk\docker_data.vhdx" | Select-Object FullName, @{Name="SizeGB";Expression={[math]::Round($_.Length/1GB,2)}}
# 或直接用 dir 查看
dir "C:\Users\PC\AppData\Local\Docker\wsl\disk\docker_data.vhdx"

# 4. 重启 Docker Desktop，启动项目
docker compose up -d
```


## 📘 技术实战手册 (同步完成)

本项目附带了全套 2026 年标准的生产级技术文档，指导您从零构建企业 Agent：

1.  [环境准备与高阶部署方案](file:///project_docs/tutorials/03【灵犀智守】环境准备.md)
2.  [数据图定义与状态管理](file:///project_docs/tutorials/04【灵犀智守】【导入】【数据图与状态定义】.md)
3.  [PDF 结构化解析与多模态预处理](file:///project_docs/tutorials/05【灵犀智守】【导入】【节点2】node_pdf_to_md.md)
4.  [BGE-M3 向量化与混合检索实战](file:///project_docs/tutorials/05【灵犀智守】【导入】【节点6】node_bge_embedding.md)
5.  [基于 LangGraph 的 SSE 流式网关](file:///project_docs/tutorials/08【灵犀智守】【检索】【Web服务端搭建】.md)
6.  [HyDE 检索、MCP 联网与 Rerank 优化](file:///project_docs/tutorials/09【灵犀智守】【检索】【节点3】.md)

---

## 📁 目录结构

```text
AIT_KEEPER/
├── backend/
│   ├── app/
│   │   ├── core/           # 核心配置与单例工厂
│   │   ├── import_process/ # 数据导入工作流模块
│   │   ├── query_process/  # 检索对话工作流模块
│   │   └── utils/          # 统一数据库/工具助手
│   └── main.py             # 统一网关入口
├── frontend/               # 企业级 UI 交互界面
├── infra/                  # 基础设施数据持久化挂载
└── project_docs/           # 全套同步技术手册
```

---
