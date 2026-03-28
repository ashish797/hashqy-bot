#!/bin/bash
# Ghost watchdog — restarts Ghost if it dies
# Run via: nohup bash /data/.openclaw/workspace/hashqy.bot/ghost-watchdog.sh &

while true; do
    # Check Ghost
    if ! pgrep -f "node current/index.js" > /dev/null 2>&1; then
        echo "[$(date)] Ghost is DOWN — restarting..."
        cd /data/hashqy.com
        NODE_ENV=production nohup node current/index.js >> /tmp/ghost.log 2>&1 &
        echo "[$(date)] Ghost restarted with PID $!"
    fi
    # Check nginx
    if ! pgrep nginx > /dev/null 2>&1; then
        echo "[$(date)] nginx is DOWN — restarting..."
        nginx 2>/dev/null
        echo "[$(date)] nginx restarted"
    fi
    sleep 30
done
