"""Munimji's suggestions ("Salah") in English, Hindi and Marathi.

Ranked, deterministic tips. Each one carries the reason (built from the merchant's own data and the forecast)
and exactly one in-app action. No LLM writes these and no number is invented.
"""
from __future__ import annotations

from datetime import date

from .util import inr

WD = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WD_HI = ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
WD_MR = ["सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"]
WDL = {"en": WD, "hi": WD_HI, "mr": WD_MR}
MON = {"hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
       "mr": ["जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर"]}


def dl(iso: str, lang: str, weekday: bool = True) -> str:
    """'Thu 3 Dec' / 'गुरुवार 3 दिसंबर' / 'गुरुवार 3 डिसेंबर'"""
    d = date.fromisoformat(iso)
    if lang == "en":
        return f"{WD[d.weekday()][:3] + ' ' if weekday else ''}{d.day} {d.strftime('%b')}"
    return f"{WDL[lang][d.weekday()] + ' ' if weekday else ''}{d.day} {MON[lang][d.month - 1]}"


def T(en: str, hi: str, mr: str) -> dict:
    return {"en": en, "hi": hi, "mr": mr}


def _tip(id_, tone, icon, title: dict, body: dict, route: str) -> dict:
    # title / title_hi / body kept for older clients; title_l / body_l carry all three languages
    return {"id": id_, "tone": tone, "icon": icon, "title": title["en"], "title_hi": title["hi"], "body": body["en"],
            "title_l": title, "body_l": body, "cta": {"label": "", "route": route}}


def suggestions(f, cov, open_u, upcoming, wd_avg, best, sal_lift, mix) -> list[dict]:
    out = []
    sf = f["shortfall"]
    if sf:
        wd = date.fromisoformat(sf["date"]).weekday()
        g, pr = inr(sf["gap_p50"]), round(sf["probability"] * 100)
        out.append(_tip("gap", "danger", "warning",
            T(f"{WD[wd]} may be {g} short", f"{WD_HI[wd]} को ~{g} कम पड़ेंगे", f"{WD_MR[wd]}ला ~{g} कमी पडेल"),
            T(f"{pr}% chance on {dl(sf['date'], 'en')}. Munimji has a plan: udhaar first, loans last.",
              f"{dl(sf['date'], 'hi')} को ऐसा होने की {pr}% संभावना है। मुनीमजी के पास उपाय तैयार है: पहले उधार, लोन सबसे आख़िर में।",
              f"{dl(sf['date'], 'mr')} रोजी असे होण्याची {pr}% शक्यता आहे. मुनीमजीकडे उपाय तयार आहे: आधी उधार, कर्ज सर्वात शेवटी."),
            "/munimji"))
    if open_u:
        old = max(open_u, key=lambda e: (e["age_days"], e["amount"]))
        tot, n, nm, a, d = inr(sum(e["amount"] for e in open_u)), len(open_u), old["customer"], inr(old["amount"]), old["age_days"]
        nl = old.get("customer_local") or nm
        out.append(_tip("udhaar", "warn", "people",
            T(f"Collect {tot} of udhaar", f"{tot} उधार वसूलिए", f"{tot} उधार वसूल करा"),
            T(f"{n} customers owe you. {nm}'s {a} is {d} days old. Munimji can send each a polite Paytm link.",
              f"{n} ग्राहकों पर उधार बाकी है। {nl} का {a} {d} दिन से बाकी है। मुनीमजी सबको पेटीएम लिंक भेज सकता है।",
              f"{n} ग्राहकांकडे उधार बाकी आहे. {nl} यांचे {a} {d} दिवसांपासून बाकी आहे. मुनीमजी सर्वांना पेटीएम लिंक पाठवू शकतो."),
            "/munimji"))
    if sf:
        # Will udhaar + splitting a flexible bill be enough? If not, say early that a small loan may be needed.
        gday = sf["date"]
        ud_exp = 0.6 * sum(e["amount"] for e in open_u)
        flex = [p for p in upcoming if p.get("flexible") and p["due_date"] <= gday]
        split = 0.5 * max((p["amount"] for p in flex), default=0)
        need = sf["gap_p80"] - ud_exp - split
        if need > 1000:
            n, g = inr(round(need, -3)), inr(sf["gap_p80"])
            out.append(_tip("loan", "warn", "card",
                T(f"A short loan may be needed by {dl(gday, 'en')}", f"{dl(gday, 'hi')} तक छोटा लोन लग सकता है",
                  f"{dl(gday, 'mr')} पर्यंत छोटे कर्जाची गरज पडू शकते"),
                T(f"In a bad week the gap is {g}. Udhaar and splitting bills cover part of it; about {n} more may be needed. "
                  "Munimji shows a loan only if repayments stay affordable.",
                  f"बुरे हफ़्ते में कमी {g} तक जा सकती है। उधार और बिल बाँटने से कुछ हिस्सा पूरा होगा; लगभग {n} और लग सकते हैं। "
                  "मुनीमजी लोन तभी दिखाएगा जब किस्त आराम से भरी जा सके।",
                  f"वाईट आठवड्यात कमी {g} पर्यंत जाऊ शकते. उधार आणि बिल विभागल्याने काही भाग भरेल; सुमारे {n} अजून लागू शकतात. "
                  "हप्ता परवडणारा असेल तरच मुनीमजी कर्ज दाखवेल."),
                "/munimji"))
    big = max(upcoming, key=lambda p: p["amount"]) if upcoming else None
    if big:
        a, py, n, tot = inr(big["amount"]), big["payee"], len(upcoming), inr(sum(p["amount"] for p in upcoming))
        out.append(_tip("payable", "info", "calendar",
            T(f"Keep {a} ready for {py}", f"{py} के लिए {a} तैयार रखिए", f"{py} साठी {a} तयार ठेवा"),
            T(f"Due {dl(big['due_date'], 'en')}. {n} payments ({tot}) are due in the next 14 days.",
              f"{dl(big['due_date'], 'hi')} तक देना है। अगले 14 दिन में {n} भुगतान हैं, कुल {tot}।",
              f"{dl(big['due_date'], 'mr')} पर्यंत द्यायचे आहे. पुढच्या 14 दिवसांत {n} देणी आहेत, एकूण {tot}."),
            "/hisaab"))
    if wd_avg[best]:
        lift = round((wd_avg[best] / (sum(wd_avg) / 7) - 1) * 100)
        pv = (best - 1) % 7
        if lift >= 8:
            a = inr(wd_avg[best])
            out.append(_tip("weekday", "success", "trending-up",
                T(f"{WD[best]} is your best day", f"{WD_HI[best]} आपका सबसे अच्छा दिन है", f"{WD_MR[best]} तुमचा सर्वात चांगला दिवस आहे"),
                T(f"You sell {a} on an average {WD[best]}, {lift}% above your daily average. Restock fast-moving items on {WD[pv]}.",
                  f"{WD_HI[best]} को औसतन {a} की बिक्री होती है, आम दिन से {lift}% ज़्यादा। जल्दी बिकने वाला माल {WD_HI[pv]} को भर लीजिए।",
                  f"{WD_MR[best]}ला सरासरी {a} विक्री होते, नेहमीपेक्षा {lift}% जास्त. पटकन संपणारा माल {WD_MR[pv]}ला भरून ठेवा."),
                "/hisaab"))
    fest = next((d for d in f["days"] if d.get("festival")), None)
    if fest:
        fn = fest["festival"]
        out.append(_tip("festival", "info", "sparkles",
            T(f"{fn} on {dl(fest['date'], 'en')}", f"{dl(fest['date'], 'hi')} को {fn}", f"{dl(fest['date'], 'mr')} रोजी {fn}"),
            T("Munimji has counted the festival in your forecast. Plan extra stock a few days before.",
              "मुनीमजी ने त्योहार को हिसाब में जोड़ लिया है। कुछ दिन पहले ज़्यादा माल रखिए।",
              "मुनीमजीने सण हिशोबात धरला आहे. काही दिवस आधी जास्त माल ठेवा."),
            "/munimji"))
    sal_day = next((d for d in f["days"] if d.get("salary_week")), None)
    if sal_day and sal_lift and sal_lift > 3:
        lf = round(sal_lift)
        out.append(_tip("salary", "success", "wallet",
            T(f"Salary week from {dl(sal_day['date'], 'en')}", f"{dl(sal_day['date'], 'hi')} से तनख़्वाह का हफ़्ता",
              f"{dl(sal_day['date'], 'mr')} पासून पगाराचा आठवडा"),
            T(f"Your sales in salary weeks have been {lf}% higher. A good week to collect udhaar.",
              f"तनख़्वाह वाले हफ़्ते में आपकी बिक्री {lf}% ज़्यादा रही है। उधार वसूलने का अच्छा समय है।",
              f"पगाराच्या आठवड्यात तुमची विक्री {lf}% जास्त असते. उधार वसूल करायला चांगली वेळ."),
            "/munimji"))
    rain = next((d for d in f["days"] if (d.get("rain_mm") or 0) >= 20), None)
    if rain:
        mm = round(rain["rain_mm"])
        out.append(_tip("rain", "info", "rainy",
            T(f"Heavy rain likely on {dl(rain['date'], 'en')}", f"{dl(rain['date'], 'hi')} को तेज़ बारिश", f"{dl(rain['date'], 'mr')} रोजी जोरदार पाऊस"),
            T(f"About {mm} mm forecast for Mumbai. Munimji has already counted slower footfall.",
              f"मुंबई में लगभग {mm} मिमी बारिश का अनुमान। कम ग्राहकों का हिसाब मुनीमजी ने जोड़ लिया है।",
              f"मुंबईत सुमारे {mm} मिमी पावसाचा अंदाज. कमी ग्राहकांचा हिशोब मुनीमजीने धरला आहे."),
            "/munimji"))
    if mix.get("other") and mix["other"] > mix["paytm"]:
        o, pt = inr(mix["other"]), inr(mix["paytm"])
        out.append(_tip("qr", "info", "qr-code",
            T("Most digital sales come through other apps", "ज़्यादातर डिजिटल पेमेंट दूसरे ऐप से", "बहुतेक डिजिटल पेमेंट इतर ॲपमधून"),
            T(f"Last 30 days: {o} via other UPI and card vs {pt} on your Paytm QR. Paytm QR sales build the history used for your Paytm loan offers.",
              f"पिछले 30 दिन: दूसरे UPI और कार्ड से {o}, पेटीएम QR पर {pt}। पेटीएम QR की बिक्री से पेटीएम लोन के ऑफ़र बनते हैं।",
              f"मागील 30 दिवस: इतर UPI आणि कार्डने {o}, पेटीएम QR वर {pt}. पेटीएम QR विक्रीमुळे पेटीएम कर्जाच्या ऑफर मिळतात."),
            "/hisaab"))
    if not cov["sources"]["cash_voice"]:
        c = round(cov["score"] * 100)
        out.append(_tip("cash", "info", "mic",
            T(f"Munimji sees {c}% of your money", f"मुनीमजी आपका {c}% पैसा देख रहा है", f"मुनीमजी तुमचे {c}% पैसे पाहतो"),
            T("Say today's cash in one line, e.g. \"aaj 4200 cash aaya, 1500 doodhwale ko diya\". Forecasts get sharper.",
              "रोज़ शाम एक लाइन में नकद बताइए, जैसे \"आज 4200 कैश आया, 1500 दूधवाले को दिया\"। अनुमान और पक्का होगा।",
              "रोज संध्याकाळी एका वाक्यात रोख सांगा, जसे \"आज 4200 कॅश आले, 1500 दूधवाल्याला दिले\". अंदाज अधिक अचूक होईल."),
            "/bolo"))
    return out
