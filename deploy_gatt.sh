#!/bin/bash
# Deploy GATT server to Pocketbot Pi

echo "STAGE 4: BLE GATT Server Deployment"
echo "======================================"
echo ""

PI_USER="bob"
PI_HOST="10.235.252.153"
PI_HOME="/home/bob"

echo "Step 1: Stopping any existing GATT servers..."
ssh ${PI_USER}@${PI_HOST} "pkill -9 -f 'gatt_service_dbus' || true"
sleep 1

echo "Step 2: Starting new GATT server..."
ssh ${PI_USER}@${PI_HOST} "cd ${PI_HOME}/pocketbot && nohup ${PI_HOME}/pocketbot_venv/bin/python3 gatt_service_dbus.py >/tmp/gatt.log 2>&1 &"
sleep 3

echo ""
echo "Step 3: Checking process status..."
ssh ${PI_USER}@${PI_HOST} "ps aux | grep gatt_service_dbus | grep -v grep || echo 'No process found'"

echo ""
echo "Step 4: Checking server log..."
ssh ${PI_USER}@${PI_HOST} "cat /tmp/gatt.log"

echo ""
echo "Step 5: Verifying Bluetooth adapter status..."
ssh ${PI_USER}@${PI_HOST} "hciconfig hci0"

echo ""
echo "Step 6: Testing BLE discoverability..."
ssh ${PI_USER}@${PI_HOST} "bluetoothctl discoverable"
