"""Shared OpenAI-compatible chat settings for local production."""

import json
import os
from urllib.request import Request, urlopen


def add_model_options(parser):
    parser.add_argument("--url", default=os.getenv("LOCAL_LLM_URL", "http://127.0.0.1:11434"),
                        help="Server base URL, optionally ending in /v1")
    parser.add_argument("--model", default=os.getenv("LOCAL_LLM_MODEL", "gpt-oss:20b"))


def chat(url, model, **payload):
    endpoint = url.rstrip("/").removesuffix("/v1") + "/v1/chat/completions"
    if model.startswith("gpt-oss"):
        payload["reasoning_effort"] = "low"
    request = Request(endpoint, headers={"Content-Type": "application/json"},
                      data=json.dumps(dict(payload, model=model)).encode())
    # Cold loads from external storage can take several minutes.
    with urlopen(request, timeout=600) as response:
        return json.load(response)
