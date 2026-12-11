package com.pocketbot.companion.ble.tools

import android.content.Context
import java.text.SimpleDateFormat
import java.util.*

/**
 * Abstract base class for all BLE phone tools.
 * Each tool implements execute() to return results as a Map.
 */
abstract class BaseTool(protected val context: Context) {
    
    /**
     * Execute the tool and return results.
     * @param args Map of tool-specific arguments
     * @return Map containing tool results
     */
    abstract fun execute(args: Map<String, Any>): Map<String, Any>
    
    /**
     * Get current ISO 8601 timestamp.
     */
    protected fun getCurrentTimestamp(): String {
        val sdf = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        sdf.timeZone = TimeZone.getTimeZone("UTC")
        return sdf.format(Date())
    }
    
    /**
     * Create an error response.
     */
    protected fun errorResponse(message: String): Map<String, Any> {
        return mapOf("error" to message)
    }
}
