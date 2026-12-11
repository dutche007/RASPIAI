# QUICK FIX: hcidump Not Found

**Problem**: `sudo hcidump: command not found`  
**Cause**: bluez-tools not installed  
**Fix**: 2 options (choose one)

---

## Option A: Install hcidump (Recommended) ⭐

**Step 1: SSH to Pi**
```bash
ssh bob@10.235.252.153
```

**Step 2: Update package list**
```bash
sudo apt-get update
```

**Step 3: Install bluez-tools**
```bash
sudo apt-get install -y bluez-tools
```

This will install:
- `hcidump` - HCI packet capture
- `hcitool` - HCI tool for device scanning
- Other Bluetooth utilities

**Step 4: Try again**
```bash
sudo hcidump -i hci0 -R
```

**Expected output**:
```
> 04 3E 2B 02 01 00 01 3E BD 04 EB 27 B8 1F 02 01 06 1B FF 4C 00...
(continuous hex stream, one line per second)
```

**If you see this**: ✅ Success! Proceed with diagnostic.

---

## Option B: Use hcitool lescan (If you don't want to install)

**Works if**: hcitool is already available (usually pre-installed)

```bash
ssh bob@10.235.252.153

# Check if hcitool exists
which hcitool

# If found, use this for packet discovery:
sudo hcitool -i hci0 lescan --duplicates

# Expected output:
# LE Scan ...
# B8:27:EB:04:BD:3E Pocketbot
# B8:27:EB:04:BD:3E (unknown)
# ... (repeats)
```

**Pros**: No installation needed  
**Cons**: Doesn't show raw packet data, less detail

---

## Option C: Use btmon (Alternative monitoring)

**Works if**: btmon is pre-installed

```bash
ssh bob@10.235.252.153
sudo btmon
```

**Expected output**:
```
Bluetooth monitor ver 5.xx
...
@ MGMT Event: Device Found (0x0012) plen 44
  BD Address: B8:27:EB:04:BD:3E (Raspberry Pi)
  Address type: Random
  RSSI: -65 dBm
  Flags: 0x06
  TX power: 0
  Local name (complete): Pocketbot
  Service UUIDs (complete): 0000b000-0000-1000-8000-00805f9b34fb
```

**Pros**: Shows parsed data nicely  
**Cons**: Different format than hcidump

---

## RECOMMENDED APPROACH

1. **Install hcidump** (Option A)
   - Best for packet-level debugging
   - Standard tool for BLE work
   - Works with diagnostic guide

2. **Then continue** with the 5-terminal diagnostic:
   - Terminal 1: hcidump
   - Terminal 2: bluetoothctl scan
   - Terminal 3: bluetoothctl info
   - Terminal 4: nRF Connect on S22
   - Terminal 5: Code review

---

## INSTALL TAKES ~2 MINUTES

```bash
ssh bob@10.235.252.153
sudo apt-get update && sudo apt-get install -y bluez-tools
sudo hcidump -i hci0 -R
```

Done! Ready to proceed with diagnostic.

---

## IF INSTALLATION FAILS

**Try alternative approaches**:

1. Check if bluez is installed:
   ```bash
   apt list --installed | grep -i bluez
   ```

2. Try different package:
   ```bash
   sudo apt-get install -y bluez
   # or
   sudo apt-get install -y bluetooth
   ```

3. Fall back to hcitool or btmon (should already exist)

---

## NEXT STEP

Once hcidump is installed or you have an alternative:

👉 Continue with **[EXECUTE_NOW_BLE_VERIFY.md](C:/RAS%20AI%20V4/EXECUTE_NOW_BLE_VERIFY.md)**

The diagnostic is the same, just replace hcidump with your chosen tool.

---

**Expected duration**: 2 minutes to install  
**Then**: 10 minutes for full diagnostic
