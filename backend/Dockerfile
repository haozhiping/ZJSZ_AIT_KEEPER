# 使用 NVIDIA CUDA 12.4.1 官方运行库作为基础镜像 (兼容 ONNX Runtime GPU 1.17+)
# 万一宿主机没有显卡或显卡不支持，ONNX Runtime 会自动降级为 CPU 运行，保证兼容性
FROM nvidia/cuda:12.4.1-cudnn-runtime-ubuntu22.04

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai
ENV DEBIAN_FRONTEND=noninteractive

# 更换国内清华镜像源加速
RUN sed -i 's/archive.ubuntu.com/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list \
    && sed -i 's/security.ubuntu.com/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list

# 安装系统依赖、添加 deadsnakes PPA 并安装 Python 3.12
RUN apt-get update && apt-get install -y --no-install-recommends \
    software-properties-common \
    gpg-agent \
    curl \
    && add-apt-repository ppa:deadsnakes/ppa -y \
    && apt-get update && apt-get install -y --no-install-recommends \
    python3.12 \
    python3.12-venv \
    python3.12-dev \
    build-essential \
    libmagic1 \
    libgl1 \
    libglib2.0-0 \
    nodejs \
    npm \
    && curl -sS https://bootstrap.pypa.io/get-pip.py | python3.12 \
    && rm -rf /var/lib/apt/lists/*

# 设置 python3 和 pip 软链接
RUN update-alternatives --install /usr/bin/python python /usr/bin/python3.12 1 \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.12 1 \
    && update-alternatives --install /usr/bin/pip pip /usr/local/bin/pip3.12 1 \
    && update-alternatives --install /usr/bin/pip3 pip3 /usr/local/bin/pip3.12 1

# --- 优化点 1: 先安装大包依赖 (缓存层) ---
COPY requirements.base.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.base.txt

# --- 优化点 2: 安装业务依赖 ---
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt \
    && pip install --force-reinstall --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple onnxruntime-gpu>=1.17.0

# --- 优化点 3: 最后复制源代码 ---
# 只有这一步之后的内容会在代码改动时失效
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
