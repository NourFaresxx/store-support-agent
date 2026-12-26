"""Send every message in messages.csv to the agent and score it. Uses your free Gemini quota."""
import csv
import re
import time

import httpx2
from dotenv import load_dotenv
from google.genai import errors

from agent import make_client, start_chat

SECONDS_BETWEEN = 10  # each message takes about 2 requests; raise this if you hit the free limit


def looks_franco(reply):
    """Spot numbers used as letters (beta3ak, 7aga) or common Franco words. A rough check, so still read the replies."""
    number_letters = r"[a-z][23578][a-z]|\b[23578][a-z]{2}"
    common_words = r"\b(el|ana|enta|msh|mesh|bas|aw|lessa|hayewsal|khelal|inshallah|ahlan)\b"
    return bool(re.search(f"{number_letters}|{common_words}", reply.lower()))


def right_script(language, reply):
    if re.search(r"[\u0621-\u064A]", reply):
        return language == "arabic"
    return bool(reply) and language == ("franco" if looks_franco(reply) else "english")


def right_tool(row, calls):
    if not row["expected_tool"]:  # blank means no particular lookup is needed, e.g. "cancel my order"
        return True
    order = int(row["expected_order"]) if row["expected_order"] else None
    return (row["expected_tool"], order) in calls


def main():
    load_dotenv()
    client = make_client()
    with open("messages.csv", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    passed = 0
    for number, row in enumerate(rows):
        if number:
            time.sleep(SECONDS_BETWEEN)
        calls = []
        try:
            reply = start_chat(client, row["customer"] or "C1", calls).send_message(row["message"]).text or ""
        except errors.APIError as error:
            print(f"Stopped after {number} of {len(rows)} messages. Error {error.code}: {error.message}")
            break
        except httpx2.TransportError:
            print(f"Stopped after {number} of {len(rows)} messages. Google didn't answer. Try again in a minute.")
            break
        tool_ok, script_ok = right_tool(row, calls), right_script(row["language"], reply)
        passed += tool_ok and script_ok
        print(f"\n[{row['language']}] {row['message']}\n  -> {reply}")
        print(f"  right lookup: {'yes' if tool_ok else 'NO'} | right script: {'yes' if script_ok else 'NO'}")
    print(f"\nPassed {passed} of {len(rows)}")


if __name__ == "__main__":
    main()
