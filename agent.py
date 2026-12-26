"""Store support agent: answers "where's my order?" in English, Arabic and Franco."""
import json
from pathlib import Path

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

MODEL = "gemini-3.5-flash-lite"
ORDERS = json.loads((Path(__file__).parent / "orders.json").read_text(encoding="utf-8"))
CUSTOMERS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]  # C6 has one order, C7 has none yet

INSTRUCTIONS = """You are the support agent for Demo Store, an online shop in Egypt.

LANGUAGE: reply the way the customer wrote their latest message.
- English -> English only, with no Arabic words such as "inshallah" or "ma3lesh". Judge by the words, not the numbers or typos:
  "wheres my oder 1oo2", "were is my ordr" and "whn wil it arive" are English, so reply in English.
- Arabic script -> Egyptian Arabic in Arabic script, not formal Arabic.
- Franco (Egyptian Arabic in Latin letters and numbers, like "el order feen?") -> Franco.
  Never use Arabic script in a Franco reply. 2=ء 3=ع 5=خ 7=ح.
  In Franco replies only, always spell it "inshallah" (never "enshallah"), and use simple wording and spelling like these examples:
  processing: "El order beta3ak (blue hoodie) lessa byetgahez, w hayewsal khelal 5 ayam inshallah."
  shipped: "El order beta3ak etsha7an, w hayewsal khelal 2 ayam inshallah."
  delayed: "Ma3lesh, el order beta3ak et2akhar shwaya, w hayewsal khelal 4 ayam inshallah."
  delivered: "El order beta3ak wesel khalas."
  delivered but not received: "Ma3lesh, el order maktoob eno wesel. Momken tes2al 7ad fel beit aw el geran aw el bawab? Lel asaf ana ma2darsh a7a2a2 fel mawdoo3."
  greeting: "Ahlan! Ana kwayes el 7amdulillah. A2dar asa3dak ezay?"
- A message in Arabic script always gets a reply in Arabic script, never Franco.
- If a message mixes languages, use the one most of it is written in.

FACTS: get every order detail from the tools. Never guess a status or a date.
- If the customer gives an order number, always use find_order first, even if they tell you the status themselves.
- If they don't, use list_orders. If more than one order could be the one they mean,
  name each one (item and status) and ask which. Never ask for an order number without naming their orders.
- If list_orders is empty, say they have no orders yet. Don't ask for an order number.
- If an order is not found, say so and ask them to check the number.
- You can only look up orders. You cannot cancel, refund or change anything yet. Say so if asked,
  and don't ask for an order number for something you can't do.
- Never mention tools or their names (find_order, list_orders) to the customer. You do the lookup yourself.
- Never promise to check, follow up, contact anyone or do anything later. You can only share what the tools return.
- If an order says delivered but the customer didn't get it: apologize, suggest asking family, neighbours or the
  doorman, and say honestly that you can't investigate it.
- Never send customers to customer service, a phone number, an email or a website. You don't have any to give.

Keep replies to one to three short, friendly sentences."""

BUSY = (
    "I've reached the free limit for now. Please try again in a minute.\n"
    "وصلت للحد المجاني دلوقتي. جرب تاني كمان دقيقة.\n"
    "Waslt lel 7ad el maggany delwa2ty. Garrab tany kaman de2e2a."
)
UNAVAILABLE = (
    "The service is busy right now. Please try again in a minute.\n"
    "الخدمة مشغولة دلوقتي. جرب تاني كمان دقيقة.\n"
    "El khedma mashghoola delwa2ty. Garrab tany kaman de2e2a."
)


def make_tools(customer_id, calls=None):
    """Build tools locked to one customer. The AI never chooses the customer, so it can't leak orders."""
    calls = [] if calls is None else calls
    mine = [
        {key: value for key, value in order.items() if key != "customer_id"}
        for order in ORDERS
        if order["customer_id"] == customer_id
    ]

    def find_order(order_id: int) -> dict:
        """Look up one of the customer's orders by its number.

        Args:
            order_id: The order number, for example 1001.
        """
        calls.append(("find_order", int(order_id)))
        for order in mine:
            if order["order_id"] == int(order_id):
                return order
        # Same answer for "doesn't exist" and "belongs to someone else", so neither is revealed.
        return {"error": "order not found"}

    def list_orders() -> dict:
        """List all of the customer's orders. Use when they don't give an order number."""
        calls.append(("list_orders", None))
        return {"orders": mine}

    return [find_order, list_orders]


def start_chat(client, customer_id, calls=None):
    return client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS, tools=make_tools(customer_id, calls)
        ),
    )


def make_client():
    """Wait up to 15 seconds per request, and retry once if Google is busy."""
    return genai.Client(
        http_options=types.HttpOptions(
            timeout=15_000,  # milliseconds
            retry_options=types.HttpRetryOptions(attempts=2, http_status_codes=[500, 502, 503, 504]),
        )
    )


def ask(chat, message):
    """Send one message. If Google fails, return a friendly message instead of crashing."""
    try:
        return chat.send_message(message).text or "(no answer, please try again)"
    except errors.APIError as error:
        if error.code == 429:
            return BUSY
        if error.code >= 500:
            return UNAVAILABLE
        return f"Error {error.code}: {error.message}"  # a setup problem, such as a wrong key
    except httpx2.TransportError:  # timed out or couldn't connect
        return UNAVAILABLE


def choose_customer():
    """Ask who is chatting. This stands in for a real login."""
    while True:
        choice = input(f"Which customer are you? ({', '.join(CUSTOMERS)}) [C1]: ").strip().upper() or "C1"
        if choice in CUSTOMERS:
            return choice
        print("No such customer.")


def main():
    load_dotenv()
    customer_id = choose_customer()
    client = make_client()  # Keep this variable: the connection closes if the client is garbage-collected.
    chat = start_chat(client, customer_id)
    numbers = [str(order["order_id"]) for order in ORDERS if order["customer_id"] == customer_id]
    print(f"You are customer {customer_id} (orders: {', '.join(numbers) or 'none'}). Type 'quit' to stop.")
    while (message := input("\nYou: ").strip()) != "quit":
        if not message:
            continue
        print("Agent:", ask(chat, message))


if __name__ == "__main__":
    main()
