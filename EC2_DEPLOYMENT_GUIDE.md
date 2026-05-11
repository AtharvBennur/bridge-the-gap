# 🚀 BridgeTheGap EC2 Deployment Guide

## 📋 Prerequisites
- AWS EC2 instance (Amazon Linux 2)
- Domain name (optional)
- AWS credentials for S3/SNS

## 🔧 One-Click Deployment

### Step 1: Connect to EC2 Instance
```bash
ssh -i "your-key.pem" ec2-user@your-ec2-public-ip
```

### Step 2: Run Deployment Script
Copy and paste this entire command block:

```bash
curl -fsSL https://raw.githubusercontent.com/Atharv2504/BridgeTheGap/main/deploy_ec2.sh | sudo bash
```

Or manually copy the script content from `deploy_ec2.sh` and run it.

### Step 3: Configure Environment Variables
Edit the `.env` file with your actual credentials:

```bash
sudo nano /var/www/bridgethegap/.env
```

Replace with your values:
- `your_super_secret_flask_key_change_this_in_production` → Generate a secure key
- `your_aws_access_key_here` → Your AWS access key
- `your_aws_secret_key_here` → Your AWS secret key
- `your-s3-bucket-name` → Your S3 bucket name
- `your-sns-topic-arn` → Your SNS topic ARN

### Step 4: Update Domain
Edit nginx configuration:

```bash
sudo nano /etc/nginx/conf.d/bridgethegap.conf
```

Replace `your_domain.com` with your actual domain or EC2 public IP.

### Step 5: Restart Services
```bash
sudo systemctl restart bridgethegap
sudo systemctl restart nginx
```

## 🔒 Security Group Configuration
In AWS Console, allow inbound traffic:
- HTTP (Port 80)
- HTTPS (Port 443)
- SSH (Port 22)

## 📊 Monitoring Commands

### Check Application Status
```bash
sudo systemctl status bridgethegap
sudo systemctl status nginx
```

### View Logs
```bash
sudo journalctl -u bridgethegap -f
sudo tail -f /var/log/nginx/error.log
```

### Restart Services
```bash
sudo systemctl restart bridgethegap
sudo systemctl restart nginx
```

## 🔄 Updates and Maintenance

### Update Application
```bash
cd /var/www/bridgethegap
sudo git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart bridgethegap
```

### Backup Database
```bash
sudo cp /var/www/bridgethegap/bridgethegap.db /var/www/bridgethegap/backup_$(date +%Y%m%d).db
```

## 🌐 Access Your Application
- **HTTP**: `http://your-domain.com`
- **HTTPS**: Setup SSL certificate with Let's Encrypt (optional)

## 🆘 Troubleshooting

### Common Issues:
1. **Permission Denied**: Check file permissions with `ls -la /var/www/bridgethegap`
2. **Service Not Starting**: Check logs with `journalctl -u bridgethegap`
3. **502 Bad Gateway**: Check if gunicorn socket exists: `ls -la /var/www/bridgethegap/`
4. **Database Errors**: Ensure database file exists and has proper permissions

### Quick Fix Commands:
```bash
# Fix permissions
sudo chown -R ec2-user:ec2-user /var/www/bridgethegap
sudo chmod -R 755 /var/www/bridgethegap

# Restart everything
sudo systemctl restart bridgethegap
sudo systemctl restart nginx
```

## 📱 Production Considerations
- Use HTTPS with SSL certificate
- Set up regular backups
- Monitor AWS costs
- Use environment-specific configurations
- Set up monitoring and alerting

Your BridgeTheGap application is now live on EC2! 🎉
