package com.pocketbot.companion.ble.tools

import android.content.Context
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import androidx.core.app.ActivityCompat

/**
 * LocationTool - Returns device GPS location.
 * Requires: ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION
 *
 * Returns:
 * {
 *   "latitude": 37.7749,
 *   "longitude": -122.4194,
 *   "accuracy": 5.0,
 *   "altitude": 10.5,
 *   "bearing": 90.0,
 *   "speed": 0.5,
 *   "provider": "gps",
 *   "timestamp": "2026-12-11T23:30:00Z"
 * }
 */
class LocationTool(context: Context) : BaseTool(context) {
    
    override fun execute(args: Map<String, Any>): Map<String, Any> {
        // Check permissions
        if (!hasLocationPermission()) {
            return errorResponse("Location permission not granted")
        }
        
        return try {
            val locationManager = context.getSystemService(Context.LOCATION_SERVICE) as? LocationManager
            
            if (locationManager == null) {
                return errorResponse("LocationManager unavailable")
            }
            
            // Try to get last known location from GPS
            var location: Location? = null
            
            // Try GPS provider first (most accurate)
            if (locationManager.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
                location = locationManager.getLastKnownLocation(LocationManager.GPS_PROVIDER)
            }
            
            // Fall back to NETWORK provider
            if (location == null && locationManager.isProviderEnabled(LocationManager.NETWORK_PROVIDER)) {
                location = locationManager.getLastKnownLocation(LocationManager.NETWORK_PROVIDER)
            }
            
            // Fall back to FUSED provider (if available on API level)
            if (location == null) {
                try {
                    location = locationManager.getLastKnownLocation(LocationManager.FUSED_PROVIDER)
                } catch (e: Exception) {
                    // FUSED_PROVIDER not available on this device
                }
            }
            
            if (location == null) {
                return errorResponse("Location not available. Enable GPS and try again.")
            }
            
            // Build response
            val response = mutableMapOf<String, Any>(
                "latitude" to location.latitude,
                "longitude" to location.longitude,
                "accuracy" to location.accuracy,
                "provider" to (location.provider ?: "unknown"),
                "timestamp" to getCurrentTimestamp()
            )
            
            // Add optional fields if available
            if (location.hasAltitude()) {
                response["altitude"] = location.altitude
            }
            if (location.hasBearing()) {
                response["bearing"] = location.bearing
            }
            if (location.hasSpeed()) {
                response["speed"] = location.speed
            }
            
            response.toMap()
            
        } catch (e: SecurityException) {
            errorResponse("SecurityException: ${e.message}")
        } catch (e: Exception) {
            errorResponse("Failed to get location: ${e.message}")
        }
    }
    
    private fun hasLocationPermission(): Boolean {
        return ActivityCompat.checkSelfPermission(
            context,
            android.Manifest.permission.ACCESS_FINE_LOCATION
        ) == PackageManager.PERMISSION_GRANTED ||
                ActivityCompat.checkSelfPermission(
                    context,
                    android.Manifest.permission.ACCESS_COARSE_LOCATION
                ) == PackageManager.PERMISSION_GRANTED
    }
}
