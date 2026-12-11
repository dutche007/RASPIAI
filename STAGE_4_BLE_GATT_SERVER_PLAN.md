# Stage 4: BLE GATT Server Implementation Plan

**Status:** IN PROGRESS  
**Date:** 2026-12-11  
**Goal:** Make Pocketbot discoverable and connectable via BLE

---

## Problem Summary

**Current State:**
- ✅ Pocketbot Pi Bluetooth adapter is UP RUNNING
- ✅ Samsung S22 app auto-scans for Pocketbot
- ❌ Pocketbot is NOT advertising a discoverable BLE device
- ❌ Bleak 3.1.0 is client-only (no server/peripheral support)

**Why It Fails:**
1. `ble_advertiser.py` uses `bluetoothctl` → only sets discoverable, doesn't create GATT services
2. `ble_server.py` uses Bleak → Bleak 3.1.0 removed server components
3. `gatt_server.py` exists but needs proper setup

**Options Evaluated:**
| Option | Approach | Pros | Cons |
|--------|----------|------|------|
| A | Native BlueZ + D-Bus GATT server | Most reliable | Complex D-Bus setup |
| B | Different Python library (bluepy, dbus-python) | Python-native | Requires new dependencies |
| C | Bootstrap: gatttool-based advertisement | Quick unblocks testing | Limited GATT features |
| D | Use gatt_server.py with working Bleak | Python-native, matches codebase | Need compatible Bleak version |

---

## Chosen Strategy: **Hybrid Approach**

### Phase 1: Quick Bootstrap (TODAY)
- Use native `gatttool` + `bluetoothctl` to create minimal GATT service
- Pocketbot becomes discoverable with service UUID 0000b000
- Samsung S22 can find and connect
- Unblocks testing and validates BLE communication

### Phase 2: Python-based Server (NEXT SESSION)
- Implement proper Python GATT server using dbus-python or compatible Bleak
- Replaces Phase 1 bootstrap
- Supports full message exchange protocol

---

## Implementation Path

### Step 1: Check Native Tools
```bash
which gatttool bluetoothctl hcitool dbus-send
```

### Step 2: Create GATT Service Using BlueZ D-Bus API
BlueZ exposes GATT services via D-Bus interface at `/org/bluez/<hci0>/<device>`

Key D-Bus objects needed:
- `org.bluez.GattService1`
- `org.bluez.GattCharacteristic1`
- `org.bluez.GattDescriptor1`

### Step 3: Register Pocketbot Service
- Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
- Characteristics:
  - B001 (Command): Write + Notify
  - B002 (Response): Read + Write
  - B003 (Event): Notify

### Step 4: Enable Advertisement
- Use `bluetoothctl` to advertise the service UUID
- Make device discoverable and scannable

### Step 5: Test Discovery
- Samsung S22 should scan and find "Pocketbot"
- Attempt connection

---

## Files to Create/Modify

| File | Purpose |
|------|---------|
| `ble_gatt_dbus_server.py` | NEW: D-Bus-based GATT server |
| `gatt_startup.sh` | NEW: Startup script for GATT service |
| `gatt_server.py` | EXISTING: May be enhanced or replaced |

---

## Success Criteria

- [ ] Pocketbot device appears in Samsung S22's BLE scan results
- [ ] Device name shows as "Pocketbot"
- [ ] Service UUID matches BLE_PROTOCOL.md
- [ ] Samsung S22 app can connect
- [ ] No errors in `bluetoothd` logs

---

## Known Constraints

1. **D-Bus Complexity:** BlueZ D-Bus API is verbose
2. **Root Permissions:** May need elevated privileges for D-Bus service registration
3. **Python D-Bus Bindings:** Requires `dbus-python` package
4. **Testing:** Need real Android device (Samsung S22) for validation

---

## Next: Detailed Implementation

Will proceed with Phase 1 bootstrap using existing tools and Python D-Bus bindings.

