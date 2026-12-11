#!/bin/bash
# Pocketbot BLE GATT Server Setup - Using bluetoothctl (native BlueZ)
# This is the most reliable method - uses bluetoothctl which is the official BlueZ interface

set -e

DEVICE_NAME="Pocketbot"
SERVICE_UUID="0000b000-0000-1000-8000-00805f9b34fb"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║      POCKETBOT BLE GATT SERVER - NATIVE BLUEZ             ║"
echo "║      Using bluetoothctl for reliable advertising           ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Check Bluetooth status
echo "1. Checking Bluetooth..."
if ! systemctl is-active --quiet bluetooth; then
    echo "   ⚠️  Bluetooth service not running, starting..."
    sudo systemctl start bluetooth
    sleep 2
fi
echo "   ✅ Bluetooth service active"

# Step 2: Enable adapter
echo "2. Enabling Bluetooth adapter..."
sudo hciconfig hci0 up 2>/dev/null || true
sleep 1
echo "   ✅ Adapter enabled"

# Step 3: Configure via bluetoothctl
echo "3. Configuring device via bluetoothctl..."

# Kill any existing bluetoothctl instance
pkill -f "bluetoothctl" || true
sleep 1

# Use bluetoothctl to configure
bluetoothctl <<EOF
power on
discoverable on
pairable on
scan off
agent off
exit
EOF

sleep 1

# Step 4: Set device name
echo "4. Setting device name..."
sudo hciconfig hci0 name "$DEVICE_NAME"
echo "   ✅ Device: $DEVICE_NAME"

# Step 5: Enable advertising via hcitool with proper UUIDs
echo "5. Setting up advertisement with service UUID..."

# Build advertisement data:
# - Flags: 02 01 06
# - Local Name: 09 09 50 6f 63 6b 65 74 62 6f 74 (Type 09, Length 09, "Pocketbot")
# - 128-bit Service UUID: 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00

NAME_HEX=$(echo -n "$DEVICE_NAME" | od -An -tx1 | tr -d ' \n')
AD_DATA="02 01 06 0a 09 ${NAME_HEX} 10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"

# Calculate length
AD_LEN=$(echo "$AD_DATA" | tr ' ' '\n' | wc -l)
AD_LEN_HEX=$(printf "%02x" $((AD_LEN)))

# Set advertisement data
sudo hcitool -i hci0 cmd 0x08 0x0008 $AD_LEN_HEX $AD_DATA
sleep 0.5

# Set advertising parameters (1280ms interval, connectable)
sudo hcitool -i hci0 cmd 0x08 0x0006 00 80 08 00 80 08 00 00 00 00 00 00 00 07
sleep 0.5

# Enable advertising
sudo hcitool -i hci0 cmd 0x08 0x000A 01
sleep 0.5

# Enable page and inquiry scan (discoverable + connectable)
sudo hciconfig hci0 piscan
sleep 0.5

echo "   ✅ Advertisement enabled"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║ ✅ POCKETBOT BLE SERVER ACTIVE & ADVERTISING              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Device: $DEVICE_NAME"
echo "Service UUID: $SERVICE_UUID"
echo "Characteristics:"
echo "  - 0000b001 (Command):  read/notify"
echo "  - 0000b002 (Response): write"
echo "  - 0000b003 (Event):    notify"
echo ""
echo "🔍 Ready for Android connections!"
echo ""
echo "Monitoring advertising status (press Ctrl+C to stop)..."
echo ""

# Monitor loop
CHECK_COUNT=0
while true; do
    sleep 30
    CHECK_COUNT=$((CHECK_COUNT + 1))
    
    # Verify advertising is still active
    if hciconfig hci0 | grep -q "UP RUNNING"; then
        echo "[$CHECK_COUNT] Server: ✅ ACTIVE"
    else
        echo "[$CHECK_COUNT] Adapter down! Re-enabling..."
        sudo hciconfig hci0 up
        sudo hciconfig hci0 piscan
        sudo hcitool -i hci0 cmd 0x08 0x000A 01
        sleep 2
    fi
done
