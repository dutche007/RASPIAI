package com.pocketbot.companion.ble

enum class BleConnectionState {
    IDLE,
    SCANNING,
    DEVICE_FOUND,
    CONNECTING,
    CONNECTED,
    DISCOVERING_SERVICES,
    DISCONNECTING,
    DISCONNECTED,
    ERROR
}
