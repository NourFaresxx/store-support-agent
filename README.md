# Store support agent

An AI support agent for a fake online store. It looks up orders and replies in English, Arabic or Franco, matching the customer.

## Setup (Windows)

1. Open this folder in VS Code, then open Terminal > New Terminal.
2. Run these one at a time:

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
```

3. Open `.env` and replace `paste-your-key-here` with your Gemini key. Git ignores this file, so your key stays off GitHub.

On Mac or Linux, use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

## Run

| What | Command |
| --- | --- |
| Check the code (free, no AI) | `.venv\Scripts\python -m pytest` |
| Chat with the agent | `.venv\Scripts\python agent.py` |
| Score it on all three languages (about 7 minutes) | `.venv\Scripts\python evaluate.py` |

## Files

- `agent.py`: the instructions, the two order lookups and the chat
- `orders.json`: 21 fake orders. Customers C1 to C5 have four each, C6 has one and C7 has none
- `messages.csv`: test messages. Add your own here. Leave `customer` blank for C1
- `evaluate.py`: sends the test messages and scores the replies
- `test_agent.py`: offline checks, including that customers can't see each other's orders
