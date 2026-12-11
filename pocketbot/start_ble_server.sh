#!/bin/bash
# Pocketbot BLE GATT Server Startup Script
# Start the proper D-Bus-based GATT server

cd /home/bob/pocketbot

# Kill any existing servers
sudo pkill -f 'python3 gatt' 2>/dev/null || true
sleep 1

# Start the new server with logging
python3 gatt_server_fixed.py &

# Save PID
echo $! > /tmp/pocketbot_gatt.pid

# Keep monitoring
wait
