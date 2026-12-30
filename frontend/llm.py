import os

import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen3.5:4b"

# سطور من بيانات المستخدم مش بنبعتها لخدمة خارجية
PRIVATE = ("Age ", "Health limits:")


def minimize(messages, is_private):
    """يشيل السن والوزن والقيود الصحية وأسئلة الألم القديمة"""
    system, history, question = messages[0], messages[1:-1], messages[-1]
    text = "\n".join(line for line in system["content"].split("\n")
                     if not line.startswith(PRIVATE))
    clean, skip = [], False
    for m in history:
        if m["role"] == "user":
            skip = is_private(m["content"])
        if not skip:
            clean.append(m)
    return [{"role": "system", "content": text}, *clean, question]


def ask(messages, is_private=lambda text: False):
    """Groq لو فيه مفتاح، وإلا Ollama على الجهاز"""
    key = os.environ.get("GROQ_API_KEY")
    if key:
        res = httpx.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            json={"model": GROQ_MODEL, "messages": minimize(messages, is_private),
                  "reasoning_effort": "low", "max_completion_tokens": 1000},
            timeout=60,
        )
        res.raise_for_status()
        answer = res.json()["choices"][0]["message"]["content"]
    else:
        res = httpx.post(OLLAMA_URL, json={"model": OLLAMA_MODEL, "messages": messages,
                                           "stream": False, "think": False}, timeout=300)
        res.raise_for_status()
        answer = res.json()["message"]["content"]
    if not answer:
        raise ValueError("empty answer")
    return answer