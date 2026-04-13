#!/bin/bash
# Deployment script for Apex Logic Chatbot
# Usage: ./deploy.sh <VPS_IP> <VPS_USER> <VPS_PASSWORD>

VPS_IP="${1:?Usage: ./deploy.sh <IP> <USER> <PASSWORD>}"
VPS_USER="${2:-root}"
VPS_PASS="${3}"

REMOTE_DIR="/opt/apex-logic-chatbot"
PORT=8009

echo "🚀 Deploying Apex Logic Chatbot to $VPS_IP:$PORT"

# Create deployment archive
echo "📦 Creating archive..."
tar czf /tmp/chatbot-deploy.tar.gz --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' -C "$(dirname "$0")" .

# Upload to VPS
echo "📤 Uploading to VPS..."
sshpass -p "$VPS_PASS" ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" "mkdir -p $REMOTE_DIR"
sshpass -p "$VPS_PASS" scp -o StrictHostKeyChecking=no /tmp/chatbot-deploy.tar.gz "$VPS_USER@$VPS_IP:$REMOTE_DIR/"

# Deploy on VPS
echo "⚙️ Setting up on VPS..."
sshpass -p "$VPS_PASS" ssh -o StrictHostKeyChecking=no "$VPS_USER@$VPS_IP" << 'DEPLOY_EOF'
cd /opt/apex-logic-chatbot
tar xzf chatbot-deploy.tar.gz
rm chatbot-deploy.tar.gz

# Install Python and pip if needed
apt-get update -qq && apt-get install -y -qq python3 python3-pip python3-venv > /dev/null 2>&1

# Create virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt --quiet

# Create .env if not exists
if [ ! -f .env ]; then
cat > .env << 'ENV_EOF'
MONGO_URI=mongodb://127.0.0.1:27017/apex-logic
CHATBOT_PORT=8009
ADMIN_PASSWORD=admin
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASS=
SMTP_FROM=newsletter@apex-logic.net
SITE_URL=https://www.apex-logic.net
ENV_EOF
echo "📝 Created .env — please update with your settings"
fi

# Create systemd service
cat > /etc/systemd/system/apex-chatbot.service << 'SERVICE_EOF'
[Unit]
Description=Apex Logic Chatbot Microservice
After=network.target mongod.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/apex-logic-chatbot
EnvironmentFile=/opt/apex-logic-chatbot/.env
ExecStart=/opt/apex-logic-chatbot/venv/bin/python app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICE_EOF

# Reload and restart
systemctl daemon-reload
systemctl enable apex-chatbot
systemctl restart apex-chatbot

echo ""
echo "✅ Chatbot deployed!"
echo "🌐 Running on port 8009"
echo "🔍 Check status: systemctl status apex-chatbot"
echo "📜 View logs: journalctl -u apex-chatbot -f"
DEPLOY_EOF

rm /tmp/chatbot-deploy.tar.gz
echo ""
echo "✅ Deployment complete!"
echo "🤖 Chatbot running at http://$VPS_IP:$PORT"
echo "🏥 Health check: http://$VPS_IP:$PORT/health"
