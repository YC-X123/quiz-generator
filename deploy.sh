#!/bin/bash
# AI 题目生成器 - 一键部署脚本
# 用法: chmod +x deploy.sh && ./deploy.sh

set -e

echo "=== AI 题目生成器 部署脚本 ==="

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "错误: 需要先安装 Docker"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || command -v docker >/dev/null 2>&1 || { echo "错误: 需要安装 docker-compose 或 docker compose"; exit 1; }

# Create data directories
mkdir -p data/exports data/uploads data/audio

# Check if API key is set
if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠ OPENAI_API_KEY 未设置，使用默认 Key（建议设置）"
    echo "   设置方式: export OPENAI_API_KEY='你的key'"
fi

# Build and start
echo "正在构建 Docker 镜像..."
docker compose build

echo "正在启动服务..."
docker compose up -d

echo ""
echo "=== 部署完成 ==="
echo "访问地址: http://localhost:8540"
echo "默认管理员: admin / admin888"
echo ""
echo "查看日志: docker compose logs -f"
echo "停止服务: docker compose down"
