package com.pocketbot.companion.ble

import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCharacteristic
import android.content.Context
import android.util.Log
import com.pocketbot.companion.ble.tools.*
import org.json.JSONObject
import org.json.JSONException

/**
 * ToolRequestHandler - Processes BLE tool requests from Pocketbot.
 *
 * Protocol:
 * Request (Pi → Phone via B002):
 *   {"type": "tool_request", "id": 0, "tool": "get_location", "args": {}}
 *
 * Response (Phone → Pi via B001):
 *   {"type": "tool_response", "id": 0, "result": {...}}
 *   or
 *   {"type": "tool_response", "id": 0, "error": "..."}
 */
class ToolRequestHandler(
    private val context: Context,
    private val bleManager: BleManager
) {
    companion object {
        const val TAG = "ToolRequestHandler"
    }
    
    /**
     * Handle incoming tool request from B002 write.
     */
    fun handleToolRequest(
        requestJson: String,
        gatt: BluetoothGatt,
        characteristic: BluetoothGattCharacteristic
    ) {
        try {
            Log.d(TAG, "Received tool request: ${requestJson.take(100)}")
            
            val request = parseToolRequest(requestJson)
            if (request == null) {
                Log.e(TAG, "Failed to parse tool request")
                sendErrorResponse(-1, "Invalid request format")
                return
            }
            
            Log.d(TAG, "Executing tool: ${request.tool}")
            
            // Execute the tool
            val result = executeToolByName(request.tool, request.args)
            
            // Send response
            sendResponse(request.id, result)
            
        } catch (e: Exception) {
            Log.e(TAG, "Error processing tool request: ${e.message}")
            sendErrorResponse(-1, e.message ?: "Unknown error")
        }
    }
    
    /**
     * Parse incoming JSON tool request.
     */
    private fun parseToolRequest(json: String): ToolRequest? {
        return try {
            val obj = JSONObject(json)
            
            if (obj.getString("type") != "tool_request") {
                Log.w(TAG, "Not a tool_request: ${obj.getString("type")}")
                return null
            }
            
            val id = obj.getInt("id")
            val tool = obj.getString("tool")
            val args = if (obj.has("args")) {
                jsonObjectToMap(obj.getJSONObject("args"))
            } else {
                emptyMap()
            }
            
            ToolRequest(id, tool, args)
        } catch (e: JSONException) {
            Log.e(TAG, "JSON parse error: ${e.message}")
            null
        }
    }
    
    /**
     * Convert JSONObject to Map<String, Any>.
     */
    private fun jsonObjectToMap(jsonObject: JSONObject): Map<String, Any> {
        val map = mutableMapOf<String, Any>()
        val keys = jsonObject.keys()
        while (keys.hasNext()) {
            val key = keys.next()
            map[key] = jsonObject.get(key)
        }
        return map
    }
    
    /**
     * Execute tool by name.
     */
    private fun executeToolByName(toolName: String, args: Map<String, Any>): Map<String, Any> {
        return when (toolName) {
            "get_location" -> LocationTool(context).execute(args)
            "get_device_info" -> DeviceInfoTool(context).execute(args)
            "get_battery_level" -> BatteryTool(context).execute(args)
            "get_network_info" -> NetworkTool(context).execute(args)
            "take_screenshot" -> {
                // Screenshot requires special handling, return placeholder for now
                mapOf(
                    "error" to "Screenshot not yet implemented",
                    "note" to "Requires MediaProjection or AccessibilityService approval"
                )
            }
            else -> mapOf("error" to "Unknown tool: $toolName")
        }
    }
    
    /**
     * Send successful tool response.
     */
    private fun sendResponse(requestId: Int, result: Map<String, Any>) {
        try {
            val response = JSONObject()
            response.put("type", "tool_response")
            response.put("id", requestId)
            
            // Check if result contains error
            if (result.containsKey("error")) {
                response.put("error", result["error"])
            } else {
                val resultObj = JSONObject(result)
                response.put("result", resultObj)
            }
            
            val responseJson = response.toString()
            Log.d(TAG, "Sending response: ${responseJson.take(100)}")
            bleManager.sendToolResponse(responseJson)
            
        } catch (e: Exception) {
            Log.e(TAG, "Error sending response: ${e.message}")
        }
    }
    
    /**
     * Send error response.
     */
    private fun sendErrorResponse(requestId: Int, error: String) {
        try {
            val response = JSONObject()
            response.put("type", "tool_response")
            response.put("id", requestId)
            response.put("error", error)
            
            val responseJson = response.toString()
            bleManager.sendToolResponse(responseJson)
            
        } catch (e: Exception) {
            Log.e(TAG, "Error sending error response: ${e.message}")
        }
    }
    
    /**
     * Data class for parsed tool request.
     */
    data class ToolRequest(
        val id: Int,
        val tool: String,
        val args: Map<String, Any>
    )
}
