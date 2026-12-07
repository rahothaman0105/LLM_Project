#!/usr/bin/env python3
"""
HACR Module — Hardware-Aware Context Retrieval (Offline RAG)
Add new boards to BOARD_HARDWARE_SPECS or new sensors/peripherals to HEADER_KNOWLEDGE_BASE.
No changes to app.py or templates/index.html are needed!
"""

BOARD_DISPLAY_NAMES = {
    "arduino:avr:uno": "Arduino Uno",
    "arduino:avr:nano": "Arduino Nano",
    "arduino:avr:mega": "Arduino Mega 2560",
    "esp32:esp32:esp32": "ESP32 Dev Module",
}

BOARD_HARDWARE_SPECS = {
    "arduino:avr:uno": (
        "Board: Arduino Uno R3 (ATmega328P, 8-bit AVR, 16 MHz, 32KB Flash, 2KB SRAM).\n"
        "Pins: Built-in LED = Pin 13 (LED_BUILTIN); Digital I/O = D0-D13 (PWM on 3,5,6,9,10,11); "
        "Analog Input = A0-A5 (10-bit ADC 0-1023); I2C = A4 (SDA), A5 (SCL); "
        "SPI = D10(SS), D11(MOSI), D12(MISO), D13(SCK); UART = D0(RX), D1(TX)."
    ),
    "arduino:avr:nano": (
        "Board: Arduino Nano (ATmega328P, 8-bit AVR, 16 MHz, 32KB Flash, 2KB SRAM).\n"
        "Pins: Built-in LED = Pin 13 (LED_BUILTIN); Digital I/O = D0-D13 (PWM on 3,5,6,9,10,11); "
        "Analog Input = A0-A7; I2C = A4 (SDA), A5 (SCL); UART = D0(RX), D1(TX)."
    ),
    "arduino:avr:mega": (
        "Board: Arduino Mega 2560 (ATmega2560, 8-bit AVR, 16 MHz, 256KB Flash, 8KB SRAM).\n"
        "Pins: Built-in LED = Pin 13 (LED_BUILTIN); Digital I/O = D0-D53 (PWM on 2-13,44-46); "
        "Analog Input = A0-A15; I2C = D20 (SDA), D21 (SCL); SPI = D50-D53."
    ),
    "esp32:esp32:esp32": (
        "Board: ESP32 Dev Module (Xtensa Dual-Core 240 MHz, 4MB Flash, 520KB SRAM, 3.3V logic).\n"
        "Pins: Built-in LED = GPIO 2; ADC1 = GPIO 32-39 (12-bit 0-4095); "
        "Default I2C = GPIO 21 (SDA), GPIO 22 (SCL); Default SPI = GPIO 5(SS), 18(SCK), 19(MISO), 23(MOSI). "
        "Built-in chip temp helper: temperatureRead()."
    ),
}

BASIC_CODE_STRUCTURE = (
    "Basic Arduino C++ Sketch Structure:\n"
    "1. #include headers & #define pin constants at the top.\n"
    "2. Global object/variable declarations and helper functions.\n"
    "3. void setup() { ... } -> runs once for pinMode(), Serial.begin(9600), and sensor/bus init.\n"
    "4. void loop() { ... } -> runs continuously for reading sensors, logic, Serial output, and delay()."
)

HEADER_KNOWLEDGE_BASE = {
    "internal_temp": {
        "keywords": [
            "internal temp", "inbuilt temp", "chip temp", "builtin temp",
            "on-board temp", "internal temperature", "chip temperature",
        ],
        "name": "Internal Chip Temp Sensor",
        "pins": "On-chip ADC Channel 8 (ATmega328P) / On-chip thermal sensor (ESP32), no external wiring.",
        "hardware_spec": (
            "ATmega328P datasheet: uses internal 1.1V bandgap voltage reference (REFS1, REFS0) "
            "and ADC channel 8 (MUX3) on ADMUX; 10-bit ADC output in ADCW (ADSC bit in ADCSRA); "
            "typical linear calibration offset 324.31 and slope 1.22. "
            "ESP32: exposes on-chip temperature via temperatureRead()."
        ),
    },
    "blink_led": {
        "keywords": ["blink", "led blink", "internal led", "pin 13", "builtin led", "built-in led"],
        "name": "On-board Status LED",
        "pins": "LED_BUILTIN (Pin 13 on Uno/Nano/Mega, GPIO 2 on ESP32), active-HIGH.",
        "hardware_spec": "On-board LED wired through a series current-limiting resistor to a digital output pin.",
    },
    "oled_display": {
        "keywords": ["oled", "ssd1306", "display", "screen", "i2c display"],
        "name": "SSD1306 OLED Display",
        "pins": "I2C Bus -> Uno/Nano: A4(SDA), A5(SCL) | Mega: 20(SDA), 21(SCL) | ESP32: GPIO 21(SDA), 22(SCL). 7-bit I2C Address: 0x3C.",
        "hardware_spec": "Monochrome 128x64 pixel OLED controller, 3.3V-5V I2C, no external reset pin (-1). Supported libraries: Wire.h, Adafruit_GFX.h, Adafruit_SSD1306.h.",
    },
    "dht_sensor": {
        "keywords": ["dht", "dht11", "dht22", "humidity"],
        "name": "DHT11 / DHT22 Temp & Humidity Sensor",
        "pins": "Single-wire digital data pin (e.g., D2), VCC 3.3V-5V, GND.",
        "hardware_spec": "Digital capacitive humidity and thermistor sensor using a single-wire timing protocol. Supported library: DHT.h (DHT11 or DHT22).",
    },
    "servo": {
        "keywords": ["servo", "motor angle", "sg90", "sweep servo"],
        "name": "Standard Hobby Servo (SG90)",
        "pins": "50 Hz PWM signal on a PWM-capable pin (e.g., D9 on Uno/Nano), 5V VCC, GND.",
        "hardware_spec": "0-180 degree position controlled by 544-2400 us pulse width every 20 ms. Supported library: Servo.h.",
    },
}


def get_supported_boards():
    """Return list of configured boards for the dashboard dropdown."""
    return [
        {"fqbn": fqbn, "name": BOARD_DISPLAY_NAMES.get(fqbn, fqbn)}
        for fqbn in BOARD_HARDWARE_SPECS
    ]


def retrieve_hardware_context(prompt_text, board_fqbn="arduino:avr:uno"):
    """Retrieve selected board pinout/specs, basic sketch structure, and matching peripheral rules."""
    p_lower = (prompt_text or "").lower()
    retrieved = []
    rag_tags = [board_fqbn]

    board_info = BOARD_HARDWARE_SPECS.get(board_fqbn, f"Target Board FQBN: {board_fqbn}.")

    for _, data in HEADER_KNOWLEDGE_BASE.items():
        if any(kw in p_lower for kw in data["keywords"]):
            rag_tags.append(data["name"])
            snippet = (
                f"--- [HARDWARE CONTEXT: {data['name']}] ---\n"
                f"Pins: {data.get('pins', '')}\n"
                f"Hardware Specs: {data.get('hardware_spec', '')}\n"
            )
            retrieved.append(snippet)

    combined = (
        "\n📚 HARDWARE-AWARE CONTEXT (HACR):\n"
        f"{board_info}\n\n"
        f"{BASIC_CODE_STRUCTURE}\n"
    )
    if retrieved:
        combined += "\n" + "\n".join(retrieved)
    combined += "\n----------------------------------------\n"
    return combined, rag_tags
