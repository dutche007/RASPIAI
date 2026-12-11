package com.pocketbot.companion.ble.tools

import android.content.Context
import android.os.Build

/**
 * DeviceInfoTool - Returns phone device information.
 * No permissions required.
 *
 * Returns:
 * {
 *   "model": "SM-S918B",
 *   "manufacturer": "Samsung",
 *   "os_version": "14",
 *   "android_version": "14",
 *   "device_name": "My Galaxy S22"
 * }
 */
class DeviceInfoTool(context: Context) : BaseTool(context) {
    
    override fun execute(args: Map<String, Any>): Map<String, Any> {
        return try {
            mapOf(
                "model" to (Build.MODEL ?: "Unknown"),
                "manufacturer" to (Build.MANUFACTURER ?: "Unknown"),
                "os_version" to Build.VERSION.SDK_INT.toString(),
                "android_version" to (Build.VERSION.RELEASE ?: "Unknown"),
                "device_name" to (Build.DEVICE ?: "Unknown"),
                "board" to (Build.BOARD ?: "Unknown"),
                "product" to (Build.PRODUCT ?: "Unknown"),
                "timestamp" to getCurrentTimestamp()
            )
        } catch (e: Exception) {
            errorResponse("Failed to get device info: ${e.message}")
        }
    }
}
