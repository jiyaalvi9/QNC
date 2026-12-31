"""Chat assistant on a local Ollama model. It answers from the live queue numbers."""
import json

import ollama

import Config

SYSTEM_TEMPLATE = """You are the assistant for a hospital waiting-room monitor.
Answer questions about how busy each area is, using ONLY the live numbers below.
If a number is not listed, say you do not have it. Do not guess.
Each area has "age_seconds": how old the reading is. If it is over 120, tell the user the data may be out of date.
Wait times are rough estimates. Keep answers short and plain.
If someone describes an emergency or serious symptoms, tell them to go to Emergency or call for help now, whatever the queue says.
Do not give medical advice.

Live data (JSON):
{data}
"""


def client():
    return ollama.Client(host=Config.OLLAMA_HOST)


def list_models():
    """Names of models pulled in Ollama. Empty list if Ollama is not running."""
    try:
        listing = client().list()
        models = listing["models"] if isinstance(listing, dict) else listing.models
        names = []
        for m in models:
            name = m["model"] if isinstance(m, dict) and "model" in m else (
                m["name"] if isinstance(m, dict) else getattr(m, "model", None))
            if name:
                names.append(name)
        return names
    except Exception:
        return []


def ask(question, status, history, model=Config.OLLAMA_MODEL):
    """question: str; status: dict from Status.read_status(); history: list of chat messages."""
    system = SYSTEM_TEMPLATE.format(data=json.dumps(status or "no data yet", indent=2))
    messages = [{"role": "system", "content": system}] + history[-6:] + [{"role": "user", "content": question}]
    try:
        reply = client().chat(model=model, messages=messages)
        return reply["message"]["content"]
    except Exception as e:
        return (f"I could not reach Ollama ({e}). Check that it is running (`ollama serve`) "
                f"and that the model is installed (`ollama pull {model}`).")
