# Tests the custom action without a running Rasa server (Chapter 12, Section 7)
# Usage: python test_actions.py
import asyncio
import sys

from rasa_sdk import Tracker
from rasa_sdk.executor import CollectingDispatcher

from actions.actions import ActionMajorInfo

sys.stdout.reconfigure(encoding="utf-8")


def ask(intent, major):
    tracker = Tracker(
        sender_id="user1", slots={"major": major},
        latest_message={"intent": {"name": intent}},
        events=[], paused=False, followup_action=None,
        active_loop={}, latest_action_name=None,
    )
    dispatcher = CollectingDispatcher()
    asyncio.run(ActionMajorInfo().run(dispatcher, tracker, {}))
    return dispatcher.messages[0]["text"]


tests = [
    ("ask_fees", "هندسة الحاسوب", "35"),
    ("ask_admission", "المحاسبة", "65"),
    ("give_major", "علم الحاسوب", "28"),
    ("ask_fees", None, "لأي تخصص"),
    ("ask_fees", "الطب", "لا يوجد"),
]
for intent, major, expected in tests:
    reply = ask(intent, major)
    assert expected in reply, reply
    print(f"OK  {intent:14} {major}  ->  {reply}")
