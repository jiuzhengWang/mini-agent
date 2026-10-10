"""Tools the agent can call.

A tool has two halves:
- a JSON schema that tells the model the tool exists and how to call it
- a Python function that actually runs the call

Adding a tool = add a schema to TOOLS + add a branch in execute_tool.
"""
import json
import subprocess

MAX_OUTPUT_CHARS = 6000  # keep tool output small enough for the context window

BASH_TOOL = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Run a shell command and return its combined stdout/stderr output.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The shell command to run."},
                "timeout": {
                    "type": "integer",
                    "description": "Seconds before the command is killed. Default 60, max 300.",
                },
            },
            "required": ["command"],
            "additionalProperties": False,
        },
    },
}

TOOLS = [BASH_TOOL]


def run_bash(command, timeout=60):
    timeout = max(1, min(int(timeout), 300))
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return f"Error: command timed out after {timeout} seconds."
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        output = f"(exit code {result.returncode})\n{output}"
    return truncate(output or "(no output)")


def truncate(text):
    if len(text) > MAX_OUTPUT_CHARS:
        return text[:MAX_OUTPUT_CHARS] + f"\n... (truncated, {len(text)} chars total)"
    return text


def execute_tool(name, arguments_json):
    """Run one tool call and return its output as a plain string.

    Bad input becomes an error *message* the model can read and recover from,
    never an exception that crashes the loop.
    """
    try:
        args = json.loads(arguments_json)
    except json.JSONDecodeError as e:
        return f"Error: tool arguments are not valid JSON: {e}"
    if not isinstance(args, dict):
        return "Error: tool arguments must be a JSON object."
    if name == "bash":
        command = args.get("command")
        if not isinstance(command, str):
            return "Error: 'command' must be a string."
        return run_bash(command, args.get("timeout", 60))
    return f"Error: unknown tool '{name}'."
