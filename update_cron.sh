#!/bin/bash
sudo docker cp /home/ubuntu/scopus_awards/auto_import.py scopus_awards-web-1:/app/auto_import.py
sudo docker cp /home/ubuntu/scopus_awards/awards_routes.py scopus_awards-web-1:/app/awards_routes.py
sudo docker restart scopus_awards-web-1
CRON_CMD="0 2 * * 2 sudo docker exec scopus_awards-web-1 python /app/auto_import.py >> /tmp/scopus_auto_import.log 2>&1"
(crontab -l 2>/dev/null | grep -v 'auto_import.py'; echo "$CRON_CMD") | crontab -
echo "Cron updated successfully"
crontab -l
