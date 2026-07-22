#!/bin/bash
set -e

echo "Deploying Scopus Awards application on AWS..."

cd /home/ubuntu/scopus_awards
mv docker-compose.aws.yml docker-compose.yml

# Create necessary directories
mkdir -p scratch data static

# Build and start the docker-compose stack
sudo docker compose down || true
sudo docker compose up -d --build

echo "Application deployed successfully. Waiting for services to start..."
sleep 10

# Set up the weekly cron job
CRON_CMD="0 2 * * 1 docker exec scopus_awards-web-1 python /app/auto_import.py >> /tmp/scopus_auto_import.log 2>&1"
(crontab -l 2>/dev/null | grep -v "auto_import.py"; echo "$CRON_CMD") | crontab -

echo "Weekly auto-import cron job set."
