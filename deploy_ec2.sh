#!/bin/bash

# BridgeTheGap EC2 Deployment Script
# Run this as root or with sudo

echo "🚀 Starting BridgeTheGap EC2 Deployment..."

# Update system
sudo yum update -y

# Install required packages
sudo yum install -y python3 python3-pip git nginx

# Install Python dependencies
pip3 install --upgrade pip
pip3 install virtualenv

# Create application directory
sudo mkdir -p /var/www/bridgethegap
cd /var/www/bridgethegap

# Clone the repository
sudo git clone https://github.com/Atharv2504/BridgeTheGap.git .

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install -r requirements.txt
pip install gunicorn

# Create .env file
cat > .env << 'EOF'
# Flask Configuration
FLASK_SECRET_KEY=your_super_secret_flask_key_change_this_in_production

# AWS Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here
AWS_REGION=us-east-1
AWS_S3_BUCKET=your-s3-bucket-name
AWS_SNS_TOPIC_ARN=your-sns-topic-arn

# Database Configuration
DB_PATH=bridgethegap.db
EOF

# Set proper permissions
sudo chown -R ec2-user:ec2-user /var/www/bridgethegap
sudo chmod -R 755 /var/www/bridgethegap

# Create systemd service file
sudo tee /etc/systemd/system/bridgethegap.service > /dev/null << 'EOF'
[Unit]
Description=BridgeTheGap Flask Application
After=network.target

[Service]
User=ec2-user
Group=ec2-user
WorkingDirectory=/var/www/bridgethegap
Environment=PATH=/var/www/bridgethegap/venv/bin
ExecStart=/var/www/bridgethegap/venv/bin/gunicorn --workers 3 --bind unix:bridgethegap.sock -m 007 app:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Create nginx configuration
sudo tee /etc/nginx/conf.d/bridgethegap.conf > /dev/null << 'EOF'
server {
    listen 80;
    server_name your_domain.com;  # Replace with your domain or EC2 public IP

    location / {
        include proxy_params;
        proxy_pass http://unix:/var/www/bridgethegap/bridgethegap.sock;
        proxy_redirect off;
    }

    location /static {
        alias /var/www/bridgethegap/static;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Remove default nginx configuration
sudo rm -f /etc/nginx/conf.d/default.conf

# Start and enable services
sudo systemctl daemon-reload
sudo systemctl start bridgethegap
sudo systemctl enable bridgethegap
sudo systemctl start nginx
sudo systemctl enable nginx

# Configure firewall
sudo systemctl enable firewalld
sudo systemctl start firewalld
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload

# Initialize database
cd /var/www/bridgethegap
source venv/bin/activate
python init_db.py

echo "✅ BridgeTheGap deployment complete!"
echo "🌐 Your app should be available at http://your_domain.com"
echo "📝 Don't forget to:"
echo "   1. Update your_domain.com in nginx config"
echo "   2. Set real AWS credentials in .env file"
echo "   3. Configure security groups to allow HTTP/HTTPS traffic"
