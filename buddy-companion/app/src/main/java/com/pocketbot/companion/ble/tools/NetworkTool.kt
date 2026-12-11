package com.pocketbot.companion.ble.tools

import android.content.Context
import android.content.pm.PackageManager
import android.net.ConnectivityManager
import android.net.Network
import android.os.Build
import androidx.core.app.ActivityCompat

/**
 * NetworkTool - Returns device network connectivity information.
 * Requires: ACCESS_NETWORK_STATE
 *
 * Returns:
 * {
 *   "connected": true,
 *   "type": "WIFI",
 *   "wifi_connected": true,
 *   "wifi_ssid": "MyNetwork",
 *   "mobile_connected": false,
 *   "mobile_type": null,
 *   "signal_strength": -50,
 *   "is_metered": false,
 *   "timestamp": "2026-12-11T23:30:00Z"
 * }
 */
class NetworkTool(context: Context) : BaseTool(context) {
    
    override fun execute(args: Map<String, Any>): Map<String, Any> {
        // Check permissions
        if (!hasNetworkPermission()) {
            return errorResponse("Network permission not granted")
        }
        
        return try {
            val connectivityManager = context.getSystemService(Context.CONNECTIVITY_SERVICE) as? ConnectivityManager
            
            if (connectivityManager == null) {
                return errorResponse("ConnectivityManager unavailable")
            }
            
            // Build response
            val response = mutableMapOf<String, Any>()
            
            // Get active network
            val activeNetwork = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                connectivityManager.activeNetwork
            } else {
                null
            }
            
            val isConnected = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                val capabilities = connectivityManager.getNetworkCapabilities(activeNetwork)
                capabilities != null
            } else {
                val info = connectivityManager.activeNetworkInfo
                info != null && info.isConnected
            }
            
            response["connected"] = isConnected
            
            // Check WiFi
            val wifiConnected = isNetworkConnected(connectivityManager, ConnectivityManager.TYPE_WIFI)
            response["wifi_connected"] = wifiConnected
            if (wifiConnected) {
                response["type"] = "WIFI"
                // Note: Getting SSID requires location permission, skip for now
                response["wifi_ssid"] = "Connected"
            }
            
            // Check Mobile
            val mobileConnected = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                isNetworkConnected(connectivityManager, ConnectivityManager.TYPE_MOBILE)
            } else {
                false
            }
            response["mobile_connected"] = mobileConnected
            if (mobileConnected && !wifiConnected) {
                response["type"] = "MOBILE"
                response["mobile_type"] = "LTE/5G"
            }
            
            // Check if metered
            val isMetered = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                connectivityManager.isActiveNetworkMetered
            } else {
                false
            }
            response["is_metered"] = isMetered
            
            // Signal strength (varies by provider)
            response["signal_strength"] = -50  // Default, would need to query phone state for real value
            
            response["timestamp"] = getCurrentTimestamp()
            
            response.toMap()
            
        } catch (e: Exception) {
            errorResponse("Failed to get network info: ${e.message}")
        }
    }
    
    private fun isNetworkConnected(connectivityManager: ConnectivityManager, type: Int): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            val networks = connectivityManager.allNetworks
            networks.any { network ->
                val info = connectivityManager.getNetworkInfo(network)
                info?.type == type && info.isConnected
            }
        } else {
            val info = connectivityManager.getNetworkInfo(type)
            info != null && info.isConnected
        }
    }
    
    private fun hasNetworkPermission(): Boolean {
        return ActivityCompat.checkSelfPermission(
            context,
            android.Manifest.permission.ACCESS_NETWORK_STATE
        ) == PackageManager.PERMISSION_GRANTED
    }
}
