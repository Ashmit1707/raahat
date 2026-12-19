"""Replay fictional turns and recorded extraction results without external services."""
import intake
from phone import prompts

examples = [
    ("English", "voice", "en", [
        ("The road is blocked in Gund. Three of us outside, all safe, no children or elderly.",
         dict(location="Gund", kind="road", people=3, exposure="outdoors", lifeThreat=False, vulnerable=0)),
        ("Three blankets, please.", dict(needs={"blankets":3}))],
     "Three people outside in Gund need three blankets. All are safe. No children or elderly people.", "गुंड में बाहर तीन लोगों को तीन कंबल चाहिए। सभी सुरक्षित हैं। कोई बच्चा या बुज़ुर्ग नहीं है।"),
    ("Mixed", "voice", "hi", [
        ("सोनमर्ग में road बंद है। हम चार लोग हैं।", dict(location="Sonamarg", kind="road", people=4)),
        ("सब सुरक्षित हैं। Actually five people, एक बच्चा। पाँच meals चाहिए।", dict(lifeThreat=False, people=5, vulnerable=1, needs={"meals":5}))],
     "Five people in Sonamarg, including one child, need five meals. All are safe. Call dropped.", "सोनमर्ग में एक बच्चे सहित पाँच लोगों को पाँच भोजन चाहिए। सभी सुरक्षित हैं। कॉल कट गई।"),
    ("Emergency", "voice", "hi", [("एक व्यक्ति घायल है।", dict(lifeThreat=True))],
     "One person injured.", "एक व्यक्ति घायल है।"),
    ("Message", "sms", "en", [("Power out near Kangan market. Need blankets.", dict(location="Kangan", landmark="Market", kind="power", needs={"blankets":None}))],
     "Power cut at Kangan market. Blanket count unknown.", "कंगन बाज़ार में बिजली गुल है। कंबलों की संख्या अज्ञात है।"),
]


def replay():
    for i, (name, source, lang, turns, en, hi) in enumerate(examples):
        row = intake.create("demo"+name, source, f"+1202555010{i}")
        if not row:
            continue
        row.update(lang=lang, summary=dict(en=en, hi=hi), simulated=True)
        row["vulnerableQuote"] = {"English":"no children or elderly", "Mixed":"एक बच्चा"}.get(name)
        for text, facts in turns:
            row["transcript"] += text if source == "sms" else "Caller: "+text+"\n"
            row["facts"].update(facts)
            if source == "voice":
                key = "urgent" if row["facts"]["lifeThreat"] else intake.missing(row["facts"]) or "done"
                row["transcript"] += "Raahat: "+prompts[key][lang=="hi"]+"\n"
        intake.finish(row)


if __name__ == "__main__":
    replay()
