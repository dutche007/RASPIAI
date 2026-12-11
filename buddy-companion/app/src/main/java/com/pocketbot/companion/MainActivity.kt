package com.pocketbot.companion

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.pocketbot.companion.ui.theme.BuddyCompanionTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            BuddyCompanionTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    BuddyCompanionScreen()
                }
            }
        }
    }
}

@Composable
fun BuddyCompanionScreen() {
    var bluetoothStatus by remember { mutableStateOf("Disconnected") }
    var statusColor by remember { mutableStateOf(0xFF9E9E9E) } // Gray
    var diagnosticLog by remember { mutableStateOf(listOf("App started")) }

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
                    text = bluetoothStatus,
                    style = MaterialTheme.typography.headlineSmall,
                    color = MaterialTheme.colorScheme.onBackground
                )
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
                    bluetoothStatus = "Scanning..."
                    diagnosticLog = diagnosticLog + listOf("Scan started")
                },
                modifier = Modifier.weight(1f)
            ) {
                Text("Scan")
            }
            Button(
                onClick = {
                    bluetoothStatus = "Connecting..."
                    diagnosticLog = diagnosticLog + listOf("Connecting...")
                },
                modifier = Modifier.weight(1f)
            ) {
                Text("Connect")
            }
            Button(
                onClick = {
                    bluetoothStatus = "Disconnected"
                    diagnosticLog = diagnosticLog + listOf("Disconnected")
                },
                modifier = Modifier.weight(1f)
            ) {
                Text("Clear")
            }
        }

        // Discovered Devices Section
        Text(
            text = "Discovered Devices",
            style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier
                .align(Alignment.Start)
                .padding(bottom = 8.dp)
        )
        Card(
            modifier = Modifier
                .fillMaxWidth()
                .height(80.dp)
                .padding(bottom = 16.dp),
            colors = CardDefaults.cardColors(
                containerColor = MaterialTheme.colorScheme.surfaceVariant
            )
        ) {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(16.dp),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = "No devices found",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodyMedium
                )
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
                    .padding(12.dp)
            ) {
                items(diagnosticLog.size) { index ->
                    Text(
                        text = "• ${diagnosticLog[index]}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(bottom = 4.dp)
                    )
                }
            }
        }

        Button(
            onClick = {
                diagnosticLog = listOf("Log cleared")
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text("Clear Log")
        }
    }
}

// Lazy column import
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
