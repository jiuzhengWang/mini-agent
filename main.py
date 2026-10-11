import os
import platform
import sys
from datetime import date

from dotenv import load_dotenv
from openai import OpenAI
from prompt_toolkit import prompt

from tools import TOOLS, execute_tool

load_dotenv()  # real environment variables win over .env

BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
MAX_STEPS = 20  # safety net: stop if the agent keeps acting without finishing

# Rough deepseek-chat prices in USD per million tokens, for the cost estimate.
# Prices change — check https://api-docs.deepseek.com/quick_start/pricing.
PRICE_PER_M_INPUT = 0.27
PRICE_PER_M_OUTPUT = 1.10


def build_system_prompt():
    """Standing instructions + where the agent is running.

    Real coding agents (Claude Code, Codex, ...) all inject this: the model
    cannot guess which OS or shell it is on, and commands differ by platform.
    """
    return f"""You are mini-agent, an assistant that gets things done by calling tools.
Think about what you need, call a tool, read its output, and repeat.
When the task is done, answer in plain text without calling any tool.

You are running in this environment:
- OS: {platform.system()} {platform.release()} ({platform.machine()})
- Shell: {os.environ.get("SHELL", "unknown")}
- Working directory: {os.getcwd()}
- Today's date: {date.today().isoformat()}

Use this when writing commands: flags and package managers differ by platform
(e.g. this is not necessarily Linux, so do not assume apt or GNU sed).
Prefer read_file/write_file over shell tricks like cat or heredocs for file work.
If a safety guard rejects a command, accept that and tell the user — never retry it."""


def make_client():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("Missing DEEPSEEK_API_KEY. Copy .env.example to .env and fill it in.")
    return OpenAI(api_key=api_key, base_url=BASE_URL)


def run_agent(client, messages, task):
    """The ReAct loop: ask the model -> run its tool calls -> feed the results
    back -> repeat, until the model replies in plain text."""
    messages.append({"role": "user", "content": task})
    total_in = total_out = 0
    answer = "(stopped: reached the step limit)"
    for step in range(1, MAX_STEPS + 1):
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        total_in += response.usage.prompt_tokens
        total_out += response.usage.completion_tokens
        print(f"  [step {step}] tokens: +{response.usage.prompt_tokens} in"
              f" / +{response.usage.completion_tokens} out")
        message = response.choices[0].message
        messages.append(message)  # keeps tool_calls, so tool results can link back
        if not message.tool_calls:
            answer = message.content  # no more actions: this is the final answer
            break
        for call in message.tool_calls:
            print(f"  [tool] {call.function.name}({call.function.arguments})")
            result = execute_tool(call.function.name, call.function.arguments)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    cost = total_in * PRICE_PER_M_INPUT / 1e6 + total_out * PRICE_PER_M_OUTPUT / 1e6
    print(f"  [usage] total: {total_in} in / {total_out} out (~${cost:.4f})")
    return answer


def ask_user():
    """Read one line of user input.

    With a real terminal, use prompt_toolkit: it does its own line editing and
    rendering, so it is immune to macOS libedit's display bugs with multibyte
    (e.g. Chinese) text. With piped stdin (scripts, tests), fall back to input().
    """
    if sys.stdin.isatty():
        return prompt("you> ")
    return input("you> ")


def repl(client):
    print("mini-agent — type 'exit' or press Ctrl-D to quit.")
    messages = [{"role": "system", "content": build_system_prompt()}]
    while True:
        try:
            task = ask_user().strip()
        except EOFError:
            break
        if not task:
            continue
        if task.lower() in {"exit", "quit"}:
            break
        print(f"agent> {run_agent(client, messages, task)}")


def main():
    client = make_client()
    messages = [{"role": "system", "content": build_system_prompt()}]
    if len(sys.argv) > 1:  # one-shot mode: task as command-line argument
        print(run_agent(client, messages, " ".join(sys.argv[1:])))
    else:  # interactive mode
        repl(client)


if __name__ == "__main__":
    main()
