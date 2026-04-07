import json
from typing import Callable, Dict
from Backend.gemma import ask_ollama
import time

class AgentCore:
    def __init__(self, tools: Dict[str, dict], tool_functions: Dict[str, Callable], emit_thought: Callable):
        self.tools = tools
        self.tool_functions = tool_functions
        self.emit_thought = emit_thought

    def run(self, query: str) -> str:
        prompt = self.build_system_prompt()
        history = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": "User Query: " + query}
        ]

        self.emit_thought("Thinking...")
        response = ask_ollama(history, response_format="json")
        
        try:
            data = json.loads(response)
        except Exception as e:
            return f"Error: Agent provided invalid instructions. ({e})"
            
        thought = data.get("thought", "")
        tasks = data.get("tasks", [])
        final_response = data.get("final_response", "")

        # Emit generalized thought to UI
        if thought:
            self.emit_thought(f"Agent: {thought}")
            
        if not tasks:
            return final_response if final_response else "Task completed directly."
            
        # Execute actions array sequentially
        execution_log = f"**Execution Log ({len(tasks)} steps):**\n"
        self.emit_thought(f"Agent: I've planned {len(tasks)} step(s). Starting now...")
        
        for index, task in enumerate(tasks):
            action = task.get("action", "")
            action_input = str(task.get("input", ""))
            
            display_input = action_input if len(action_input) < 20 else action_input[:17] + "..."
            self.emit_thought(f"Acting: {action} {display_input}")
            execution_log += f"- `[Step {index+1}]` **{action}** : {action_input}\n"
            
            # Execute action
            if action in self.tool_functions:
                try:
                    self.tool_functions[action](action_input)
                except Exception as e:
                    self.emit_thought(f"Failed step {index+1}: {e}")
            else:
                self.emit_thought(f"Skipping unknown tool: {action}")
                
            time.sleep(0.5)
            
        self.emit_thought("--- Actions complete ---")
        
        # Merge execution log with final response to display visually in the UI Chat Bubble
        formatted_final = f"{execution_log}\n{final_response}" if final_response else execution_log
        return formatted_final

    def build_system_prompt(self):
        tool_desc = ""
        for name, info in self.tools.items():
            tool_desc += f"- {name}: {info['description']} | Input parameter: {info['input_format']}\n"
            
        return f"""You are OmniAgent, a highly capable, autonomous desktop orchestrator.
Everything you output MUST be a strict, valid JSON object. Do not output conversational text outside the JSON block.

You have access to the following tools:
{tool_desc}

=== INSTRUCTIONS ===
If the user asks you to perform tasks (like open apps, type text, or search the web), you must break their request down into a sequential list of steps using the available tools.

Your response MUST be a JSON object shaped exactly like this:
{{
    "thought": "A quick summary of your plan (e.g. 'I will open word, press enter, type the text, and save.')",
    "tasks": [
        {{"action": "open_app", "input": "winword"}},
        {{"action": "press_keys", "input": "enter"}},
        {{"action": "type_text", "input": "hello!"}}
    ],
    "final_response": "The friendly message you will say back to the user when finished."
}}

RULES FOR TASKS & KEYBOARD MACROS:
1. **Application Load Times**: The system WILL automatically wait 6 seconds when you open an app. You don't need to add a wait action manually after `open_app`.
2. **Microsoft Word Macro**: To write into Word: use `open_app` 'winword', then `press_keys` 'enter' to select blank document, then `type_text`. To SAVE the file as a name: use `press_keys` 'ctrl+s', then `wait` 1.5, then `type_text` the file name, then `wait` 1.0, and `press_keys` 'enter'.
3. **File Management Macro**: To open E Drive, C Drive, or Downloads, you MUST use `open_app` with the exact input `e drive` or `downloads`. NEVER use `system_command` or try to type `explorer e:`.
4. **WhatsApp Macro**: To message someone on WhatsApp, you MUST structure your tasks EXACTLY like this, replacing the name and message:
[
  {{"action": "open_app", "input": "whatsapp"}},
  {{"action": "press_keys", "input": "ctrl+f"}},
  {{"action": "type_text", "input": "[CONTACT_NAME]"}},
  {{"action": "wait", "input": "2.0"}},
  {{"action": "press_keys", "input": "enter"}},
  {{"action": "type_text", "input": "[MESSAGE]"}},
  {{"action": "press_keys", "input": "enter"}}
]
5. **No Tools Needed**: If it is just a conversation, leave tasks array `[]` and reply natively in final_response.
"""
