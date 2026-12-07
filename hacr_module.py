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
        "name": "Internal Chip Temp Sensor Hardware Spec",
        "header": "No external header needed (uses AVR registers on AVR, or temperatureRead() on ESP32).",
        "pins": "Internal silicon ADC Channel 8 (no external pin wiring needed).",
        "hardware_spec": (
            "ATmega328P Register Rules: Set ADMUX = _BV(REFS1) | _BV(REFS0) | _BV(MUX3); (1.1V ref + channel 8). "
            "Wait 10ms, start conversion with ADCSRA |= _BV(ADSC);, poll while (bit_is_set(ADCSRA, ADSC));, "
            "read 10-bit ADCW register, and convert to Celsius using (raw - 324.31) / 1.22. Do NOT use REFSE.\n"
            "ESP32 Rule: Call built-in temperatureRead() inside loop()."
        ),
    },
    "blink_led": {
        "keywords": ["blink", "led blink", "internal led", "pin 13", "builtin led", "built-in led"],
        "name": "Built-in LED Hardware Spec",
        "header": "Standard Arduino core (no external library).",
        "pins": "LED_BUILTIN (Pin 13 on Uno/Nano/Mega, GPIO 2 on ESP32).",
        "hardware_spec": "Configure LED_BUILTIN as OUTPUT in setup(), toggle HIGH/LOW with digitalWrite() and delay() in loop().",
    },
    "oled_display": {
        "keywords": ["oled", "ssd1306", "display", "screen", "i2c display"],
        "name": "SSD1306 OLED (I2C) Spec",
        "header": "#include <Wire.h>, #include <Adafruit_GFX.h>, #include <Adafruit_SSD1306.h>",
        "pins": "I2C Bus -> Uno/Nano: A4(SDA), A5(SCL) | Mega: 20(SDA), 21(SCL) | ESP32: GPIO 21(SDA), 22(SCL). I2C Address: 0x3C.",
        "hardware_spec": (
            "128x64 resolution. Construct Adafruit_SSD1306(128, 64, &Wire, -1). "
            "Call display.begin(SSD1306_SWITCHCAPVCC, 0x3C) in setup(), then clearDisplay(), "
            "setTextSize(), setTextColor(SSD1306_WHITE), setCursor(), println(), and display()."
        ),
    },
    "dht_sensor": {
        "keywords": ["dht", "dht11", "dht22", "humidity"],
        "name": "DHT11 / DHT22 Sensor Spec",
        "header": "#include <DHT.h>",
        "pins": "Data pin -> any Digital GPIO (default D2), VCC -> 5V/3.3V, GND -> GND.",
        "hardware_spec": "Define DHTPIN and DHTTYPE (DHT11 or DHT22). Call dht.begin() in setup(), then dht.readHumidity() and dht.readTemperature() in loop().",
    },
    "servo": {
        "keywords": ["servo", "motor angle", "sg90", "sweep servo"],
        "name": "Servo Motor PWM Spec",
        "header": "#include <Servo.h>",
        "pins": "Signal -> PWM Digital Pin (e.g., Pin 9 on Uno/Nano), VCC -> 5V, GND -> GND.",
        "hardware_spec": "Create Servo object, call attach(pin) in setup(), and write(angle 0-180) with delay() in loop().",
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
                f"Headers: {data.get('header', '')}\n"
                f"Pins: {data.get('pins', '')}\n"
                f"Hardware & API Rules: {data.get('hardware_spec', '')}\n"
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
