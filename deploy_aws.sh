#!/bin/bash
set -e

echo "Deploying Scopus Awards application..."

# Create necessary directories
mkdir -p scratch data static

# Ensure .env exists
if [ ! -f .env ]; then
    echo "Creating a default .env file..."
    echo "DATABASE_URL=postgresql://postgres:postgrespassword@db:5432/scopus_awards" > .env
fi

# Build and start the docker-compose stack
docker-compose down
docker-compose up -d --build

echo "Application deployed successfully. Waiting for services to start..."
sleep 10

# Set up the weekly cron job inside the host to trigger the python script inside the container
CRON_CMD="0 2 * * 0 docker exec pythonproject4-web-1 python /app/auto_import.py >> /tmp/scopus_auto_import.log 2>&1"
(crontab -l 2>/dev/null | grep -v "auto_import.py"; echo "$CRON_CMD") | crontab -

echo "Weekly auto-import cron job set for Sundays at 2:00 AM."
echo "Deployment complete! Application is running on port 8006."
