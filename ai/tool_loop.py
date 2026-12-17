import json
from ai.llm import chat, tool_ollama
from ai.tools import TOOLS, run_tool

SYSTEM = ("You are the host of a quiz game. Use the tools to read or change scores. "
          "Never state scores you did not get from a tool.")

def run_tool_loop(user_text, scoreboard, max_steps=5):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": user_text},
    ]
    for _ in range(max_steps):
        reply = tool_ollama(messages, tools=TOOLS)
        messages.append(reply.raw)                  # keep the model's request in history

        if not reply.tool_calls:                    # no tools wanted: this is the final answer
            return reply.text

        for call in reply.tool_calls:
            result = run_tool(call.name, call.args, scoreboard)
            print(f"[tool] {call.name}({call.args}) -> {result}")   # debug line, keep it
            messages.append({
                "role": "tool",
                "tool_name": call.name,
                "content": json.dumps(result),
            })
    return "Stopped: too many tool steps."