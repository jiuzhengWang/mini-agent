import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

from tools import TOOLS, execute_tool

load_dotenv()  # real environment variables win over .env

BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
MAX_STEPS = 20  # safety net: stop if the agent keeps acting without finishing

SYSTEM_PROMPT = (
    "You are mini-agent, an assistant that gets things done by calling tools. "
    "Think about what you need, call a tool, read its output, and repeat. "
    "When the task is done, answer in plain text without calling any tool."
)


def make_client():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("Missing DEEPSEEK_API_KEY. Copy .env.example to .env and fill it in.")
    return OpenAI(api_key=api_key, base_url=BASE_URL)


def run_agent(client, messages, task):
    """The ReAct loop: ask the model -> run its tool calls -> feed the results
    back -> repeat, until the model replies in plain text."""
    messages.append({"role": "user", "content": task})
    for _step in range(MAX_STEPS):
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        messages.append(message)  # keeps tool_calls, so tool results can link back
        if not message.tool_calls:
            return message.content  # no more actions: this is the final answer
        for call in message.tool_calls:
            print(f"  [tool] {call.function.name}({call.function.arguments})")
            result = execute_tool(call.function.name, call.function.arguments)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "(stopped: reached the step limit)"


def repl(client):
    print("mini-agent — type 'exit' or press Ctrl-D to quit.")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    while True:
        try:
            task = input("you> ").strip()
        except EOFError:
            break
        if not task:
            continue
        if task.lower() in {"exit", "quit"}:
            break
        print(f"agent> {run_agent(client, messages, task)}")


def main():
    client = make_client()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if len(sys.argv) > 1:  # one-shot mode: task as command-line argument
        print(run_agent(client, messages, " ".join(sys.argv[1:])))
    else:  # interactive mode
        repl(client)


if __name__ == "__main__":
    main()
