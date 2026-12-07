# ⚡ Autonomous Edge AI Firmware Framework

An **offline Edge AI firmware generation, compilation, and flashing framework** built for **Raspberry Pi 4** and **NVIDIA Jetson Nano** using quantized local LLMs (**Ollama** — `qwen:1.5b`, `qwen:0.5b`) and `arduino-cli`.

---

## 🏗️ Modular Architecture

```text
arduino_edge_ai/
├── hacr_module.py          # Hardware-Aware Context Retrieval (board specs, pinouts, sketch structure, sensor rules)
├── llm_client.py           # Ollama LLM API client, sequential MODEL_LOCK, and context pruning
├── arduino_builder.py      # C++ sanitizer, register auto-fix, arduino-cli compile/upload, and serial I/O
├── app.py                  # Flask dashboard server and REST API endpoints
└── templates/
    └── index.html          # 2-Tab dark dashboard UI (AI IDE & Flasher + Multi-Model Benchmark)
```

---

## 🔄 How the Pipeline Works

1. **Dashboard Input (`templates/index.html`):** User selects the target board, model, and enters a natural-language firmware prompt.
2. **Hardware Enrichment (`hacr_module.py`):** `retrieve_hardware_context()` injects the selected board's MCU/pinout specs, basic Arduino sketch structure, and matching sensor/register rules (`HEADER_KNOWLEDGE_BASE`) into the system prompt.
3. **Offline LLM Inference (`llm_client.py`):** Sends the enriched prompt to local Ollama under `MODEL_LOCK` (preventing CPU/RAM thrashing on edge boards) and streams C++ tokens back via Server-Sent Events (SSE).
4. **Sanitize, Compile & Flash (`arduino_builder.py`):** `extract_clean_code()` strips markdown fences, fixes common small-model register typos, ensures `setup()`/`loop()` exist, and runs `arduino-cli compile` + `arduino-cli upload` over USB serial.

---

## ✨ Key Features

- **100% Offline Execution:** Runs locally on Raspberry Pi 4 / Jetson Nano using 4-bit GGUF quantized models (`Q4_K_M` / `Q4_0`).
- **Hardware-Aware Context Retrieval (HACR):** Edit only `hacr_module.py` to add new boards (`BOARD_HARDWARE_SPECS`) or new sensors/peripherals (`HEADER_KNOWLEDGE_BASE`). The dashboard board dropdown updates automatically via `/api/boards`.
- **Sequential Multi-Model Benchmark:** Evaluates models one-by-one and reports Generation Time (s), Throughput (Tokens/sec), Compile Pass/Fail, Flash %, and SRAM %.
- **Integrated Serial Monitor:** Reads live serial output from connected Arduino/ESP32 boards via `pyserial`.

---

## 🚀 Setup & Usage (Raspberry Pi 4 / Jetson Nano)

### 1. Install Dependencies
```bash
sudo apt update && sudo apt install -y python3-pip curl
pip3 install flask requests pyserial
```

### 2. Install Ollama & Pull Quantized Models
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen:1.5b
ollama pull qwen:0.5b
```

### 3. Install `arduino-cli` & Board Cores
```bash
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR=~/.local/bin sh
export PATH=$PATH:~/.local/bin
arduino-cli core update-index
arduino-cli core install arduino:avr
```

*(Optional for OLED / DHT / Servo / ESP32)*:
```bash
arduino-cli lib install "Servo" "DHT sensor library" "Adafruit SSD1306" "Adafruit GFX Library"
```

### 4. Run the Framework
```bash
python3 app.py
```
Open `http://<device-ip>:5000` in your browser.
