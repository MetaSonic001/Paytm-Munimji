""""Suniye": any screen of the merchant app, read aloud in the merchant's language.

Built only from the same numbers the screen shows (forecast, money map, udhaar, insights), with fixed sentence
templates in English, Hindi and Marathi. No LLM writes these, so no rupee can be invented; the voice is Edge TTS.
"""
from __future__ import annotations

from datetime import date
from urllib.parse import quote

from fastapi import APIRouter

from . import config, tools
from .insights import insights
from .services import forecast
from .tips import WD, WD_HI, WD_MR, dl
from .util import inr

router = APIRouter(prefix="/api")
M = config.DEMO_MERCHANT
ROUTINE = ("daily_expense", "edi")


NAME_LOCAL = {"Rahul": "राहुल"}


def _label(label: str, lang: str) -> str:
    """Payee labels are stored in English; say the common ones in the merchant's language."""
    if lang != "en" and label.lower().startswith("shop rent"):
        return "दुकान का किराया" if lang == "hi" else "दुकानाचे भाडे"
    if lang != "en" and label.lower().startswith("paytm loan repayment"):
        return "पेटीएम लोन की किस्त" if lang == "hi" else "पेटीएम कर्जाचा हप्ता"
    return label


def _speak(lang: str, en: str, hi: str, mr: str) -> dict:
    text = {"en": en, "hi": hi, "mr": mr}[lang].replace("~", "")
    return {"lang": lang, "text": text, "text_en": en, "audio_url": f"/api/tts/stream?lang={lang}&text={quote(text)}"}


def _gap(f) -> tuple[str, str, str]:
    sf = f["shortfall"]
    if not sf:
        lo = inr(min(d["balance_p50"] for d in f["days"]))
        return (f"The next 14 days look safe. Even on the lowest day you should have about {lo}.",
                f"अगले 14 दिन ठीक दिख रहे हैं। सबसे कम वाले दिन भी आपके पास लगभग {lo} रहेंगे।",
                f"पुढचे 14 दिवस ठीक दिसत आहेत. सर्वात कमी दिवशीही तुमच्याकडे सुमारे {lo} राहतील.")
    g, p = inr(sf["gap_p50"]), round(sf["probability"] * 100)
    return (f"On {dl(sf['date'], 'en')} you may be about {g} short. The chance is {p} percent.",
            f"{dl(sf['date'], 'hi')} को लगभग {g} कम पड़ सकते हैं। इसकी {p} प्रतिशत संभावना है।",
            f"{dl(sf['date'], 'mr')} रोजी सुमारे {g} कमी पडू शकतात. याची {p} टक्के शक्यता आहे.")


@router.get("/explain")
def explain(screen: str = "home", lang: str = "hi", day: str | None = None, period: int = 30):
    lang = lang if lang in ("en", "hi", "mr") else "hi"
    prof = tools.get_merchant_profile(M)
    fe = (prof.get("owner") or "Rahul").split()[0]   # English name for the English line
    first = NAME_LOCAL.get(fe, fe)                    # Devanagari name for Hindi / Marathi
    if not prof.get("activated") and screen != "home":
        if screen == "hisaab":
            ins = insights()
            cur = ins["series"][-period:]
            tot = inr(sum(d["total"] for d in cur))
            return _speak(lang,
                f"In the last {period} days {tot} came in on your Paytm QR. Paytm sees only its own QR. Turn on Munimji to see "
                "PhonePe, GPay, card and cash too, and the next 14 days.",
                f"पिछले {period} दिन में आपके पेटीएम QR पर {tot} आए। पेटीएम सिर्फ़ अपना QR देखता है। मुनीमजी चालू कीजिए, PhonePe, GPay, "
                "कार्ड और नकद भी दिखेगा, और अगले 14 दिन का हाल भी।",
                f"मागील {period} दिवसांत तुमच्या पेटीएम QR वर {tot} आले. पेटीएम फक्त स्वतःचा QR पाहतो. मुनीमजी सुरू करा, PhonePe, GPay, "
                "कार्ड आणि रोखही दिसेल, आणि पुढच्या 14 दिवसांचा अंदाजही.")
        return _speak(lang, tools.INACTIVE["en"], tools.INACTIVE["hi"], tools.INACTIVE["mr"])
    f = forecast.cash_forecast(M)
    sf = f["shortfall"]

    if screen == "home":
        mm = tools.get_money_map(M)
        y = mm["yesterday"]
        if not prof.get("activated"):
            p = inr(y["paytm"])
            return _speak(lang,
                f"Hello {fe} ji. Yesterday {p} came in on your Paytm QR. Paytm sees only its own QR. Turn on Munimji and it will see "
                "all your money and warn you before it runs short. Press the blue button, Activate Munimji.",
                f"नमस्ते {first} जी। कल आपके पेटीएम QR पर {p} आए। पेटीएम सिर्फ़ अपने QR का पैसा देखता है। मुनीमजी चालू कीजिए, "
                "वह आपका पूरा हिसाब देखेगा और पैसे कम पड़ने से पहले बताएगा। नीला बटन दबाइए, मुनीमजी चालू करें।",
                f"नमस्कार {first}जी. काल तुमच्या पेटीएम QR वर {p} आले. पेटीएम फक्त स्वतःच्या QR चे पैसे पाहतो. मुनीमजी सुरू करा, "
                "तो तुमचा पूर्ण हिशोब पाहील आणि पैसे कमी पडण्याआधी सांगेल. निळे बटण दाबा.")
        tot = inr(sum(v for v in (y["paytm"], y["other_upi"], y["card"], y["cash"]) if v))
        now = inr(mm["bank_balance"] + mm["cash_in_hand"])
        g = _gap(f)
        u = tools.get_udhaar(M)
        ut = inr(u["open_total"])
        ue = ((f" Customers owe you {ut}.", f" ग्राहकों पर आपका {ut} उधार बाकी है।", f" ग्राहकांकडे तुमचे {ut} उधार बाकी आहे.")
              if u["open_count"] else ("", "", ""))
        act = ((" Press the red button to see Munimji's plan.", " मुनीमजी का उपाय देखने के लिए लाल बटन दबाइए।",
                " मुनीमजीचा उपाय पाहण्यासाठी लाल बटण दाबा.") if sf else ("", "", ""))
        return _speak(lang,
            f"{fe} ji, yesterday's sales were {tot}. You have {now} right now. {g[0]}{ue[0]}{act[0]}",
            f"{first} जी, कल की बिक्री {tot} रही। अभी आपके पास {now} हैं। {g[1]}{ue[1]}{act[1]}",
            f"{first}जी, काल विक्री {tot} झाली. आत्ता तुमच्याकडे {now} आहेत. {g[2]}{ue[2]}{act[2]}")

    if screen == "day" and day:
        d = next((x for x in f["days"] if x["date"] == day), None)
        if d:
            v, s = d["balance_p50"], inr(d["inflow_p50"])
            bigs = [o for o in d["outflow_items"] if o["kind"] not in ROUTINE]
            pays = {L: ", ".join(f"{_label(o['label'], L)} {inr(o['amount'])}" for o in bigs) for L in ("en", "hi", "mr")}
            st =((f"you may be {inr(-v)} short", f"लगभग {inr(-v)} कम पड़ सकते हैं", f"सुमारे {inr(-v)} कमी पडू शकतात") if v < 0 else
                  (f"you should have about {inr(v)}", f"आपके पास लगभग {inr(v)} रहेंगे", f"तुमच्याकडे सुमारे {inr(v)} राहतील"))
            pe = ((f" Big payments that day: {pays['en']}.", f" उस दिन बड़े भुगतान: {pays['hi']}।", f" त्या दिवशी मोठी देणी: {pays['mr']}.") if bigs else
                  (" No big payment that day.", " उस दिन कोई बड़ा भुगतान नहीं है।", " त्या दिवशी मोठे देणे नाही."))
            return _speak(lang,
                f"On {dl(day, 'en')} {st[0]}. Expected sales are {s}.{pe[0]}",
                f"{dl(day, 'hi')} को {st[1]}। उस दिन लगभग {s} की बिक्री की उम्मीद है।{pe[1]}",
                f"{dl(day, 'mr')} रोजी {st[2]}. त्या दिवशी सुमारे {s} विक्री अपेक्षित आहे.{pe[2]}")

    if screen in ("munimji", "day"):
        g = _gap(f)
        legend = (" Green days are safe, yellow is tight, red may run short. Tap any day, then Suniye, to hear it.",
                  " हरा दिन ठीक है, पीला दिन तंग है, लाल दिन पैसे कम पड़ सकते हैं। किसी भी दिन को दबाकर सुनिए।",
                  " हिरवा दिवस ठीक, पिवळा तंग, लाल दिवशी पैसे कमी पडू शकतात. कोणताही दिवस दाबून ऐका.")
        if not sf:
            return _speak(lang, g[0] + legend[0], g[1] + legend[1], g[2] + legend[2])
        drv = [x for x in sf["drivers"] if x["type"] == "outflow" and "restock" not in x["label"].lower()][:2]
        why = {L: ", ".join(f"{_label(x['label'], L)} {inr(x['amount'])}" for x in drv) for L in ("en", "hi", "mr")}
        return _speak(lang,
            f"{g[0]} The main reasons are {why['en']}.{legend[0]} Press Make a plan, and Munimji will show how to fix it: udhaar first, loans last.",
            f"{g[1]} बड़ी वजह: {why['hi']}।{legend[1]} प्लान बनाइए बटन दबाइए, मुनीमजी उपाय बताएगा: पहले उधार, लोन सबसे आख़िर में।",
            f"{g[2]} मुख्य कारण: {why['mr']}.{legend[2]} प्लॅन बनवा बटण दाबा, मुनीमजी उपाय सांगेल: आधी उधार, कर्ज सर्वात शेवटी.")

    if screen == "hisaab":
        ins = insights()
        cur = ins["series"][-period:]
        tot_v = sum(d["total"] for d in cur)
        tot, per = inr(tot_v), inr(tot_v / max(1, len(cur)))
        bi = WD.index(ins["kpis"]["best_weekday"])
        qr_only = not ins["coverage"]["sources"]["aa_bank"]
        only = ((" This is Paytm QR sales only.", " इसमें सिर्फ़ पेटीएम QR की बिक्री है।", " यात फक्त पेटीएम QR ची विक्री आहे.")
                if qr_only else ("", "", ""))
        up = ins["upcoming"]
        big = max(up, key=lambda p: p["amount"]) if up else None
        ut = inr(ins["upcoming_total"])
        pe = ((f" In the next 14 days you have to pay {ut}. The biggest is {big['payee']}, {inr(big['amount'])}, on {dl(big['due_date'], 'en')}.",
               f" अगले 14 दिन में {ut} देने हैं। सबसे बड़ा {big['payee']} का {inr(big['amount'])}, {dl(big['due_date'], 'hi')} को।",
               f" पुढच्या 14 दिवसांत {ut} द्यायचे आहेत. सर्वात मोठे {big['payee']} चे {inr(big['amount'])}, {dl(big['due_date'], 'mr')} रोजी.")
              if big else ("", "", ""))
        return _speak(lang,
            f"In the last {period} days you sold {tot}, about {per} a day.{only[0]} {WD[bi]} is your best day.{pe[0]}",
            f"पिछले {period} दिन में {tot} की बिक्री हुई, रोज़ लगभग {per}।{only[1]} {WD_HI[bi]} आपका सबसे अच्छा दिन है।{pe[1]}",
            f"मागील {period} दिवसांत {tot} विक्री झाली, रोज सुमारे {per}.{only[2]} {WD_MR[bi]} तुमचा सर्वात चांगला दिवस आहे.{pe[2]}")

    if screen == "udhaar":
        u = tools.get_udhaar(M)
        op = [e for e in u["entries"] if e["status"] in ("open", "link_sent")]
        if not op:
            return _speak(lang, "No udhaar is pending. To add your khata, press Scan khata and take a photo of the page.",
                          "अभी कोई उधार बाकी नहीं है। खाता जोड़ने के लिए खाता स्कैन कीजिए और पन्ने की फ़ोटो लीजिए।",
                          "आत्ता कोणतेही उधार बाकी नाही. खाते जोडण्यासाठी खाते स्कॅन करा आणि पानाचा फोटो घ्या.")
        for e in op:
            e["age"] = (config.DEMO_TODAY - date.fromisoformat(e["given_date"])).days
        big, old = max(op, key=lambda e: e["amount"]), max(op, key=lambda e: e["age"])
        bn, on = big.get("customer_local") or big["customer"], old.get("customer_local") or old["customer"]
        tot = inr(u["open_total"])
        if big is old:
            return _speak(lang,
                f"{len(op)} customers owe you {tot} in total. The biggest and oldest is {big['customer']}, {inr(big['amount'])}, pending "
                f"for {big['age']} days. Press Collect with Munimji to send polite Paytm links.",
                f"{len(op)} ग्राहकों पर कुल {tot} उधार बाकी है। सबसे बड़ा और सबसे पुराना {bn} का {inr(big['amount'])} है, {big['age']} दिन "
                "से बाकी। मुनीमजी से वसूली बटन दबाइए, सबको पेटीएम लिंक जाएगा।",
                f"{len(op)} ग्राहकांकडे एकूण {tot} उधार बाकी आहे. सर्वात मोठे आणि सर्वात जुने {bn} यांचे {inr(big['amount'])}, {big['age']} "
                "दिवसांपासून. मुनीमजीकडून वसुली बटण दाबा.")
        return _speak(lang,
            f"{len(op)} customers owe you {tot} in total. The biggest is {big['customer']}, {inr(big['amount'])}. The oldest is "
            f"{old['customer']}, pending for {old['age']} days. Press Collect with Munimji to send polite Paytm links.",
            f"{len(op)} ग्राहकों पर कुल {tot} उधार बाकी है। सबसे बड़ा {bn} का {inr(big['amount'])} है। सबसे पुराना {on} का, "
            f"{old['age']} दिन से बाकी। मुनीमजी से वसूली बटन दबाइए, सबको पेटीएम लिंक जाएगा।",
            f"{len(op)} ग्राहकांकडे एकूण {tot} उधार बाकी आहे. सर्वात मोठे {bn} यांचे {inr(big['amount'])}. सर्वात जुने {on} यांचे, "
            f"{old['age']} दिवसांपासून. मुनीमजीकडून वसुली बटण दाबा.")

    if screen == "salah":
        tips = insights()["suggestions"][:3]
        if not tips:
            return _speak(lang, "No advice right now.", "अभी कोई सलाह नहीं है।", "आत्ता कोणताही सल्ला नाही.")
        num = {"en": ["First", "Second", "Third"], "hi": ["पहली", "दूसरी", "तीसरी"], "mr": ["पहिला", "दुसरा", "तिसरा"]}

        def line(L):
            stop = "।" if L == "hi" else "."
            return " ".join(f"{num[L][i]}: {t['title_l'][L]}{stop} {t['body_l'][L]}" for i, t in enumerate(tips))
        return _speak(lang, "My advice. " + line("en"), "मेरी सलाह। " + line("hi"), "माझा सल्ला. " + line("mr"))

    return _speak(lang, "Munimji is here to help.", "मुनीमजी आपकी मदद के लिए है।", "मुनीमजी तुमच्या मदतीसाठी आहे.")
