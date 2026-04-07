import requests

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "llama3:latest" # Configure here, but works with gemma:2b as well. llama3 or llama3.1 or llama3.2 is recommended

def ask_ollama(messages: list, response_format: str = None) -> str:
    """
    Sends a list of message objects to Ollama's chat API.
    messages format: [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}, ...]
    """
    try:
        payload = {
            "model": DEFAULT_MODEL,
            "messages": messages,
            "stream": False
        }
        if response_format:
            payload["format"] = response_format
            
        res = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

        res.raise_for_status()
        return res.json()["message"]["content"]

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print("[Ollama Error] /api/chat not found. Falling back to /api/generate for older Ollama versions...")
            # Format messages into a single prompt string
            prompt = ""
            for m in messages:
                prompt += f"{m['role'].upper()}: {m['content']}\n\n"
            prompt += "ASSISTANT: "
            
            try:
                res_gen = requests.post(
                    "http://127.0.0.1:11434/api/generate",
                    json={
                        "model": DEFAULT_MODEL,
                        "prompt": prompt,
                        "stream": False
                    },
                    timeout=120
                )
                res_gen.raise_for_status()
                return res_gen.json()["response"]
            except Exception as ex:
                return f"Error connecting to Ollama fallback: {ex}"
        return f"Error connecting to Ollama: {e}"
    except Exception as e:
        print(f"[Ollama Error] Could not connect or run {DEFAULT_MODEL}.")
        return f"Error connecting to Ollama: {e}"

def ask_gemma(prompt: str) -> str:
    """Legacy function support just in case"""
    messages = [{"role": "user", "content": prompt}]
    return ask_ollama(messages)


import requests

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "llama3:latest"  # Configure here

def ask_ollama(messages: list, response_format: str = None) -> str:
    """
    Sends a list of message objects to Ollama's chat API.
    messages format: [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]
    """
    try:
        payload = {
            "model": DEFAULT_MODEL,
            "messages": messages,
            "stream": False
        }

        if response_format:
            payload["format"] = response_format

        res = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

        res.raise_for_status()
        return res.json()["message"]["content"]

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            print("[Ollama Error] /api/chat not found. Falling back to /api/generate...")

            prompt = ""
            for m in messages:
                prompt += f"{m['role'].upper()}: {m['content']}\n\n"
            prompt += "ASSISTANT: "

            try:
                res_gen = requests.post(
                    "http://127.0.0.1:11434/api/generate",
                    json={
                        "model": DEFAULT_MODEL,
                        "prompt": prompt,
                        "stream": False
                    },
                    timeout=120
                )
                res_gen.raise_for_status()
                return res_gen.json()["response"]

            except Exception as ex:
                return f"Error connecting to Ollama fallback: {ex}"

        return f"Error connecting to Ollama: {e}"

    except Exception as e:
        print(f"[Ollama Error] Could not connect or run {DEFAULT_MODEL}.")
        return f"Error connecting to Ollama: {e}"


def ask_gemma(prompt: str) -> str:
    """Legacy function"""
    messages = [{"role": "user", "content": prompt}]
    return ask_ollama(messages)


# ✅ MAIN BLOCK ADDED HERE
if __name__ == "__main__":
    print("Running Ollama client...\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() in ["exit", "quit"]:
            print("Exiting...")
            break

        messages = [{"role": "user", "content": user_input}]
        response = ask_ollama(messages)

        print("Bot:", response)