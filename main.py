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


def ask(client, question):
    """One single-turn request: a message is just {"role": ..., "content": ...}."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": question}],
    )
    return response.choices[0].message.content


def main():
    if len(sys.argv) < 2:
        raise SystemExit('Usage: uv run python main.py "your question"')
    print(ask(make_client(), " ".join(sys.argv[1:])))


if __name__ == "__main__":
    main()
