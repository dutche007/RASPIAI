#!/bin/bash
# Pi BLE Setup Troubleshooting

echo "=================================="
echo "Pocketbot Pi BLE Setup Check"
echo "=================================="

echo ""
echo "1. Check Python availability..."
which python3
python3 --version
which python
python --version

echo ""
echo "2. Check pip availability..."
python3 -m pip --version
# OR
pip3 --version

echo ""
echo "3. Check Bluetooth status..."
sudo systemctl status bluetooth

echo ""
echo "4. Check user group membership..."
groups

echo ""
echo "5. Check Bluetooth adapter..."
sudo hciconfig

echo ""
echo "6. List connected Bluetooth devices..."
sudo bluetoothctl list

echo ""
echo "=================================="
echo "Issues found:"
echo "=================================="
echo ""
echo "If pip3 not found, try:"
echo "  sudo apt-get update"
echo "  sudo apt-get install python3-pip"
echo ""
echo "If not in bluetooth group:"
echo "  sudo usermod -a -G bluetooth \$USER"
echo "  # Then log out and log back in"
echo ""
echo "If Bluetooth not running:"
echo "  sudo systemctl start bluetooth"
echo "  sudo systemctl enable bluetooth"
echo ""
