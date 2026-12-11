package com.pocketbot.companion.ble

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothManager
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.ParcelUuid
import android.util.Log
import androidx.core.app.ActivityCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.UUID

class BleManager(private val context: Context) {
    private val bluetoothManager: BluetoothManager? =
        context.getSystemService(Context.BLUETOOTH_SERVICE) as? BluetoothManager
    private val bluetoothAdapter: BluetoothAdapter? = bluetoothManager?.adapter
    private val bleScanner = bluetoothAdapter?.bluetoothLeScanner

    private var gatt: BluetoothGatt? = null
    private var isScanning = false
    
    // Phase 6: Tool request handler
    private lateinit var toolRequestHandler: ToolRequestHandler

    // UUIDs from BLE_PROTOCOL.md
    companion object {
        const val TAG = "BleManager"

        // Pocketbot Custom GATT Service
        val POCKETBOT_SERVICE_UUID = UUID.fromString("0000B000-0000-1000-8000-00805F9B34FB")
        val COMMAND_CHAR_UUID = UUID.fromString("0000B001-0000-1000-8000-00805F9B34FB")
        val RESPONSE_CHAR_UUID = UUID.fromString("0000B002-0000-1000-8000-00805F9B34FB")
        val EVENT_CHAR_UUID = UUID.fromString("0000B003-0000-1000-8000-00805F9B34FB")

        // Client Characteristic Configuration Descriptor
        val CCCD_UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")

        // Pocketbot device name
        const val POCKETBOT_NAME = "Pocketbot"
    }

    // State flows
    private val _connectionState = MutableStateFlow(BleConnectionState.IDLE)
    val connectionState: StateFlow<BleConnectionState> = _connectionState

    private val _discoveredDevices = MutableStateFlow<List<BleDevice>>(emptyList())
    val discoveredDevices: StateFlow<List<BleDevice>> = _discoveredDevices

    private val _connectedDevice = MutableStateFlow<BleDevice?>(null)
    val connectedDevice: StateFlow<BleDevice?> = _connectedDevice

    private val _diagnosticLog = MutableStateFlow<List<String>>(listOf("BleManager initialized"))
    val diagnosticLog: StateFlow<List<String>> = _diagnosticLog

    private val _rssi = MutableStateFlow(0)
    val rssi: StateFlow<Int> = _rssi
    
    // Initialize tool handler
    init {
        toolRequestHandler = ToolRequestHandler(context, this)
    }

    fun isBluetoothAvailable(): Boolean {
        return bluetoothAdapter != null && bluetoothAdapter!!.isEnabled
    }

    fun hasRequiredPermissions(): Boolean {
        val scanPermission = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            ActivityCompat.checkSelfPermission(context, Manifest.permission.BLUETOOTH_SCAN)
        } else {
            PackageManager.PERMISSION_GRANTED
        }

        val connectPermission = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            ActivityCompat.checkSelfPermission(context, Manifest.permission.BLUETOOTH_CONNECT)
        } else {
            PackageManager.PERMISSION_GRANTED
        }

        return scanPermission == PackageManager.PERMISSION_GRANTED &&
               connectPermission == PackageManager.PERMISSION_GRANTED
    }

    @SuppressLint("MissingPermission")
    fun startScanning() {
        if (isScanning) {
            addLog("Already scanning")
            return
        }

        if (!hasRequiredPermissions()) {
            addLog("❌ Missing Bluetooth permissions")
            _connectionState.value = BleConnectionState.ERROR
            return
        }

        if (!isBluetoothAvailable()) {
            addLog("❌ Bluetooth not available or disabled")
            _connectionState.value = BleConnectionState.ERROR
            return
        }

        isScanning = true
        _connectionState.value = BleConnectionState.SCANNING
        _discoveredDevices.value = emptyList()
        addLog("🔍 Scanning for Pocketbot...")

        val scanFilter = ScanFilter.Builder()
            .setServiceUuid(ParcelUuid(POCKETBOT_SERVICE_UUID))
            .build()

        val scanSettings = ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
            .build()

        bleScanner?.startScan(
            listOf(scanFilter),
            scanSettings,
            scanCallback
        )
    }

    @SuppressLint("MissingPermission")
    fun stopScanning() {
        if (isScanning) {
            isScanning = false
            bleScanner?.stopScan(scanCallback)
            _connectionState.value = BleConnectionState.IDLE
            addLog("⏹️ Scanning stopped")
        }
    }

    private val scanCallback = object : ScanCallback() {
        @SuppressLint("MissingPermission")
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            val device = result.device
            val name = device.name ?: "Unknown"
            val rssi = result.rssi

            val bleDevice = BleDevice(
                address = device.address,
                name = name,
                rssi = rssi
            )

            val currentDevices = _discoveredDevices.value.toMutableList()
            val existingIndex = currentDevices.indexOfFirst { it.address == device.address }

            if (existingIndex >= 0) {
                currentDevices[existingIndex] = bleDevice
            } else {
                currentDevices.add(bleDevice)
                addLog("✅ Found: $name (${device.address}) RSSI: $rssi dBm")
            }

            _discoveredDevices.value = currentDevices

            // Auto-connect to Pocketbot
            if (name.contains(POCKETBOT_NAME, ignoreCase = true)) {
                stopScanning()
                connectToDevice(bleDevice)
            }
        }

        override fun onScanFailed(errorCode: Int) {
            addLog("❌ Scan failed with error code: $errorCode")
            _connectionState.value = BleConnectionState.ERROR
            isScanning = false
        }
    }

    @SuppressLint("MissingPermission")
    fun connectToDevice(device: BleDevice) {
        if (!hasRequiredPermissions()) {
            addLog("❌ Missing Bluetooth permissions")
            return
        }

        stopScanning()
        _connectionState.value = BleConnectionState.CONNECTING
        addLog("🔗 Connecting to ${device.name}...")

        val bluetoothDevice = bluetoothAdapter?.getRemoteDevice(device.address)
        if (bluetoothDevice == null) {
            addLog("❌ Failed to get remote device")
            _connectionState.value = BleConnectionState.ERROR
            return
        }

        gatt = bluetoothDevice.connectGatt(context, false, gattCallback)
    }

    @SuppressLint("MissingPermission")
    fun disconnectDevice() {
        if (gatt == null) {
            addLog("Not connected")
            return
        }

        _connectionState.value = BleConnectionState.DISCONNECTING
        addLog("🔌 Disconnecting...")
        gatt?.disconnect()
        gatt?.close()
        gatt = null
        _connectedDevice.value = null
        _connectionState.value = BleConnectionState.DISCONNECTED
        addLog("❌ Disconnected")
    }
    
    /**
     * Phase 6: Send tool response back to Pi via B001.
     * Called by ToolRequestHandler after executing a tool.
     */
    @SuppressLint("MissingPermission")
    fun sendToolResponse(responseJson: String) {
        if (gatt == null) {
            addLog("❌ Cannot send tool response: not connected")
            return
        }
        
        val service = gatt!!.getService(POCKETBOT_SERVICE_UUID)
        val commandChar = service?.getCharacteristic(COMMAND_CHAR_UUID)
        
        if (commandChar == null) {
            addLog("❌ Cannot send tool response: characteristic not found")
            return
        }
        
        try {
            commandChar.value = responseJson.toByteArray(Charsets.UTF_8)
            gatt!!.writeCharacteristic(commandChar)
            addLog("📤 Tool response sent: ${responseJson.take(50)}...")
        } catch (e: Exception) {
            addLog("❌ Error sending tool response: ${e.message}")
        }
    }

    @SuppressLint("MissingPermission")
    private val gattCallback = object : BluetoothGattCallback() {
        override fun onConnectionStateChange(gatt: BluetoothGatt, status: Int, newState: Int) {
            Log.d(TAG, "onConnectionStateChange: status=$status, newState=$newState")

            when (newState) {
                BluetoothGatt.STATE_CONNECTED -> {
                    addLog("✅ Connected!")
                    _connectionState.value = BleConnectionState.DISCOVERING_SERVICES
                    addLog("🔎 Discovering services...")
                    gatt.discoverServices()
                }

                BluetoothGatt.STATE_DISCONNECTED -> {
                    addLog("❌ Disconnected")
                    _connectionState.value = BleConnectionState.DISCONNECTED
                    _connectedDevice.value = null
                    gatt.close()
                }

                else -> {
                    addLog("⚠️ Connection state: $newState")
                }
            }
        }

        @SuppressLint("MissingPermission")
        override fun onServicesDiscovered(gatt: BluetoothGatt, status: Int) {
            Log.d(TAG, "onServicesDiscovered: status=$status")

            if (status != BluetoothGatt.GATT_SUCCESS) {
                addLog("❌ Service discovery failed: $status")
                _connectionState.value = BleConnectionState.ERROR
                return
            }

            addLog("✅ Services discovered")
            val service = gatt.getService(POCKETBOT_SERVICE_UUID)

            if (service == null) {
                addLog("❌ Pocketbot service not found")
                _connectionState.value = BleConnectionState.ERROR
                return
            }

            addLog("✅ Found Pocketbot service (B000)")

            // Subscribe to Command characteristic (B001)
            val commandChar = service.getCharacteristic(COMMAND_CHAR_UUID)
            if (commandChar != null) {
                subscribeToCharacteristic(gatt, commandChar)
            } else {
                addLog("⚠️ Command characteristic not found")
            }
            
            // Subscribe to Response characteristic (B002) for tool requests
            val responseChar = service.getCharacteristic(RESPONSE_CHAR_UUID)
            if (responseChar != null) {
                subscribeToCharacteristic(gatt, responseChar)
                addLog("✅ Subscribed to Response characteristic (B002) for tool requests")
            } else {
                addLog("⚠️ Response characteristic not found")
            }

            // Subscribe to Event characteristic (B003)
            val eventChar = service.getCharacteristic(EVENT_CHAR_UUID)
            if (eventChar != null) {
                subscribeToCharacteristic(gatt, eventChar)
            } else {
                addLog("⚠️ Event characteristic not found")
            }

            _connectionState.value = BleConnectionState.CONNECTED
            addLog("🎉 Ready for communication")
        }

        override fun onCharacteristicRead(
            gatt: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic,
            status: Int
        ) {
            Log.d(TAG, "onCharacteristicRead: ${characteristic.uuid}, status=$status")
        }

        @SuppressLint("MissingPermission")
        override fun onCharacteristicWrite(
            gatt: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic,
            status: Int
        ) {
            Log.d(TAG, "onCharacteristicWrite: ${characteristic.uuid}, status=$status")
            if (status == BluetoothGatt.GATT_SUCCESS) {
                addLog("✅ Response sent")
            } else {
                addLog("❌ Write failed: $status")
            }
        }

        override fun onCharacteristicChanged(
            gatt: BluetoothGatt,
            characteristic: BluetoothGattCharacteristic
        ) {
            Log.d(TAG, "onCharacteristicChanged: ${characteristic.uuid}")

            when (characteristic.uuid) {
                COMMAND_CHAR_UUID -> {
                    val data = characteristic.value?.let { String(it, Charsets.UTF_8) } ?: ""
                    addLog("📨 Command received: ${data.take(50)}...")
                }
                
                RESPONSE_CHAR_UUID -> {
                    // Phase 6: Handle tool requests on B002
                    val data = characteristic.value?.let { String(it, Charsets.UTF_8) } ?: ""
                    addLog("🔧 Tool request received: ${data.take(50)}...")
                    toolRequestHandler.handleToolRequest(data, gatt, characteristic)
                }

                EVENT_CHAR_UUID -> {
                    val data = characteristic.value?.let { String(it, Charsets.UTF_8) } ?: ""
                    addLog("📡 Event received: ${data.take(50)}...")
                }
            }
        }

        override fun onReadRemoteRssi(gatt: BluetoothGatt, rssi: Int, status: Int) {
            if (status == BluetoothGatt.GATT_SUCCESS) {
                _rssi.value = rssi
                Log.d(TAG, "RSSI: $rssi dBm")
            }
        }

        override fun onDescriptorWrite(
            gatt: BluetoothGatt,
            descriptor: BluetoothGattDescriptor,
            status: Int
        ) {
            Log.d(TAG, "onDescriptorWrite: ${descriptor.uuid}, status=$status")
        }
    }

    @SuppressLint("MissingPermission")
    private fun subscribeToCharacteristic(gatt: BluetoothGatt, characteristic: BluetoothGattCharacteristic) {
        gatt.setCharacteristicNotification(characteristic, true)

        val descriptor = characteristic.getDescriptor(CCCD_UUID)
        if (descriptor != null) {
            descriptor.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
            gatt.writeDescriptor(descriptor)
            addLog("✅ Subscribed to ${characteristic.uuid}")
        }
    }

    private fun addLog(message: String) {
        val timestamp = java.text.SimpleDateFormat("HH:mm:ss").format(java.util.Date())
        val logEntry = "[$timestamp] $message"
        _diagnosticLog.value = (_diagnosticLog.value + logEntry).takeLast(100)
        Log.d(TAG, message)
    }

    fun clearLog() {
        _diagnosticLog.value = emptyList()
    }
}
