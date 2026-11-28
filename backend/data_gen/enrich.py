"""Make the background portfolio look like a real merchant book.

The simulator names background shops "Kirana Shop 12" and only the 6 demo merchants carry a loan record,
although ~35% are flagged has_loan (and their flows already contain missed-EDI days). This step:
  1. gives every background merchant a realistic Mumbai shop name and owner (deterministic per merchant_id),
  2. creates the loan record for every has_loan merchant (principal sized to its own sales, tenure,
     outstanding by elapsed days, DPD from its missed EDIs).
Idempotent: run again and you get the same names/loans.

    python -m data_gen.enrich
"""
from __future__ import annotations

import hashlib
import random
from datetime import timedelta

from app import config, db

# (first names, surnames, shop-name prefixes) per community, so names pair the way they do in a real Mumbai book.
COMMUNITIES = [
    (["Ganesh", "Santosh", "Sachin", "Tushar", "Nitin", "Pravin", "Sanjay", "Vijay", "Anil", "Savita", "Vaishali", "Jyoti"],
     ["Patil", "Pawar", "Jadhav", "Shinde", "More", "Gaikwad", "Kadam", "Deshmukh", "Chavan", "Sawant", "Naik", "Kulkarni"],
     ["Shree Ganesh", "Jai Bhavani", "Om Sai", "Siddhivinayak", "Mahalaxmi", "Shree Datta", "Jai Malhar"], 30),
    (["Ramesh", "Rakesh", "Manoj", "Ajay", "Mukesh", "Dinesh", "Amit", "Vikas", "Deepak", "Pooja", "Anita", "Sunita"],
     ["Gupta", "Sharma", "Yadav", "Singh", "Mishra", "Tiwari", "Pandey", "Chauhan", "Verma"],
     ["Shree Ram", "Jai Mata Di", "Shree Krishna", "Shiv Shakti", "Jai Ambe", "Shree Balaji"], 25),
    (["Bharat", "Jitendra", "Kishore", "Harish", "Mahesh", "Paresh", "Hitesh", "Meena", "Rekha", "Kavita"],
     ["Shah", "Mehta", "Patel", "Desai", "Thakkar", "Jain", "Agarwal", "Rathod", "Parekh"],
     ["Shree Ambica", "Jalaram", "Shree Mahavir", "Navkar", "Shree Shakti", "Shree Krishna"], 18),
    (["Suresh", "Prakash", "Mohan", "Ravi", "Venkatesh", "Lata", "Asha", "Priya"],
     ["Shetty", "Nair", "Menon", "Iyer", "Pillai", "Rao", "Hegde"],
     ["Udupi", "Sri Lakshmi", "Sri Venkateshwara", "Annapoorna", "Sri Murugan"], 9),
    (["Imran", "Salim", "Aslam", "Javed", "Farhan", "Rizwan", "Yusuf", "Anwar", "Shabana", "Nasreen", "Rukhsar"],
     ["Shaikh", "Khan", "Ansari", "Qureshi", "Siddiqui", "Sayyed", "Momin"],
     ["Al-Noor", "Madina", "Bismillah", "Rehmat", "New Taj", "Noorani"], 13),
    (["Joseph", "Thomas", "Francis", "Anthony", "Maria", "Agnes"],
     ["D'Souza", "Fernandes", "Pereira", "Rodrigues", "D'Mello"],
     ["St. Anthony's", "Holy Cross", "Sea View", "Mount Mary"], 3),
    (["Gurpreet", "Harpreet", "Manpreet", "Jaspal", "Simran"],
     ["Gill", "Bhatia", "Sethi", "Arora", "Kohli"],
     ["Waheguru", "Khalsa", "Punjab", "Sat Kartar"], 2),
]
NAMES = {
    "kirana": ["{brand} General Stores", "{brand} Provision Stores", "{last} Kirana Stores", "New {area} Provision Stores",
               "{first} Super Mart", "{brand} Kirana & General", "{first} Traders", "{last} Grocery Centre", "{brand} Super Market"],
    "food": ["{brand} Vada Pav Centre", "{first} Snacks Corner", "{area} Misal House", "{brand} Chinese Corner",
             "{first}'s Tiffin Services", "Hotel {brand}", "{last} Pav Bhaji Centre", "{brand} Bhojnalaya", "{first} Juice Centre"],
    "pharmacy": ["{brand} Medical", "{last} Chemists", "New {area} Medical & General", "{first} Pharmacy", "Lifeline Medicals {area}",
                 "{brand} Medical Stores"],
    "mobile": ["{first} Mobile Point", "{area} Mobile Gallery", "{last} Telecom", "{brand} Mobile & Recharge", "Smart Mobile {area}",
               "{first} Communication"],
    "salon": ["{first}'s Unisex Salon", "Looks {area}", "{brand} Hair Art", "Style Zone {area}", "{first} Beauty Parlour"],
    "apparel": ["{brand} Garments", "{last} Cloth Stores", "{first} Collection", "Fashion Point {area}", "{brand} Saree Centre",
                "{last} Readymade"],
    "hardware": ["{brand} Hardware", "{last} Hardware & Paints", "{first} Electricals", "{area} Sanitary & Hardware",
                 "{brand} Plywood & Glass"],
    "bakery": ["{brand} Bakery", "{area} Bake House", "{last} Bakers", "New {first} Bakery", "Fresh Bake {area}"],
    "tailor": ["{first} Tailors", "{last} Ladies Tailor", "{brand} Fashion Tailors", "Perfect Fit {area}", "{first} Dress Makers"],
}
LENDERS = ["Western India Bank", "Sahyadri Finance", "Konkan Capital"]


def _rng(mid: str) -> random.Random:
    return random.Random(int(hashlib.md5(mid.encode()).hexdigest()[:12], 16))


def name_for(mid: str, category: str, area: str, attempt: int = 0) -> tuple[str, str]:
    r = _rng(mid)
    first_names, last_names, brands, _w = r.choices(COMMUNITIES, weights=[c[3] for c in COMMUNITIES])[0]
    first, last = r.choice(first_names), r.choice(last_names)
    tpls = NAMES.get(category, NAMES["kirana"])
    tpl = tpls[(r.randrange(len(tpls)) + attempt) % len(tpls)]
    brand = brands[(r.randrange(len(brands)) + attempt) % len(brands)]
    shop = tpl.format(first=first, last=last, brand=brand, area=area.split()[0])
    return shop, f"{first} {last}"


def run() -> dict:
    today = config.DEMO_TODAY
    ms = db.q("SELECT merchant_id, category, area, has_loan FROM merchants WHERE is_demo=0 ORDER BY merchant_id")
    seen_demo = {r["shop_name"] for r in db.q("SELECT shop_name FROM merchants WHERE is_demo=1")}
    seen: set[str] = set(seen_demo)
    with db.conn() as c:
        for m in ms:
            for attempt in range(12):            # names are unique across the book, like real registrations
                shop, owner = name_for(m["merchant_id"], m["category"], m["area"], attempt)
                if shop not in seen:
                    break
            else:
                shop = f"{shop}, {m['area']}"
            seen.add(shop)
            c.execute("UPDATE merchants SET shop_name=%s, owner=%s WHERE merchant_id=%s", (shop, owner, m["merchant_id"]))

    stats = {d["merchant_id"]: d for d in db.q(
        "SELECT merchant_id, avg(total_amt) AS avg_sales, "
        "sum(CASE WHEN edi_failed=1 AND date > %s THEN 1 ELSE 0 END) AS missed_30 "
        "FROM daily_flows WHERE date > %s GROUP BY merchant_id", (today - timedelta(days=30), today - timedelta(days=90)))}
    made = 0
    with db.conn() as c:
        c.execute("DELETE FROM loans WHERE loan_id LIKE 'L_M1%%'")
        for m in ms:
            if not m["has_loan"]:
                continue
            r, s = _rng(m["merchant_id"] + "loan"), stats.get(m["merchant_id"], {})
            avg = float(s.get("avg_sales") or 8000)
            principal = max(25000, min(500000, round(avg * r.uniform(12, 30) / 5000) * 5000))
            tenure = r.choice([180, 270, 365])
            elapsed = r.randint(20, tenure - 15)
            repay_total = principal * (1 + 0.195 * tenure / 365)
            edi = round(repay_total / tenure, -1)
            outstanding = round(max(0, repay_total - edi * elapsed), -2)
            missed = int(s.get("missed_30") or 0)
            status = "overdue" if missed >= 3 else "active"
            c.execute("INSERT INTO loans(loan_id, merchant_id, lender, principal, outstanding, daily_edi, start_date, status, kind) "
                      "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'existing')",
                      (f"L_{m['merchant_id']}", m["merchant_id"], r.choice(LENDERS), principal, outstanding, edi,
                       today - timedelta(days=elapsed), status))
            made += 1
    return {"renamed": len(ms), "loans_created": made}


if __name__ == "__main__":
    print(run())
