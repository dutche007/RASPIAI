#!/bin/bash
# Deploy BLE files to Raspberry Pi
# Run this FROM Windows (Git Bash, WSL, or similar) to copy BLE files to Pi

set -e

echo "=================================="
echo "Pocketbot BLE Deployment to Pi"
echo "=================================="

PI_USER="bob"
PI_HOST="pocketbot"
PI_DIR="/home/bob/pocketbot"

echo ""
echo "1. Installing Bleak on Pi..."
ssh ${PI_USER}@${PI_HOST} "pip3 install bleak>=0.21.0"

echo ""
echo "2. Copying BLE service definition..."
scp pocketbot/ble_service.py ${PI_USER}@${PI_HOST}:${PI_DIR}/

echo ""
echo "3. Copying BLE server implementation..."
scp pocketbot/ble_server.py ${PI_USER}@${PI_HOST}:${PI_DIR}/

echo ""
echo "4. Copying BLE test suite..."
scp pocketbot/test_ble_server.py ${PI_USER}@${PI_HOST}:${PI_DIR}/

echo ""
echo "5. Verifying deployment..."
ssh ${PI_USER}@${PI_HOST} "ls -la ${PI_DIR}/ble_*.py ${PI_DIR}/test_*.py"

echo ""
echo "=================================="
echo "✅ Deployment complete!"
echo "=================================="
echo ""
echo "Next steps on the Pi:"
echo "  cd ${PI_DIR}"
echo "  python3 test_ble_server.py"
echo ""
