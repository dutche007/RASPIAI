package com.pocketbot.companion

import android.Manifest
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.pocketbot.companion.ble.BleManager
import com.pocketbot.companion.ble.BleConnectionState
import com.pocketbot.companion.ui.theme.BuddyCompanionTheme
import kotlinx.coroutines.flow.collectLatest

class MainActivity : ComponentActivity() {
    private lateinit var bleManager: BleManager

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val allGranted = permissions.values.all { it }
        if (allGranted) {
            bleManager.startScanning()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        bleManager = BleManager(this)
        requestRequiredPermissions()

        setContent {
            BuddyCompanionTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    BuddyCompanionScreen(bleManager)
                }
            }
        }
    }

    private fun requestRequiredPermissions() {
        val requiredPermissions = mutableListOf<String>()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            requiredPermissions.add(Manifest.permission.BLUETOOTH_SCAN)
            requiredPermissions.add(Manifest.permission.BLUETOOTH_CONNECT)
        }

        requiredPermissions.add(Manifest.permission.ACCESS_FINE_LOCATION)
        requiredPermissions.add(Manifest.permission.ACCESS_COARSE_LOCATION)

        val permissionsNeeded = requiredPermissions.filter {
            ContextCompat.checkSelfPermission(this, it) != PackageManager.PERMISSION_GRANTED
        }

        if (permissionsNeeded.isNotEmpty()) {
            permissionLauncher.launch(permissionsNeeded.toTypedArray())
        } else {
            // All permissions already granted, start scanning immediately
            bleManager.startScanning()
        }
    }
}

@Composable
fun BuddyCompanionScreen(bleManager: BleManager) {
    val connectionState by bleManager.connectionState.collectAsState()
    val discoveredDevices by bleManager.discoveredDevices.collectAsState()
    val connectedDevice by bleManager.connectedDevice.collectAsState()
    val diagnosticLog by bleManager.diagnosticLog.collectAsState()
    val rssi by bleManager.rssi.collectAsState()

    val statusText = when (connectionState) {
        BleConnectionState.IDLE -> "Ready"
        BleConnectionState.SCANNING -> "Scanning..."
        BleConnectionState.DEVICE_FOUND -> "Device Found"
        BleConnectionState.CONNECTING -> "Connecting..."
        BleConnectionState.CONNECTED -> "Connected ✓"
        BleConnectionState.DISCOVERING_SERVICES -> "Discovering Services..."
        BleConnectionState.DISCONNECTING -> "Disconnecting..."
        BleConnectionState.DISCONNECTED -> "Disconnected"
        BleConnectionState.ERROR -> "Error ✗"
    }

    val statusColor = when (connectionState) {
        BleConnectionState.CONNECTED -> 0xFF4CAF50 // Green
        BleConnectionState.SCANNING, BleConnectionState.CONNECTING, BleConnectionState.DISCOVERING_SERVICES -> 0xFFFFC107 // Amber
        BleConnectionState.ERROR -> 0xFFF44336 // Red
        else -> 0xFF9E9E9E // Gray
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        // Title
        Text(
            text = "Buddy Companion",
            style = MaterialTheme.typography.headlineLarge,
            color = MaterialTheme.colorScheme.onBackground,
            modifier = Modifier.padding(bottom = 16.dp)
        )

        // Status Card
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 16.dp),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.surfaceVariant
            )
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(16.dp)
            ) {
                Text(
                    text = "Bluetooth Status",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(modifier = Modifier.height(8.dp))
                Text(
                    text = statusText,
                    style = MaterialTheme.typography.headlineSmall,
                    color = androidx.compose.ui.graphics.Color(statusColor)
                )
                if (connectedDevice != null) {
                    Spacer(modifier = Modifier.height(8.dp))
                    Text(
                        text = "${connectedDevice!!.name} (${connectedDevice!!.address})",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                    if (connectionState == BleConnectionState.CONNECTED) {
                        Text(
                            text = "RSSI: $rssi dBm",
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }

        // Buttons Row
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 16.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Button(
                onClick = {
                    if (connectionState == BleConnectionState.SCANNING) {
                        bleManager.stopScanning()
                    } else {
                        bleManager.startScanning()
                    }
                },
                modifier = Modifier.weight(1f),
                enabled = connectionState != BleConnectionState.CONNECTING && 
                         connectionState != BleConnectionState.DISCOVERING_SERVICES
            ) {
                Text(if (connectionState == BleConnectionState.SCANNING) "Stop" else "Scan")
            }

            Button(
                onClick = {
                    if (connectedDevice != null) {
                        bleManager.disconnectDevice()
                    }
                },
                modifier = Modifier.weight(1f),
                enabled = connectionState == BleConnectionState.CONNECTED
            ) {
                Text("Disconnect")
            }

            Button(
                onClick = {
                    bleManager.clearLog()
                },
                modifier = Modifier.weight(1f)
            ) {
                Text("Clear Log")
            }
        }

        // Discovered Devices Section
        if (discoveredDevices.isNotEmpty()) {
            Text(
                text = "Discovered Devices (${discoveredDevices.size})",
                style = MaterialTheme.typography.labelMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                modifier = Modifier
                    .align(Alignment.Start)
                    .padding(bottom = 8.dp)
            )
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .heightIn(max = 150.dp)
                    .padding(bottom = 16.dp),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.surfaceVariant
                )
            ) {
                LazyColumn(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(12.dp)
                ) {
                    items(discoveredDevices) { device ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(bottom = 8.dp),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = device.name ?: "Unknown",
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                                Text(
                                    text = device.address,
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            Text(
                                text = "${device.rssi} dBm",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
            }
        }

        // Diagnostic Log Section
        Text(
            text = "Diagnostic Log",
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier
                .align(Alignment.Start)
                .padding(bottom = 8.dp)
        )
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f)
                .padding(bottom = 8.dp),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.surfaceVariant
            )
        ) {
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(12.dp),
                reverseLayout = true
            ) {
                items(diagnosticLog.size) { index ->
                    Text(
                        text = diagnosticLog[diagnosticLog.size - 1 - index],
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(bottom = 4.dp)
                    )
                }
            }
        }
    }
}
