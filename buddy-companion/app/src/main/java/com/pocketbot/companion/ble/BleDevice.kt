package com.pocketbot.companion.ble

data class BleDevice(
    val address: String,
    val name: String?,
    val rssi: Int,
    val uuids: List<String> = emptyList(),
    val timestamp: Long = System.currentTimeMillis()
) {
    override fun toString(): String = "$name ($address) - RSSI: $rssi dBm"
}
