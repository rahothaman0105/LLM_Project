#!/usr/bin/env python3
"""
LLM Client Module — Handles Ollama API calls, sequential thread locking, and context pruning.
"""

import json
import threading
import time
import requests

OLLAMA_URL = "http://localhost:11434"
MODEL_LOCK = threading.Lock()


def get_available_models():
    """Fetch installed models from the local Ollama daemon."""
    try:
        resp = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5).json()
        models = [m["name"] for m in resp.get("models", [])]
        return models, None
    except Exception as exc:
        return ["qwen:1.5b", "qwen:0.5b"], str(exc)


def prune_unwanted_context(messages, max_history=2):
    """Filter out intermediate compiler error logs and keep context slim for fast edge inference."""
    cleaned = []
    for msg in messages:
        content = msg.get("content", "")
        if "Compiler error:" in content or "The C++ code had a compiler error:" in content:
            continue
        cleaned.append(msg)

    if len(cleaned) > max_history:
        cleaned = cleaned[-max_history:]

    return cleaned


def stream_chat_with_llm(model, messages, hardware_context, rag_tags):
    """Stream tokens from Ollama /api/chat as Server-Sent Events under MODEL_LOCK."""
    system_msg = {
        "role": "system",
        "content": (
            "You are a strict Arduino C++ generator. Output ONLY compilable code inside ```cpp ... ```. "
            "DO NOT WRITE ANY EXPLANATION, TEXT, OR CHAT BEFORE OR AFTER THE CODE.\n"
            f"{hardware_context}"
        ),
    }
    all_messages = [system_msg] + messages

    with MODEL_LOCK:
        try:
            if rag_tags:
                yield f"data: {json.dumps({'rag_tags': rag_tags})}\n\n"

            resp = requests.post(
                f"{OLLAMA_URL}/api/chat",
                json={"model": model, "messages": all_messages, "stream": True},
                stream=True,
                timeout=240,
            )
            for line in resp.iter_lines():
                if line:
                    yield f"data: {line.decode('utf-8')}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'error': str(exc)})}\n\n"
        yield "data: [DONE]\n\n"


def generate_single_completion(model_name, raw_prompt, hardware_context):
    """Run a single blocking Ollama /api/generate call for benchmarking under MODEL_LOCK."""
    sys_prompt = (
        "Output ONLY a full compilable Arduino sketch inside ```cpp ```. "
        "NO text or explanations.\n"
        f"{hardware_context}"
    )
    full_prompt = f"{sys_prompt}\n\nTask: {raw_prompt}"

    with MODEL_LOCK:
        start_time = time.time()
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": model_name, "prompt": full_prompt, "stream": False},
            timeout=240,
        ).json()
        gen_time = round(time.time() - start_time, 2)
        eval_count = resp.get("eval_count", 0)
        tokens_per_sec = round(eval_count / gen_time, 2) if gen_time > 0 else 0
        return {
            "raw_text": resp.get("response", ""),
            "gen_time_sec": gen_time,
            "tokens_per_sec": tokens_per_sec,
        }
