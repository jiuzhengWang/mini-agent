import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # real environment variables win over .env

BASE_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")


def make_client():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("Missing DEEPSEEK_API_KEY. Copy .env.example to .env and fill it in.")
    return OpenAI(api_key=api_key, base_url=BASE_URL)


def chat(client, messages, question):
    """One turn of conversation.

    The API is stateless: it remembers nothing between requests. "Memory" is
    just us resending the whole messages list every time.
    """
    messages.append({"role": "user", "content": question})
    response = client.chat.completions.create(model=MODEL, messages=messages)
    answer = response.choices[0].message.content
    messages.append({"role": "assistant", "content": answer})
    return answer


def repl(client):
    print("mini-agent chat — type 'exit' or press Ctrl-D to quit.")
    messages = []
    while True:
        try:
            question = input("you> ").strip()
        except EOFError:
            break
        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            break
        print(f"agent> {chat(client, messages, question)}")


def main():
    client = make_client()
    if len(sys.argv) > 1:  # one-shot mode: question as command-line argument
        print(chat(client, [], " ".join(sys.argv[1:])))
    else:  # interactive mode
        repl(client)


if __name__ == "__main__":
    main()
