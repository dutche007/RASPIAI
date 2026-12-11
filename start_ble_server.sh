#!/bin/bash
# Start Pocketbot BLE server using system Python (has dbus-python)

cd /home/bob/pocketbot

# Kill any existing server
pkill -f ble_server_hybrid 2>/dev/null || true
sleep 1

# Run with system Python instead of venv (to access system dbus-python)
/usr/bin/python3 ble_server_hybrid.py
