"""Send every message in messages.csv to the agent and score it. Uses your free Gemini quota."""
import csv
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

from agent import start_chat

SECONDS_BETWEEN = 30  # each message takes about 2 requests; the free tier may allow only 5 a minute


def right_script(language, reply):
    # shortcut: can't tell Franco from English, read those replies yourself until there is a real check
    has_arabic = bool(re.search(r"[\u0621-\u064A]", reply))
    return bool(reply) and has_arabic == (language == "arabic")


def right_tool(row, calls):
    order = int(row["expected_order"]) if row["expected_order"] else None
    return (row["expected_tool"], order) in calls


def main():
    load_dotenv()
    client = genai.Client()
    with open("messages.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    passed = 0
    for number, row in enumerate(rows):
        if number:
            time.sleep(SECONDS_BETWEEN)
        calls = []
        try:
            reply = start_chat(client, "C1", calls).send_message(row["message"]).text or ""
        except errors.APIError as error:
            print(f"Stopped after {number} of {len(rows)} messages. Error {error.code}: {error.message}")
            break
        tool_ok, script_ok = right_tool(row, calls), right_script(row["language"], reply)
        passed += tool_ok and script_ok
        print(f"\n[{row['language']}] {row['message']}\n  -> {reply}")
        print(f"  right lookup: {'yes' if tool_ok else 'NO'} | right script: {'yes' if script_ok else 'NO'}")
    print(f"\nPassed {passed} of {len(rows)}")


if __name__ == "__main__":
    main()
