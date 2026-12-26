"""Free, offline checks. Run with: python -m pytest"""
import httpx2
import pytest
from google.genai import errors

from agent import BUSY, CUSTOMERS, ORDERS, UNAVAILABLE, ask, make_tools
from evaluate import right_script, right_tool


def test_customer_sees_own_order():
    find_order, _ = make_tools("C1")
    assert find_order(1001)["status"] == "shipped"


def test_other_customers_orders_look_like_missing_ones():
    find_order, list_orders = make_tools("C1")
    assert find_order(1005) == find_order(9999) == {"error": "order not found"}
    assert [order["order_id"] for order in list_orders()["orders"]] == [1001, 1002, 1003, 1004]


def test_script_check():
    assert right_script("arabic", "الأوردر في الطريق")
    assert right_script("franco", "el order fel taree2")
    assert not right_script("franco", "الأوردر في الطريق")
    assert not right_script("english", "")
    assert not right_script("english", "Ma3lesh, el order beta3ak et2akhar shwaya")
    assert not right_script("franco", "Your desk lamp is delayed and will arrive in 4 days.")
    assert right_script("english", "Order 1004 (Desk lamp) will arrive in 4 days.")


def test_tool_check():
    row = {"expected_tool": "find_order", "expected_order": "1001"}
    assert right_tool(row, [("find_order", 1001)])
    assert not right_tool(row, [("find_order", 1002)])
    assert right_tool({"expected_tool": "", "expected_order": ""}, [])


@pytest.mark.parametrize(
    "error, expected",
    [
        (errors.ClientError(429, {}), BUSY),
        (errors.ServerError(503, {}), UNAVAILABLE),
        (errors.ServerError(504, {}), UNAVAILABLE),
        (httpx2.ReadTimeout("too slow"), UNAVAILABLE),
        (httpx2.ConnectError("no internet"), UNAVAILABLE),
    ],
)
def test_busy_google_gets_a_friendly_message(error, expected):
    class BrokenChat:
        def send_message(self, message):
            raise error

    assert ask(BrokenChat(), "hi") == expected


def test_customers_with_one_or_no_orders():
    _, one = make_tools("C6")
    _, none = make_tools("C7")
    assert [order["order_id"] for order in one()["orders"]] == [1021]
    assert none() == {"orders": []}


def test_every_order_belongs_to_a_known_customer():
    assert {order["customer_id"] for order in ORDERS} <= set(CUSTOMERS)
