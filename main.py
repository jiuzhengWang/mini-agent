import os

from dotenv import load_dotenv

# Reads .env if it exists. Variables already in the real environment win,
# so `export DEEPSEEK_API_KEY=...` takes precedence over the file.
load_dotenv()

REQUIRED_VARS = ["DEEPSEEK_API_KEY"]  # chat model
OPTIONAL_VARS = ["SERPER_API_KEY"]    # web search (added in a later commit)


def check_config():
    # Never print a key's value, only whether it is set.
    for var in REQUIRED_VARS + OPTIONAL_VARS:
        status = "set" if os.environ.get(var) else "NOT SET"
        print(f"  {var}: {status}")
    missing = [v for v in REQUIRED_VARS if not os.environ.get(v)]
    if missing:
        raise SystemExit(
            f"Missing {', '.join(missing)}. Copy .env.example to .env and fill it in."
        )


def main():
    check_config()
    print("Config OK.")


if __name__ == "__main__":
    main()
