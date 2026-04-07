import pyautogui
import keyboard
import time
from Backend.Automation import OpenApp, closeApp, GoogleSearch, YoutubeSearch, PlayYoutube, System
from bs4 import BeautifulSoup
import requests
import re

# Set a pause for safety
pyautogui.PAUSE = 0.5
pyautogui.FAILSAFE = True

def type_text(text: str) -> str:
    """Types out the given string exactly as provided."""
    try:
        pyautogui.write(text, interval=0.01)
        return f"Successfully typed text of length {len(text)}."
    except Exception as e:
        return f"Failed to type text: {e}"

def press_keys(keys_string: str) -> str:
    """
    Presses keys. Can be a single key 'enter' or combination 'ctrl+s'.
    Multiple keys can be separated by commas, e.g., 'ctrl+s, enter'
    """
    try:
        commands = [k.strip() for k in keys_string.split(',')]
        for cmd in commands:
            if '+' in cmd:
                parts = [p.strip() for p in cmd.split('+')]
                pyautogui.hotkey(*parts)
            else:
                pyautogui.press(cmd)
            time.sleep(0.5)
        return f"Successfully pressed: {keys_string}"
    except Exception as e:
        return f"Failed to press keys: {e}"

def tool_open_app(app_name: str) -> str:
    import os
    clean_name = app_name.lower().strip()
    
    # Intercept common Windows shell locations that AppOpener struggles with
    if clean_name in ["e drive", "e", "e:", "e: drive"]:
        try:
            os.startfile("E:\\")
            return "Opened E drive."
        except:
            return "Failed to open E drive. Path may not exist."
    elif clean_name == "downloads":
        try:
            os.startfile(os.path.expanduser("~\\Downloads"))
            return "Opened Downloads."
        except:
            return "Failed to open Downloads."
    elif clean_name in ["explorer", "file explorer", "file manager", "windows explorer", "my computer"]:
        try:
            os.startfile("explorer.exe")
            return "Opened File Explorer."
        except:
            pass

    res = OpenApp(clean_name)
    if res:
        # Heavily extended wait: Heavy UI apps like WhatsApp/Word take up to 7s to gain focus on Windows!
        # Because pyautogui is blind, we must block the loop until the UI is actually ready and accepting keystrokes.
        time.sleep(7.0)
        return f"Opened application: {app_name}"
    return f"Failed to open application: {app_name}. The application may not be installed or the name is unrecognized."

def tool_close_app(app_name: str) -> str:
    res = closeApp(app_name)
    if res:
         return f"Closed application: {app_name}"
    return f"Failed to close application: {app_name}"

def tool_search_web(query: str) -> str:
    """Searches the web and returns a quick top-level summary instead of just opening browser."""
    # Let's try to scrape google or duckduckgo for a quick text answer, AND open the browser
    # GoogleSearch(query) opens browser. 
    try:
        # Actually fetch quick info so the agent knows the answer and can summarize
        url = f"https://api.duckduckgo.com/?q={requests.utils.quote(query)}&format=json"
        res = requests.get(url, timeout=5).json()
        abstract = res.get("AbstractText", "")
        
        # Open in browser for the user
        GoogleSearch(query)
        
        if abstract:
            return f"Opened web search. Found quick info: {abstract}"
        else:
            return f"Opened web search for '{query}'. Read the browser for info."
    except Exception as e:
        GoogleSearch(query)
        return f"Opened web search for '{query}'."

def tool_system_command(cmd: str) -> str:
    res = System(cmd)
    if res:
        return f"Executed system command: {cmd}"
    return f"Failed to execute system command: {cmd}"

def wait(seconds: str) -> str:
    try:
        sec = float(seconds)
        time.sleep(sec)
        return f"Waited for {sec} seconds."
    except:
         return "Failed to parse seconds."

# Map these to the Agent tool representations
TOOLS_CONFIG = {
    "open_app": {
        "description": "Opens an application on the user's computer. E.g., 'chrome', 'winword', 'notepad', 'whatsapp', 'brave', 'gaming hub'.",
        "input_format": "The exact application name as a string."
    },
    "close_app": {
        "description": "Closes an application.",
        "input_format": "The exact application name as a string."
    },
    "type_text": {
        "description": "Types out the exact string provided into whatever window is currently focused. Use wait tool before this if the app just opened.",
        "input_format": "The exact text to type."
    },
    "press_keys": {
        "description": "Presses keyboard keys or hotkeys. E.g., 'enter', 'win', 'ctrl+s', 'alt+tab', 'ctrl+s, enter'.",
        "input_format": "The hotkey string."
    },
    "search_web": {
        "description": "Searches the web for information using Google/DuckDuckGo and opens the browser. Useful for 'who is the pm', 'what is binary search'.",
        "input_format": "The search query string."
    },
    "system_command": {
        "description": "Executes ANY Windows shell command! Use this to open specific drives/folders (e.g. 'explorer C:\\', 'explorer shell:Downloads', 'explorer D:\\'). It also handles volume/brightness (e.g. 'volume 50', 'mute').",
        "input_format": "The exact Windows shell command string."
    },
    "wait": {
        "description": "Waits for a specified number of seconds. ALWAYS use this (e.g. 3) after opening an app before typing into it to let it load.",
        "input_format": "The number of seconds to wait (e.g. 3.0)"
    }
}

TOOL_FUNCTIONS = {
    "open_app": tool_open_app,
    "close_app": tool_close_app,
    "type_text": type_text,
    "press_keys": press_keys,
    "search_web": tool_search_web,
    "system_command": tool_system_command,
    "wait": wait
}
