from Frontend.GUI_2 import (  # type: ignore
    GraphicalUserInterface,
    SetAssistantStatus,
    ShowTextToScreen,
    TempDirectoryPath,
    SetMicrophoneStatus,
    AnswerModifier,
    QueryModifier,
    GetMicrophoneStatus,
    GetAssistantStatus,
    GetInputMode,
    GetTextQuery,
    SetTextQuery,
)

from Backend.AgentCore import AgentCore
from Backend.Tools import TOOLS_CONFIG, TOOL_FUNCTIONS
from Backend.SpeechToText import SpeechRecognition
from Backend.TextToSpeech import TextToSpeech
from Backend.cad_generator import generate_cad

from dotenv import dotenv_values  # type:ignore
from asyncio import run
from time import sleep
import subprocess
import threading
import json
import os
import sys
from pathlib import Path
from datetime import datetime

# ── Config & Globals ──────────────────────────────────────────────────────
env_vars = dotenv_values(".env")
print("Imports done")

Username: str | None = env_vars.get("Username")
Assistantname: str | None = env_vars.get("Assistantname")

def get_time_based_greeting() -> str:
    hour = datetime.now().hour
    if hour < 12:
        greeting = f"Good Morning {Username}"
    elif hour < 17:
        greeting = f"Good Afternoon {Username}"
    else:
        greeting = f"Good Evening {Username}"
    return greeting

def GetDefaultMessage() -> str:
    greeting = get_time_based_greeting()
    return (
        f"{Username}:Hello {Assistantname}, How are you?\n"
        f"{Assistantname}: {greeting}. I am doing great. How may I help you?"
    )

subprocesses: list[subprocess.Popen] = []
Functions = [
    "open",
    "close",
    "google search",
    "youtube search",
    "content",
    "system",
    "play",
]

# Commonly‑used paths ------------------------------------------------------
DATA_DIR = Path("Data")
CHATLOG_PATH = DATA_DIR / "ChatLog.json"
IMAGE_DATA_PATH = Path("Frontend/Files/ImageGeneration.data")
IMAGE_SCRIPT_PATH = Path("Backend/ImageGeneration.py").resolve()


# ── Helper Functions ─────────────────────────────────────────────────────

def ShowDefaultChatIfNoChats() -> None:
    CHATLOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not CHATLOG_PATH.exists() or CHATLOG_PATH.stat().st_size < 5:
        Path(TempDirectoryPath("Database.data")).write_text("")
        Path(TempDirectoryPath("Responses.data")).write_text(GetDefaultMessage())


def ReadChatLogJson() -> list[dict]:
    if not CHATLOG_PATH.exists() or CHATLOG_PATH.stat().st_size == 0:
        return []
    with CHATLOG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def SaveMessageToJson(role: str, content: str) -> None:
    try:
        json_data = ReadChatLogJson()
        if not json_data:
            json_data = [{"id": 1, "name": "Default Chat", "messages": []}]
        
        current_chat_id = 1
        cid_path = Path(TempDirectoryPath("CurrentChat.data"))
        if cid_path.exists():
            cid_str = cid_path.read_text().strip()
            if cid_str.isdigit():
                current_chat_id = int(cid_str)

        # Find the current chat or default to the first one if not found
        target_chat = next((chat for chat in json_data if chat.get("id") == current_chat_id), None)
        if not target_chat and json_data:
            target_chat = json_data[0] # Fallback to the first chat if current_chat_id not found

        if target_chat:
            if "messages" not in target_chat:
                target_chat["messages"] = []
            target_chat["messages"].append({"role": role, "content": content})
        else: # If no chats exist at all (should be caught by `if not json_data` but as a safeguard)
            json_data.append({"id": current_chat_id, "name": "New Chat", "messages": [{"role": role, "content": content}]})

        with CHATLOG_PATH.open("w", encoding="utf-8") as file:
            json.dump(json_data, file, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving message: {e}")


def ChatLogIntegration() -> None:
    json_data = ReadChatLogJson()
    
    # Get current chat ID
    current_chat_id = 1
    cid_path = Path(TempDirectoryPath("CurrentChat.data"))
    if cid_path.exists():
        cid_str = cid_path.read_text().strip()
        if cid_str.isdigit():
            current_chat_id = int(cid_str)
    
    # Find the current chat
    target_chat = next((chat for chat in json_data if chat.get("id") == current_chat_id), None)
    if not target_chat and json_data:
        target_chat = json_data[0]  # Fallback to first chat
    
    formatted_chatlog = ""
    if target_chat:
        for message in target_chat.get("messages", []):
            role = "user" if message["role"] == "user" else "assistant"
            formatted_chatlog += f"{role} : {message['content']}\n"

    Path(TempDirectoryPath("Database.data")).write_text(
        AnswerModifier(formatted_chatlog), encoding="utf-8"
    )


def ShowChatsOnGUI() -> None:
    db_path = Path(TempDirectoryPath("Database.data"))
    data = db_path.read_text(encoding="utf-8") if db_path.exists() else ""
    if data:
        Path(TempDirectoryPath("Responses.data")).write_text(data, encoding="utf-8")


# ── Initialisation ───────────────────────────────────────────────────────

def InitialExecution() -> None:
    SetMicrophoneStatus("True")  # True means MUTED
    ShowTextToScreen("")
    ShowDefaultChatIfNoChats()
    ChatLogIntegration()
    ShowChatsOnGUI()

InitialExecution()


# ── Image Generation Launcher ────────────────────────────────────────────

def start_image_generation(query: str) -> None:
    IMAGE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    IMAGE_DATA_PATH.write_text(f"{query},True", encoding="utf-8")

    try:
        proc = subprocess.Popen(
            [sys.executable, str(IMAGE_SCRIPT_PATH)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.PIPE,
            text=True,
        )
        subprocesses.append(proc)
        print("✅  ImageGeneration.py launched")
    except FileNotFoundError:
        print(f"❌  Script not found: {IMAGE_SCRIPT_PATH}")
    except Exception as e:
        print(f"❌  Failed to start ImageGeneration.py → {e}")


# ── CAD Handler (Threaded) ───────────────────────────────────────────────

def threaded_cad_handler(query: str):
    SetAssistantStatus("Generating 3D CAD ...")
    try:
        generate_cad(query)
        print("✅  3D generation completed, opening Fusion.")
        SetAssistantStatus("Fusion launched.")
    except Exception as e:
        print(f"❌  CAD generation error: {e}")
        SetAssistantStatus("CAD Generation Failed.")


# ── Agent Setup ──────────────────────────────────────────────────────────
def agent_emit_thought(thought: str):
    # Safe truncation logic for GUI
    disp = thought if len(thought) < 50 else thought[:47] + "..."
    SetAssistantStatus(f"Agent: {disp}")

omni_agent = AgentCore(TOOLS_CONFIG, TOOL_FUNCTIONS, agent_emit_thought)

# ── Main Execution Loop ──────────────────────────────────────────────────

def MainExecution(Query: str, ui_echo: bool = False) -> bool | None:
    if ui_echo:
        ShowTextToScreen(f"user : {Query}")
        
    SaveMessageToJson("user", Query)
    SetTextQuery("") # Clear text query once processed

    SetAssistantStatus("Processing ... ")
    
    try:
        # Emergency exit
        if Query.lower().strip() == "exit":
            sys.exit(0)
            
        answer = omni_agent.run(Query)
    except Exception as e:
        answer = f"I encountered an error while processing: {e}"

    ShowTextToScreen(f"{Assistantname} : {answer}")
    SaveMessageToJson("assistant", answer)
    SetAssistantStatus("Answering ... ")
    TextToSpeech(answer)
    return True


# ── Thread Workers ───────────────────────────────────────────────────────

def FirstThread() -> None:
    while True:
        # Prioritize text queries typed in the GUI
        text_query = GetTextQuery()
        if text_query:
            SetTextQuery("") # Clear it immediately so we don't double loop
            MainExecution(text_query, ui_echo=False)
            continue
            
        # Followed by voice logic if Mic is actively listening (GUI sends "False" for listening)
        if GetMicrophoneStatus() == "False":
            SetAssistantStatus("Listening ... ")
            try:
                voice_query = SpeechRecognition()
                if voice_query and str(voice_query).strip() != "":
                    MainExecution(voice_query, ui_echo=True)
                    continue
            except Exception as e:
                pass # Ignore speech-recognizer time-outs
                
        # If idle
        if "Available" not in GetAssistantStatus():
            SetAssistantStatus("Available ... ")
        sleep(0.5)


def SecondThread() -> None:
    try:
        GraphicalUserInterface()
    except Exception as e:
        print(f"Error in SecondThread: {e}")


# ── Entry Point ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    threading.Thread(target=FirstThread, daemon=True).start()
    SecondThread()