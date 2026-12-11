package com.pocketbot.companion.ble.tools

import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Build

/**
 * BatteryTool - Returns phone battery information.
 * No special permissions required (broadcast is implicit).
 *
 * Returns:
 * {
 *   "percentage": 87,
 *   "status": "CHARGING",
 *   "temperature": 35,
 *   "voltage": 4200,
 *   "level": 87,
 *   "scale": 100,
 *   "is_present": true,
 *   "timestamp": "2026-12-11T23:30:00Z"
 * }
 */
class BatteryTool(context: Context) : BaseTool(context) {
    
    override fun execute(args: Map<String, Any>): Map<String, Any> {
        return try {
            // Get battery status via broadcast
            val ifilter = IntentFilter(Intent.ACTION_BATTERY_CHANGED)
            val batteryStatus = context.registerReceiver(null, ifilter)
            
            if (batteryStatus == null) {
                return errorResponse("Battery status unavailable")
            }
            
            // Get battery information with proper null handling
            val level: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
            val scale: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
            val percentage = if (scale > 0) (level * 100) / scale else 0
            
            val status: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
            val statusString = when (status) {
                BatteryManager.BATTERY_STATUS_CHARGING -> "CHARGING"
                BatteryManager.BATTERY_STATUS_DISCHARGING -> "DISCHARGING"
                BatteryManager.BATTERY_STATUS_FULL -> "FULL"
                BatteryManager.BATTERY_STATUS_NOT_CHARGING -> "NOT_CHARGING"
                BatteryManager.BATTERY_STATUS_UNKNOWN -> "UNKNOWN"
                else -> "UNKNOWN"
            }
            
            val health: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_HEALTH, -1)
            val healthString = when (health) {
                BatteryManager.BATTERY_HEALTH_GOOD -> "GOOD"
                BatteryManager.BATTERY_HEALTH_OVERHEAT -> "OVERHEAT"
                BatteryManager.BATTERY_HEALTH_DEAD -> "DEAD"
                BatteryManager.BATTERY_HEALTH_OVER_VOLTAGE -> "OVER_VOLTAGE"
                BatteryManager.BATTERY_HEALTH_UNSPECIFIED_FAILURE -> "UNSPECIFIED_FAILURE"
                BatteryManager.BATTERY_HEALTH_COLD -> "COLD"
                else -> "UNKNOWN"
            }
            
            val temperature: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, -1)
            val voltage: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_VOLTAGE, -1)
            val plugged: Int = batteryStatus.getIntExtra(BatteryManager.EXTRA_PLUGGED, -1)
            val isPresent: Boolean = batteryStatus.getBooleanExtra(BatteryManager.EXTRA_PRESENT, false)
            val technology: String = batteryStatus.getStringExtra(BatteryManager.EXTRA_TECHNOLOGY) ?: "UNKNOWN"
            
            mapOf(
                "percentage" to (percentage as Any),
                "status" to (statusString as Any),
                "health" to (healthString as Any),
                "level" to (level as Any),
                "scale" to (scale as Any),
                "temperature" to (if (temperature >= 0) temperature else null as Any),
                "voltage" to (if (voltage >= 0) voltage else null as Any),
                "plugged" to (plugged as Any),
                "is_present" to (isPresent as Any),
                "technology" to (technology as Any),
                "timestamp" to (getCurrentTimestamp() as Any)
            )
        } catch (e: Exception) {
            errorResponse("Failed to get battery info: ${e.message}")
        }
    }
}
