import pygame
import random
import asyncio
import edge_tts
import os
from dotenv import dotenv_values
from Backend.gemma import ask_ollama
from Backend.StateManager import state_manager

# ────── ENV & CLIENTS ───────────────────────────────────────────────────────────
env_vars       = dotenv_values(".env")
Username       = env_vars.get("Username")
Assistantname = env_vars.get("Assistantname", "Omni")

AssistantVoice = env_vars.get("AssistantVoice") or "en-US-AriaNeural"

answer: list[str] = []        # spoken‑summary lines

os.makedirs("Data", exist_ok=True)   # guarantee output folder


# ────── SUMMARISER ──────────────────────────────────────────────────────────────
async def Summarize(text: str) -> list[str]:
    prompt = (
        f"You are an AI assistant named {Assistantname}. Below is the full answer you previously gave to the user {Username}.\n\n"
        "Your task is to summarize this answer into a few short, clear, plain sentences.\n"
        "Speak naturally, like in a conversation. Use first-person ('I', 'me') and second-person ('you') pronouns where appropriate.\n"
        "Do not use numbering, bullets, or any list formatting. Just write simple, flowing sentences.\n\n"
        f"Answer to summarize:\n---\n{text}\n---"
    )

    try:
        messages = [{"role": "user", "content": prompt}]
        response_text = await asyncio.to_thread(ask_ollama, messages)
    except Exception as e:
        print(f"Summary generation failed: {e}")
        response_text = "Here is the summary of the information."

    lines = [
        ln.strip("•*- ").strip()
        for ln in response_text.splitlines()
        if ln.strip()
    ]
    return [ln if ln.endswith(".") else ln + "." for ln in lines]


# ────── EDGE‑TTS HELPER ─────────────────────────────────────────────────────────
async def TextToAudioFile(text: str) -> None:
    file_path = r"Data\speech.mp3"
    if os.path.exists(file_path):
        os.remove(file_path)
    communicate = edge_tts.Communicate(
        text,
        voice=AssistantVoice,
        pitch="+5Hz",
        rate="+13%",
    )
    await communicate.save(file_path)


def TTS(text: str, func=lambda r=None: True):
    while True:
        try:
            asyncio.run(TextToAudioFile(text))
            pygame.mixer.init()
            pygame.mixer.music.load(r"Data\speech.mp3")
            pygame.mixer.music.play()

            clock = pygame.time.Clock()
            while pygame.mixer.music.get_busy():
                if func() is False:
                    break
                clock.tick(10)
            return True
        except Exception as e:
            print(f"Error in TTS: {e}")
        finally:
            try:
                func(False)
                pygame.mixer.music.stop()
                pygame.mixer.quit()
            except Exception as e:
                print(f"Error in finally block: {e}")


# ────── MAIN PUBLIC API ────────────────────────────────────────────────────────
def TextToSpeech(text: str, func=lambda r=None: True):
    # Check speaker status from GUI temp file
    try:
        speaker_status = open(r"Frontend\Files\Speaker.data", encoding="utf-8").read().strip()
        if speaker_status == "off":
            return
    except FileNotFoundError:
        pass  # Default to on if file doesn't exist

    if not state_manager.get_speaker_status():
        return
    global answer
    sentences = text.split(".")
    responses = [
        f"The rest of the result has been printed to the chat screen, kindly check it out {Username}.",
        f"The rest of the text is now on the chat screen, {Username}, please check it.",
        f"You can see the rest of the text on the chat screen, {Username}.",
        f"The remaining part of the text is now on the chat screen, {Username}.",
        f"{Username}, you'll find more text on the chat screen for you to see.",
        f"The rest of the answer is now on the chat screen, {Username}.",
        f"{Username}, please look at the chat screen, the rest of the answer is there.",
        f"You'll find the complete answer on the chat screen, {Username}.",
        f"The next part of the text is on the chat screen, {Username}.",
        f"{Username}, please check the chat screen for more information.",
        f"There's more text on the chat screen for you, {Username}.",
        f"{Username}, take a look at the chat screen for additional text.",
        f"You'll find more to read on the chat screen, {Username}.",
        f"{Username}, check the chat screen for the rest of the text.",
        f"The chat screen has the rest of the text, {Username}.",
        f"There's more to see on the chat screen, {Username}, please look.",
        f"{Username}, the chat screen holds the continuation of the text.",
        f"You'll find the complete answer on the chat screen, kindly check it out {Username}.",
        f"Please review the chat screen for the rest of the text, {Username}.",
        f"{Username}, look at the chat screen for the complete answer.",
    ]

    long_enough = len(sentences) > 4 and len(text) >= 250
    if long_enough:
        answer = asyncio.run(Summarize(text))
        spoken = " ".join(answer) + " " + random.choice(responses)
        TTS(spoken, func)
    else:
        answer = []
        TTS(text, func)


# ────── REPL ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pygame.init()  # Pygame needs init once in some environments
    while True:
        TextToSpeech(input("Enter the text: "))
        if answer:
            print("\nSpoken summary:")
            for line in answer:
                print("•", line)