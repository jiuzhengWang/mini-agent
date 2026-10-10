"""Tools the agent can call.

A tool has two halves:
- a JSON schema that tells the model the tool exists and how to call it
- a Python function that actually runs the call

Adding a tool = add a schema to TOOLS + add a branch in execute_tool.
"""
import json
import os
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

READ_FILE_TOOL = {
    "type": "function",
    "function": {
        "name": "read_file",
        "description": "Read a UTF-8 text file and return its contents.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file, relative to the working directory."},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
}

WRITE_FILE_TOOL = {
    "type": "function",
    "function": {
        "name": "write_file",
        "description": "Write text to a file, creating parent directories. Overwrites if it exists.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file, relative to the working directory."},
                "content": {"type": "string", "description": "The full text to write."},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    },
}

TOOLS = [BASH_TOOL, READ_FILE_TOOL, WRITE_FILE_TOOL]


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


# File tools may only touch paths inside the directory the agent was launched from.
WORKDIR = os.path.realpath(os.getcwd())


def resolve_path(path):
    """Turn a (possibly relative) path into an absolute one inside WORKDIR."""
    full = os.path.realpath(os.path.join(WORKDIR, path))
    if full != WORKDIR and not full.startswith(WORKDIR + os.sep):
        raise ValueError(f"path escapes the working directory: {path}")
    return full


def read_file(path):
    full = resolve_path(path)
    if not os.path.isfile(full):
        return f"Error: no such file: {path}"
    with open(full, encoding="utf-8") as f:
        return truncate(f.read())


def write_file(path, content):
    full = resolve_path(path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Wrote {len(content)} characters to {path}."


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
    try:
        if name == "bash":
            command = args.get("command")
            if not isinstance(command, str):
                return "Error: 'command' must be a string."
            return run_bash(command, args.get("timeout", 60))
        if name == "read_file":
            return read_file(args["path"])
        if name == "write_file":
            return write_file(args["path"], args["content"])
    except KeyError as e:
        return f"Error: missing required argument {e}."
    except (ValueError, OSError) as e:
        return f"Error: {e}"
    return f"Error: unknown tool '{name}'."
