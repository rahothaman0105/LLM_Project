#!/usr/bin/env python3
"""
Flask Dashboard & REST API Server — Modular Edge AI Firmware Framework
Wires together:
  - hacr_module.py     (Hardware-Aware Context Retrieval)
  - llm_client.py      (Ollama LLM Calls & Context Pruning)
  - arduino_builder.py (Code Sanitizer, arduino-cli Compile/Upload & Serial)
"""

from flask import Flask, Response, jsonify, render_template, request, stream_with_context

from arduino_builder import (
    compile_and_upload,
    compile_with_metrics,
    extract_clean_code,
    list_serial_ports,
    read_serial_output,
)
from hacr_module import get_supported_boards, retrieve_hardware_context
from llm_client import (
    generate_single_completion,
    get_available_models,
    prune_unwanted_context,
    stream_chat_with_llm,
)

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/boards")
def get_boards():
    return jsonify({"boards": get_supported_boards()})


@app.route("/api/models")
def get_models():
    models, error = get_available_models()
    payload = {"models": models}
    if error:
        payload["error"] = error
    return jsonify(payload)


@app.route("/api/ports")
def get_ports():
    return jsonify({"ports": list_serial_ports()})


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json or {}
    model = data.get("model", "qwen:1.5b")
    raw_messages = data.get("messages", [])
    board = data.get("board", "arduino:avr:uno")

    pruned_messages = prune_unwanted_context(raw_messages, max_history=2)
    latest_prompt = (
        pruned_messages[-1]["content"]
        if (pruned_messages and pruned_messages[-1].get("role") == "user")
        else ""
    )
    hardware_context, rag_tags = retrieve_hardware_context(latest_prompt, board)

    return Response(
        stream_with_context(stream_chat_with_llm(model, pruned_messages, hardware_context, rag_tags)),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/upload", methods=["POST"])
def upload():
    data = request.json or {}
    raw_code = data.get("code", "").strip()
    port = data.get("port", "/dev/ttyACM0")
    board = data.get("board", "arduino:avr:uno")
    result, status_code = compile_and_upload(raw_code, port, board)
    return jsonify(result), status_code


@app.route("/api/compile_metrics", methods=["POST"])
def compile_metrics_api():
    data = request.json or {}
    code = data.get("code", "")
    board = data.get("board", "arduino:avr:uno")
    return jsonify(compile_with_metrics(code, board))


@app.route("/api/compare_single", methods=["POST"])
def compare_single():
    data = request.json or {}
    model_name = data.get("model", "qwen:0.5b")
    raw_prompt = data.get("prompt", "Blink LED on pin 13")
    board = data.get("board", "arduino:avr:uno")

    hardware_context, rag_tags = retrieve_hardware_context(raw_prompt, board)

    try:
        llm_res = generate_single_completion(model_name, raw_prompt, hardware_context)
        code = extract_clean_code(llm_res["raw_text"])
        compile_res = compile_with_metrics(code, board)
        mem = compile_res.get("memory", {})
        return jsonify({
            "success": True,
            "result": {
                "model": model_name,
                "gen_time_sec": llm_res["gen_time_sec"],
                "tokens_per_sec": llm_res["tokens_per_sec"],
                "compile_success": compile_res["success"],
                "iterations": 1,
                "sram_bytes": mem.get("sram_bytes", 0) if compile_res["success"] else "N/A",
                "sram_pct": mem.get("sram_pct", 0) if compile_res["success"] else "N/A",
                "flash_bytes": mem.get("flash_bytes", 0) if compile_res["success"] else "N/A",
                "flash_pct": mem.get("flash_pct", 0) if compile_res["success"] else "N/A",
                "code": code,
                "error": compile_res.get("error", ""),
                "rag_tags": rag_tags,
            },
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc), "model": model_name})


@app.route("/api/serial/read", methods=["POST"])
def serial_read():
    data = request.json or {}
    port = data.get("port", "/dev/ttyACM0")
    baud = data.get("baud", 9600)
    return jsonify(read_serial_output(port, baud))


if __name__ == "__main__":
    print("━" * 60)
    print("  🔒 Modular Edge AI Engine Ready (HACR + LLM + Builder)")
    print("  📡 http://0.0.0.0:5000")
    print("━" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
