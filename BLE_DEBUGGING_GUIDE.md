# Pocketbot BLE Discovery Debugging Guide
## Using Laptop BLE to Find and Fix the Problem

### **Overview**
Your laptop's BLE adapter gives us a critical debugging tool. We can:
1. **Scan** for the Pi's BLE advertisement from your laptop (simulating Android)
2. **Parse** the actual BLE advertisement data to see what's being broadcast
3. **Compare** with what Android's S22 app expects
4. **Fix** the Pi's server to properly encode the service UUID

---

## **Phase 1: Diagnose the Problem (Laptop Scanner)**

### **Step 1.1: Install Bleak on Laptop**
If you haven't already:
```powershell
pip install bleak
```

### **Step 1.2: Run the BLE Scanner**
On your laptop, in `C:\RAS AI V4\pocketbot\`:
```powershell
python ble_scan_test.py
```

This script will:
- Scan for 10 seconds
- Look for "Pocketbot" device name
- Filter for service UUID `0000b000-0000-1000-8000-00805f9b34fb`
- **Parse and display the raw advertisement data**
- Tell you exactly what's being advertised

### **What to Look For:**

**SUCCESS (you want this):**
```
✅ FOUND 1 Pocketbot device(s)!
  Device: Pocketbot
  Address: B8:27:EB:04:BD:3E
  
  Advertised Service UUIDs:
    - 0000b000-0000-1000-8000-00805f9b34fb ✅ MATCH!
```

**FAILURE (current problem):**
```
❌ POCKETBOT NOT FOUND!
  Total devices found: 0
```

Or worse:
```
❌ POCKETBOT NOT FOUND!
  But found: "other-device" (no service UUIDs)
```

---

## **Phase 2: Understand the Problem**

### **Why Android Can't Find Pocketbot**

The Samsung S22 Buddy Companion app uses this filter:
```kotlin
// From BleManager.kt line 124
val filter = ScanFilter.Builder()
    .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
    .build()
```

This filter **ONLY** discovers devices that **advertise** the UUID `0000b000` in their BLE Advertisement Data (AD).

### **What's in BLE Advertisement Data?**

BLE sends a small packet (31 bytes max) with:
```
[Flags: Type 0x01] [Local Name: Type 0x09] [Service UUIDs: Type 0x07] ...
```

Each entry has:
- **Length** (1 byte) = data length
- **Type** (1 byte) = what kind of data
- **Value** (variable) = the actual data

### **The Problem**
The old `gatt_server.py` only advertised:
- Flags: `0x06`
- Local Name: "Pocketbot"

But it **FORGOT** the most important part:
- **Type 0x07: 128-bit Complete Service UUIDs**

So Android's filter couldn't find it!

---

## **Phase 3: Fix the Problem**

### **Step 3.1: Deploy Fixed GATT Server**

The new `gatt_server.py` **includes the service UUID in AD data**:

```python
# Type 0x07 = 128-bit Complete Service UUIDs
uuid_data = "10 07 fb 34 9b 5f 80 00 00 80 00 10 00 00 b0 00 00"
#          |^| ^^
#          | |  - Type 0x07
#          |  - Type is part of data
#           - Length 0x10 (16 bytes = 1 type byte + 15 UUID bytes)
```

The UUID `0000b000-0000-1000-8000-00805f9b34fb` is encoded **in little-endian format**:
```
0000b000-0000-1000-8000-00805f9b34fb
                ↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓
fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00
```

### **Step 3.2: Copy Updated File to Pi**

```powershell
# From C:\RAS AI V4\buddy-companion or your project root
scp pocketbot/gatt_server.py bob@pocketbot:/home/bob/pocketbot/
```

### **Step 3.3: Stop Old Server and Start New One**

```powershell
# Kill old server (if running)
ssh bob@pocketbot "pkill -f gatt_server.py"

# Start new server
ssh bob@pocketbot "/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py"
```

You should see:
```
╔════════════════════════════════════════════════════════════╗
║      POCKETBOT GATT SERVER - ENHANCED UUID ADVERTISER      ║
║      Broadcasting Service B000 for Android Discovery       ║
╚════════════════════════════════════════════════════════════╝

1. Checking Bluetooth adapter...
   ✅ hci0 is UP and RUNNING

2. Resetting advertisement (clear old data)...
   ✅ Advertisement reset

...

╔════════════════════════════════════════════════════════════╗
║ ✅ BLE ADVERTISEMENT WITH SERVICE UUID ACTIVE             ║
╚════════════════════════════════════════════════════════════╝

Advertisement Details:
  Device Name: Pocketbot
  Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
  AD Type 0x07: 128-bit Complete Service UUID (AD-encoded)
```

---

## **Phase 4: Verify the Fix**

### **Step 4.1: Scan from Laptop Again**

```powershell
# From C:\RAS AI V4\pocketbot\
python ble_scan_test.py
```

Now you should see:
```
✅ FOUND 1 Pocketbot device(s)!

Device: Pocketbot
Address: B8:27:EB:04:BD:3E

Advertised Service UUIDs:
  - 0000b000-0000-1000-8000-00805f9b34fb ✅ MATCH!

Parsed Advertisement Structure:
  [  0] Type 0x01 (Flags): 2 bytes
         02 01 06
  [  3] Type 0x09 (Local Name (complete)): 10 bytes
         50 6f 63 6b 65 74 62 6f 74
  [ 13] Type 0x07 (128-bit Service UUIDs (complete)): 16 bytes
         fb 34 9b 5f 80 00 00 80 00 10 00 00 00 b0 00 00  ← SERVICE UUID!
```

**Key indicators of SUCCESS:**
- ✅ Device discovered
- ✅ Service UUID matches
- ✅ Type 0x07 present in AD data
- ✅ UUID bytes in little-endian format

### **Step 4.2: Test on Android S22**

1. **Launch Buddy Companion app**
2. **Press "Scan"**
3. **Wait 20 seconds**
4. **Should see: "Pocketbot" in the device list**

---

## **Phase 5: Troubleshooting**

### **Problem: Laptop Scanner Still Doesn't Find It**

**Check 1: Is Bluetooth on Pi up?**
```powershell
ssh bob@pocketbot "hciconfig hci0"
```
Should show: `UP RUNNING`

If not:
```powershell
ssh bob@pocketbot "sudo hciconfig hci0 up"
```

**Check 2: Is Bluetooth RF-killed?**
```powershell
ssh bob@pocketbot "rfkill list"
```
Should show: `Soft blocked: no` for hci0

If soft-blocked:
```powershell
ssh bob@pocketbot "sudo rfkill unblock bluetooth"
```

**Check 3: Is GATT server running?**
```powershell
ssh bob@pocketbot "ps aux | grep gatt_server.py"
```

Should show the Python process running.

**Check 4: Check Bluetooth status**
```powershell
ssh bob@pocketbot "sudo systemctl status bluetooth"
```

Should show: `active (running)`

**Check 5: Enable Bluetooth service if needed**
```powershell
ssh bob@pocketbot "sudo systemctl start bluetooth"
```

### **Problem: Laptop Finds Pocketbot but No Service UUID**

This means the AD data isn't being set correctly. Run these diagnostics:

```powershell
ssh bob@pocketbot "sudo hcitool -i hci0 cmd 0x08 0x0008" 
# This shows current AD data (should show our UUID)
```

If the UUID isn't there, the `gatt_server.py` command failed. Check:
1. Is sudo working without password? (you should have configured this)
2. Are the bytes format correct?

**Workaround: Run gatt_server.py directly with more output**
```powershell
ssh bob@pocketbot "/home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py 2>&1 | head -50"
```

---

## **Phase 6: Next Steps After Discovery Works**

Once the laptop scanner finds Pocketbot with the service UUID:

### **Test BLE Connection from Laptop**
The scanner script can test connection:
```python
# Manual test - connect to Pocketbot and discover services
from bleak import BleakClient
import asyncio

async def test():
    async with BleakClient("B8:27:EB:04:BD:3E") as client:
        services = await client.get_services()
        for service in services:
            print(f"Service: {service.uuid}")
            for char in service.characteristics:
                print(f"  Characteristic: {char.uuid}")

asyncio.run(test())
```

### **Then Test on Android**
1. Launch Buddy Companion
2. Press Scan
3. Select Pocketbot
4. Watch logs on Pi:
   ```powershell
   ssh bob@pocketbot "tail -f /home/bob/pocketbot/*.log"
   ```

---

## **Files Changed This Session**

| File | Change |
|------|--------|
| `pocketbot/gatt_server.py` | **UPDATED**: Now includes Type 0x07 (128-bit Service UUID) in AD data |
| `pocketbot/ble_scan_test.py` | **NEW**: Laptop-based BLE scanner for debugging |

---

## **Quick Reference: Commands**

```powershell
# Deploy fixed server
scp pocketbot/gatt_server.py bob@pocketbot:/home/bob/pocketbot/

# Stop old, start new
ssh bob@pocketbot "pkill -f gatt_server.py; sleep 2; /home/bob/pocketbot_venv/bin/python3 /home/bob/pocketbot/gatt_server.py &"

# Test from laptop
python pocketbot/ble_scan_test.py

# Check Pi Bluetooth status
ssh bob@pocketbot "hciconfig; rfkill list; sudo systemctl status bluetooth"

# Check GATT server running
ssh bob@pocketbot "ps aux | grep gatt_server"
```

---

## **Expected Timeline**

1. **Deploy + Restart GATT Server**: 2-3 minutes
2. **Scan from Laptop**: 10 seconds (should find it)
3. **Test on Android S22**: 1-2 minutes (20-second scan)
4. **Connection test**: 1-2 minutes

**Total: ~20 minutes to full verification**

---

## **Summary**

The issue was: **Android filters by service UUID in BLE AD data, but we weren't encoding it there.**

The fix: **Updated gatt_server.py to include Type 0x07 (128-bit Service UUIDs) with the proper little-endian encoding of 0000b000.**

Verification: **Laptop BLE scanner confirms AD data contains the UUID, then Android S22 can find and connect to Pocketbot.**
