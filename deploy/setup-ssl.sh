#!/bin/bash
# SSL 证书自动配置脚本
set -e

DOMAIN="${1:-your-domain.com}"
EMAIL="${2:-admin@${DOMAIN}}"

echo "=== 为 ${DOMAIN} 配置 HTTPS ==="

# 检查 Nginx 是否安装
if ! command -v nginx &> /dev/null; then
    echo "安装 Nginx..."
    sudo apt update && sudo apt install -y nginx
fi

# 安装 Certbot
if ! command -v certbot &> /dev/null; then
    echo "安装 Certbot..."
    sudo apt install -y certbot python3-certbot-nginx
fi

# 创建 Nginx HTTP 配置（用于验证域名）
sudo tee /etc/nginx/sites-available/${DOMAIN} > /dev/null << 'EOF'
server {
    listen 80;
    server_name DOMAIN_PLACEHOLDER;
    client_max_body_size 100M;
    location / { proxy_pass http://127.0.0.1:8540; proxy_set_header Host $host; }
}
EOF

sudo sed -i "s/DOMAIN_PLACEHOLDER/${DOMAIN}/g" /etc/nginx/sites-available/${DOMAIN}
sudo ln -sf /etc/nginx/sites-available/${DOMAIN} /etc/nginx/sites-enabled/
sudo systemctl reload nginx

# 申请 SSL 证书
sudo certbot --nginx -d ${DOMAIN} --non-interactive --agree-tos -m ${EMAIL}

# 复制完整 SSL 配置
sudo cp $(dirname $0)/nginx-ssl.conf /etc/nginx/sites-available/${DOMAIN}
sudo sed -i "s/your-domain.com/${DOMAIN}/g" /etc/nginx/sites-available/${DOMAIN}
sudo systemctl reload nginx

echo ""
echo "=== HTTPS 配置完成 ==="
echo "访问地址: https://${DOMAIN}"
echo "证书自动续期: sudo certbot renew"
