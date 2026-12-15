from contextlib import contextmanager

import pytest

from core.answering.answer import Answer
from core.assistant.pipeline import Assistant
from core.assistant.routing import Router, detect


@pytest.mark.parametrize("masked,query,route", [
    ("hi", "hi", "greeting"),
    ("Namaste ji", "Namaste", "greeting"),
    ("thank you so much", "thank you", "thanks"),
    ("What is my account balance?", "What is my account balance?", "personal"),
    ("mera balance kitna hai", "What is my account balance?", "personal"),
    ("How can I check my balance?", "How can I check my balance?", "answer"),            # a how-to is answerable
    ("My debit card is stolen", "My debit card is stolen", "urgent"),
    ("mera card kho gaya", "My card is lost", "urgent"),
    ("Money debited without my permission from my account", "...", "urgent"),
    ("I want to file a complaint", "I want to file a complaint", "complaint"),
    ("How do I change my mobile number?", "How do I change my mobile number?", "service"),
    ("I want to open a savings account", "I want to open a savings account", "apply"),
    ("What is the weather in Delhi?", "What is the weather in Delhi?", "out_of_scope"),
    ("Which stocks should I buy?", "Which stocks should I buy?", "no_advice"),
    ("Should I buy bitcoin?", "Should I buy bitcoin?", "no_advice"),
    ("Does AU Bank offer cryptocurrency trading accounts?", "Does AU Bank offer cryptocurrency trading accounts?", "answer"),
    ("What is the Zenith+ annual fee?", "What is the Zenith+ annual fee?", "answer"),
    ("hi, what are the FD rates?", "What are the FD rates?", "answer"),                  # not just a greeting
])
def test_detect(masked, query, route):
    assert detect(masked, query) == route


class FakeConn:
    def execute(self, sql, params=()):
        return self

    def fetchall(self):
        return [("https://www.au.bank.in/report-unauthorised-transactions",)]


def test_only_existing_pages_become_action_links():
    @contextmanager
    def connect():
        yield FakeConn()
    r = Router(connect=connect)
    urls = [a["url"] for a in r.route("My card is stolen", "My card is stolen").actions]
    assert urls == ["tel:18001200 1200".replace(" ", ""), "https://www.au.bank.in/report-unauthorised-transactions"]


class NoCalls:
    def chat(self, *a, **k):
        raise AssertionError("no model call expected")

    def search(self, *a, **k):
        raise AssertionError("no search expected")


def test_fixed_routes_skip_search_and_model():
    bot = Assistant(settings=None, llm=NoCalls(), searcher=NoCalls(), router=Router(verify=False))
    for msg, route in [("hello", "greeting"), ("what is my balance", "personal"), ("cricket score today", "out_of_scope")]:
        u, a = bot.ask(msg, [])
        assert isinstance(a, Answer) and a.route == route and a.text
    u, a = bot.ask("namaste", [])
    assert len(a.follow_ups) == 3