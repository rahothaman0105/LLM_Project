#!/usr/bin/env python3
"""
Arduino Builder & Serial Module — Code sanitization, arduino-cli compilation, flashing, and serial I/O.
"""

import glob
import os
import re
import shutil
import subprocess
import tempfile
import time

try:
    import serial
    import serial.tools.list_ports
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False


def extract_clean_code(text):
    """Bulletproof C++ code extractor + register auto-sanitizer + setup()/loop() auto-wrapper."""
    if not text:
        return ""

    match = re.search(r"```(?:cpp|arduino|c\+\+|c|ino)?\s*\n?(.*?)```", text, re.DOTALL | re.IGNORECASE)
    code = match.group(1).strip() if match else text.strip()

    lines = code.splitlines()
    if lines and lines[0].strip().lower() in ["cpp", "arduino", "c++", "c", "ino"]:
        code = "\n".join(lines[1:]).strip()

    # Hardware auto-sanitizer: fix small-LLM hallucinated register bit names (REFSE -> REFS1/REFS0)
    if "readInternalTemp" in code or "ADMUX" in code:
        code = re.sub(r"ADMUX\s*\|=?\s*[^;]+;", "ADMUX = _BV(REFS1) | _BV(REFS0) | _BV(MUX3);", code)

    if "void setup" in code or "void loop" in code or "#include" in code or "readInternalTemp" in code:
        indices = [
            code.find(p)
            for p in ["#include", "void setup", "void loop", "double ", "float ", "int ", "long "]
            if code.find(p) != -1
        ]
        if indices:
            code = code[min(indices):].strip()

    if "void setup" not in code:
        code += "\n\nvoid setup() {\n  Serial.begin(9600);\n}\n"

    if "void loop" not in code:
        if "readInternalTemp" in code:
            code += (
                "\nvoid loop() {\n"
                "  double tempC = readInternalTemp();\n"
                "  Serial.print(\"Temp: \"); Serial.print(tempC); Serial.println(\" C\");\n"
                "  delay(1000);\n"
                "}\n"
            )
        else:
            code += "\nvoid loop() {\n  delay(100);\n}\n"

    return code


def parse_compile_memory(output_text):
    """Parse Flash and SRAM usage bytes and percentages from arduino-cli output."""
    flash_bytes, flash_pct, sram_bytes, sram_pct = 0, 0, 0, 0
    flash_match = re.search(r"Sketch uses (\d+) bytes \((\d+)%\)", output_text, re.IGNORECASE)
    if flash_match:
        flash_bytes = int(flash_match.group(1))
        flash_pct = int(flash_match.group(2))

    sram_match = re.search(r"Global variables use (\d+) bytes \((\d+)%\)", output_text, re.IGNORECASE)
    if not sram_match:
        sram_match = re.search(r"dynamic memory.*?(\d+) bytes.*?(\d+)%", output_text, re.IGNORECASE)

    if sram_match:
        sram_bytes = int(sram_match.group(1))
        sram_pct = int(sram_match.group(2))

    return {
        "flash_bytes": flash_bytes,
        "flash_pct": flash_pct,
        "sram_bytes": sram_bytes,
        "sram_pct": sram_pct,
    }


def compile_with_metrics(code, board="arduino:avr:uno"):
    """Compile C++ sketch via arduino-cli and return memory metrics."""
    clean_code = extract_clean_code(code)
    tmp_root = tempfile.mkdtemp(prefix="arduino_metric_")
    try:
        sketch_dir = os.path.join(tmp_root, "sketch")
        os.makedirs(sketch_dir)
        sketch_file = os.path.join(sketch_dir, "sketch.ino")
        with open(sketch_file, "w") as f:
            f.write(clean_code)

        res = subprocess.run(
            ["arduino-cli", "compile", "--fqbn", board, sketch_dir],
            capture_output=True,
            text=True,
            timeout=120,
        )
        success = res.returncode == 0
        output = (res.stdout + "\n" + res.stderr).strip()
        memory = parse_compile_memory(output) if success else {}
        return {
            "success": success,
            "error": res.stderr.strip() if not success else "",
            "memory": memory,
            "clean_code": clean_code,
        }
    except Exception as exc:
        return {"success": False, "error": str(exc), "memory": {}, "clean_code": clean_code}
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def compile_and_upload(raw_code, port, board="arduino:avr:uno"):
    """Compile and flash sketch to connected microcontroller."""
    code = extract_clean_code(raw_code)
    if not code or not port:
        return {"success": False, "step": "validation", "error": "Missing code or port"}, 400

    tmp_root = tempfile.mkdtemp(prefix="arduino_ai_")
    try:
        sketch_dir = os.path.join(tmp_root, "sketch")
        os.makedirs(sketch_dir)
        sketch_file = os.path.join(sketch_dir, "sketch.ino")
        with open(sketch_file, "w") as f:
            f.write(code)

        compile_proc = subprocess.run(
            ["arduino-cli", "compile", "--fqbn", board, sketch_dir],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if compile_proc.returncode != 0:
            err = compile_proc.stderr.strip() or compile_proc.stdout.strip()
            missing_lib = None
            lib_match = re.search(r"fatal error:\s*([^\s:]+\.h):\s*No such file", err, re.IGNORECASE)
            if lib_match:
                missing_lib = lib_match.group(1)
            return {"success": False, "step": "compile", "error": err, "missing_lib": missing_lib}, 400

        upload_proc = subprocess.run(
            ["arduino-cli", "upload", "-p", port, "--fqbn", board, sketch_dir],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if upload_proc.returncode != 0:
            err = upload_proc.stderr.strip() or upload_proc.stdout.strip()
            return {"success": False, "step": "upload", "error": err}, 400

        return {"success": True, "output": upload_proc.stdout.strip()}, 200
    except Exception as exc:
        return {"success": False, "step": "system", "error": str(exc)}, 500
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def list_serial_ports():
    """Discover available USB serial ports."""
    ports = []
    if HAS_SERIAL:
        try:
            ports = [p.device for p in serial.tools.list_ports.comports()]
        except Exception:
            pass
    if not ports:
        ports = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")
    if not ports:
        ports = ["/dev/ttyACM0", "/dev/ttyUSB0"]
    return sorted(list(set(ports)))


def read_serial_output(port="/dev/ttyACM0", baud=9600):
    """Read buffered serial telemetry from the connected microcontroller."""
    if not HAS_SERIAL:
        return {"success": False, "error": "pyserial not installed"}
    try:
        ser = serial.Serial(port, baud, timeout=3)
        time.sleep(2)
        output = ""
        while ser.in_waiting:
            output += ser.readline().decode("utf-8", errors="replace")
        ser.close()
        return {"success": True, "data": output if output else "No serial output received."}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
