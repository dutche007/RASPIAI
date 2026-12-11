# Hardware Notes

Known v3 baseline (verify on the actual Pi before integration):

- Raspberry Pi Zero 2 W, 512 MB RAM
- Raspberry Pi OS Lite 64-bit / Debian 13
- Python 3.13
- INMP441 I2S microphone
- MAX98357A I2S amplifier and speaker
- SSD1306 OLED 128x64, I2C 0x3C
- Physical button on GPIO17 (inverted polarity: press reads RELEASED)
- I2S overlay: dtoverlay=googlevoicehat-soundcard
- i2c-dev via /etc/modules-load.d/
- venv needs include-system-site-packages = true for OS lgpio

Do not change boot config, GPIO/I2S, or system packages without reason and approval.
"filePath">
C:\RAS AI V4\docs\HARDWARE_NOTES.md