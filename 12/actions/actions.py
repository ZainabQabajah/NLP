# Custom actions: ordinary Python that looks the answer up (Chapter 12, Section 6)
from rasa_sdk import Action
from rasa_sdk.events import SlotSet

# SAMPLE numbers for the assignment, not the university's official ones.
# fee = price of one credit hour in JOD, average = lowest accepted Tawjihi average
MAJORS = {
    "هندسة الحاسوب": {"fee": 35, "average": 80},
    "الهندسة المدنية": {"fee": 35, "average": 80},
    "الهندسة المعمارية": {"fee": 38, "average": 85},
    "هندسة الميكاترونكس": {"fee": 34, "average": 80},
    "علم الحاسوب": {"fee": 28, "average": 70},
    "تكنولوجيا المعلومات": {"fee": 27, "average": 65},
    "المحاسبة": {"fee": 24, "average": 65},
    "إدارة الأعمال": {"fee": 23, "average": 65},
}


class ActionListMajors(Action):
    def name(self):
        return "action_list_majors"

    async def run(self, dispatcher, tracker, domain):
        dispatcher.utter_message(text="التخصصات المتوفرة:\n" + "\n".join(MAJORS))
        return []


class ActionMajorInfo(Action):
    def name(self):
        return "action_major_info"

    async def run(self, dispatcher, tracker, domain):
        major = tracker.get_slot("major")                      # from this message or an earlier one
        intent = tracker.latest_message["intent"]["name"]      # what the user asked about
        info = MAJORS.get(major)                               # the lookup

        if info is None:
            text = "لأي تخصص؟" if major is None else f"لا يوجد لدي تخصص «{major}». اختر من هذه التخصصات:"
            buttons = [{"title": name, "payload": f'/{intent}{{"major": "{name}"}}'} for name in MAJORS]
            dispatcher.utter_message(text=text, buttons=buttons)
            return [SlotSet("major", None)]

        fee = f"سعر الساعة {info['fee']} ديناراً"
        average = f"معدل القبول {info['average']}% فما فوق"
        if intent == "ask_fees":
            answer = fee
        elif intent == "ask_admission":
            answer = average
        else:
            answer = f"{fee}، و{average}"
        dispatcher.utter_message(text=f"{major}: {answer} (رقم تجريبي).")
        return []
