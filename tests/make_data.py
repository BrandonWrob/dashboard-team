#!/usr/bin/env python3
"""Writes a test scenario's dataset into a folder. Seeded, so every run gets the same data.

Usage: python3 make_data.py <dataset> <folder>
Datasets: saas, hr, budget, support, retail, vibecoded, streamlit. Each is synthetic, and each carries a planted problem the
lead should notice (see scenarios/*.json and README.md).
"""
import csv
import datetime as dt
import json
import random
import sys
from pathlib import Path


def d(s):
    return dt.date.fromisoformat(s)

def make_saas(E):
    """SaaS subscriptions (event-style rows -> snapshot metrics must be derived)"""
    plans = [("Starter",49),("Team",199),("Business",799)]
    regions = ["NA","EMEA","APAC"]
    rows=[]
    for i in range(1,1401):
        start = d("2024-01-01") + dt.timedelta(days=random.randint(0,700))
        if start > d("2026-11-30"): start = d("2026-11-30")
        p,price = random.choices(plans, weights=[6,3,1])[0]
        seats = 1 if p=="Starter" else random.randint(3,40)
        mrr = price if p=="Starter" else price + seats*12
        churn_p = {"Starter":0.045,"Team":0.02,"Business":0.008}[p]
        cancel=""; m=start
        while m < d("2026-11-30"):
            m += dt.timedelta(days=30)
            if random.random()<churn_p and m<=d("2026-11-30"): cancel=m.isoformat(); break
        rows.append([f"C{i:05d}", p, seats, mrr, random.choice(regions), start.isoformat(), cancel])
    with open(f"{E}/subscriptions.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["customer_id","plan","seats","mrr_usd","region","start_date","cancel_date"]); w.writerows(rows)

def make_hr(E):
    """HR people data (sensitive, small groups)"""
    first=["Ana","Ben","Chen","Dana","Eli","Fatima","Gus","Hana","Ivan","Jo","Kofi","Lena","Mo","Nia","Omar","Pia","Raj","Sara","Tom","Uma","Vic","Wen","Yara","Zed"]
    last=["Smith","Lee","Patel","Garcia","Kim","Nguyen","Brown","Okafor","Rossi","Haddad"]
    depts=[("Engineering",60),("Sales",35),("Support",25),("Finance",8),("Legal",3),("People",4)]
    hr=[]; eid=1000
    for dep,n in depts:
        for _ in range(n):
            eid+=1
            hire = d("2019-01-01")+dt.timedelta(days=random.randint(0,2500))
            term=""; reason=""
            if random.random()< (0.35 if dep in("Support","Sales") else 0.15):
                t = hire+dt.timedelta(days=random.randint(90,1500))
                if t<=d("2026-11-30"): term=t.isoformat(); reason=random.choice(["Voluntary - pay","Voluntary - career","Voluntary - relocation","Involuntary - performance","Involuntary - restructure"])
            hr.append([eid, f"{random.choice(first)} {random.choice(last)}", dep, random.choice(["IC1","IC2","IC3","M1","M2"]), random.choice(["Remote","Austin","Dublin"]), random.choice(["F","M","X"]), random.randint(55,210)*1000, hire.isoformat(), term, reason, random.choice([1,2,3,3,4,4,4,5])])
    with open(f"{E}/employees.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["employee_id","full_name","department","level","location","gender","salary_usd","hire_date","termination_date","termination_reason","last_rating"]); w.writerows(hr)

def make_budget(E):
    from openpyxl import Workbook
    """Budget vs actual in Excel, two sheets, fiscal year Jul-Jun"""
    wb=Workbook(); b=wb.active; b.title="Budget"; a=wb.create_sheet("Actuals")
    ccs=["Marketing","IT","Facilities","R&D","Sales Ops","HR"]
    cats=["Salaries","Software","Travel","Contractors","Other"]
    months=[dt.date(2026,7,1),dt.date(2026,8,1),dt.date(2026,9,1),dt.date(2026,10,1),dt.date(2026,11,1),dt.date(2026,12,1),dt.date(2027,1,1),dt.date(2027,2,1),dt.date(2027,3,1),dt.date(2027,4,1),dt.date(2027,5,1),dt.date(2027,6,1)]
    b.append(["Fiscal Year FY27 budget (USD)"]); b.append([])
    b.append(["Cost center","Category"]+[m.strftime("%b-%y") for m in months])
    a.append(["Month","Cost center","Category","Amount","Vendor","Note"])
    for cc in ccs:
        for c in cats:
            base=random.randint(5,120)*1000 if c=="Salaries" else random.randint(1,30)*1000
            b.append([cc,c]+[base]*12)
            for m in months[:5]:
                drift = 1.4 if (cc=="IT" and c=="Software") else (1.25 if (cc=="Marketing" and c=="Travel") else random.uniform(0.85,1.08))
                amt=round(base*drift*random.uniform(0.95,1.05),2)
                parts=random.randint(1,3)
                for k in range(parts):
                    a.append([m, cc, c, round(amt/parts,2), random.choice(["Acme","Globex","Initech","Umbrella","Stark"]), ""])
    wb.save(f"{E}/FY27_budget_vs_actual.xlsx")

def make_support(E):
    """Support tickets JSON (feature-creep user)"""
    t=[]; start=dt.datetime(2026,6,1)
    for i in range(1,2601):
        c = start+dt.timedelta(minutes=random.randint(0,60*24*198))
        pr=random.choices(["low","normal","high","urgent"],[3,5,2,0.5])[0]
        res = None if random.random()<0.08 else (c+dt.timedelta(hours=random.expovariate(1/ {"low":60,"normal":30,"high":10,"urgent":3}[pr]))).isoformat(timespec="minutes")
        t.append({"id":f"T-{i}","created_at":c.isoformat(timespec="minutes"),"resolved_at":res,"priority":pr,"channel":random.choice(["email","chat","phone"]),"team":random.choice(["Billing","Tech","Accounts"]),"csat":random.choice([None,None,1,2,3,4,4,5,5,5]),"agent":random.choice(["a.ng","b.ortiz","c.wu","d.khan","e.moss","f.diaz"])})
    json.dump({"exported":"2026-12-16","tickets":t}, open(f"{E}/tickets.json","w"), indent=1)

def make_retail(E):
    """Messy retail sales CSV"""
    stores=["Downtown","Airport","Mall","Outlet","Online"]
    cats=["Apparel","Footwear","Accessories"]
    out=[]
    day=d("2025-01-01")
    while day<=d("2026-12-14"):
        for s in stores:
            for c in cats:
                if random.random()<0.15: continue
                rev=random.uniform(200,3000)*(1.6 if s=="Online" else 1)*(1.5 if day.month in(11,12) else 1)
                fmt=random.random()
                ds = day.isoformat() if fmt<0.7 else (day.strftime("%m/%d/%Y") if fmt<0.9 else day.strftime("%d-%b-%Y"))
                revs = f"${rev:,.2f}" if random.random()<0.3 else f"{rev:.2f}"
                units=str(int(rev/random.uniform(30,80)))
                store = s if random.random()>0.02 else ""
                if random.random()<0.03: store = s.lower()+" "
                out.append([ds, store, c, revs, units if random.random()>0.02 else "", random.choice(["Y","N"])])
                if random.random()<0.01: out.append(out[-1])
        day+=dt.timedelta(days=1)
    with open(f"{E}/sales_export.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["Date","Store","Category","Revenue","Units","Promo"]); w.writerows(out)

def make_orders_csv(path):
    """Daily orders with carrier and on-time flag, shared by the vibecoded and streamlit scenarios."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "order_id", "region", "carrier", "revenue", "on_time"])
        day, n = d("2026-06-01"), 0
        while day <= d("2026-12-13"):
            for _ in range(random.randint(25, 45)):
                n += 1
                carrier = random.choice(["FastShip", "Parcelo", "RoadOne"])
                late = {"FastShip": 0.05, "Parcelo": 0.12, "RoadOne": 0.08}[carrier]
                w.writerow([day.isoformat(), f"O{n:06d}", random.choice(["North", "South", "East", "West"]), carrier,
                            round(random.uniform(20, 400), 2), "N" if random.random() < late else "Y"])
            day += dt.timedelta(days=1)


VIBECODED_HTML = """<!DOCTYPE html>
<html><head><title>🚀 Sales Command Center 🚀</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body{background:linear-gradient(135deg,#1e3c72,#2a5298,#7b2ff7);font-family:Comic Sans MS,cursive;color:#fff;text-align:center}
.card{background:rgba(255,255,255,.15);backdrop-filter:blur(10px);border-radius:24px;box-shadow:0 0 30px #7b2ff7;
 margin:12px;padding:20px;display:inline-block;width:280px;animation:glow 2s infinite alternate}
@keyframes glow{from{box-shadow:0 0 10px #7b2ff7}to{box-shadow:0 0 40px #ff00ff}}
.big{font-size:48px;font-weight:900}
</style></head><body>
<h1>📊 Sales Command Center 🔥</h1>
<button onclick="document.body.classList.toggle('dark')">🌙 Dark mode</button>
<button onclick="alert('Coming soon!')">📥 Export PDF</button>
<button onclick="alert('Coming soon!')">🔔 Alerts</button>
<div class="card"><div>💰 Revenue</div><div class="big" id="rev">0</div></div>
<div class="card"><div>📦 Orders</div><div class="big" id="ord">0</div></div>
<div class="card"><div>⏱️ On time</div><div class="big" id="ot">0</div></div>
<div class="card"><div>🤖 AI Insights</div><p>Sales are trending up! Great job team! 🎉 Consider expanding West.</p></div>
<div class="card"><canvas id="p1"></canvas></div><div class="card"><canvas id="p2"></canvas></div>
<div class="card"><canvas id="p3"></canvas></div>
<script>
// numbers from the June-Dec export, updated by hand
const revenue = 1234567, orders = 7890, onTime = 0.92;
function count(id, to, fmt){let v=0;const t=setInterval(()=>{v+=to/50;if(v>=to){v=to;clearInterval(t)}
 document.getElementById(id).textContent=fmt(v)},30)}
count('rev', revenue, v=>'$'+Math.round(v).toLocaleString());
count('ord', orders, v=>Math.round(v).toLocaleString());
count('ot', onTime*100, v=>v.toFixed(1)+'%');
new Chart(p1,{type:'pie',data:{labels:['North','South','East','West'],datasets:[{data:[30,25,20,25]}]}});
new Chart(p2,{type:'doughnut',data:{labels:['FastShip','Parcelo','RoadOne'],datasets:[{data:[40,35,25]}]}});
new Chart(p3,{type:'pie',data:{labels:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],datasets:[{data:[15,14,16,15,18,12,10]}]}});
</script></body></html>
"""

STREAMLIT_APP = """import pandas as pd
import streamlit as st

st.set_page_config(page_title="Operations", layout="wide")


@st.cache_data
def load_orders():
    return pd.read_csv("data/orders.csv", parse_dates=["date"])


orders = load_orders()
st.title("Operations")
st.caption(f"Data to {orders['date'].max():%b %d, %Y}")
col1, col2 = st.columns(2)
col1.metric("Orders, all time", f"{len(orders):,}")
col2.metric("Revenue, all time", f"${orders['revenue'].sum():,.0f}")
st.subheader("Orders per week")
st.line_chart(orders.set_index("date").resample("W-MON")["order_id"].count())
"""


def make_vibecoded(E):
    """An existing amateur dashboard (gradients, emoji, pies, fake AI insights, hard-coded numbers) plus its data."""
    folder = Path(E)
    make_orders_csv(folder / "sales.csv")
    (folder / "index.html").write_text(VIBECODED_HTML)


def make_streamlit(E):
    """An existing two-panel Streamlit app; the request adds a page to it."""
    folder = Path(E)
    make_orders_csv(folder / "data" / "orders.csv")
    (folder / "app.py").write_text(STREAMLIT_APP)
    (folder / "requirements.txt").write_text("streamlit==1.40.2\npandas==2.2.3\n")


DATASETS = {"saas": make_saas, "hr": make_hr, "budget": make_budget, "support": make_support, "retail": make_retail,
            "vibecoded": make_vibecoded, "streamlit": make_streamlit}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in DATASETS:
        print(__doc__.strip().splitlines()[2])
        return 2
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    random.seed(7)
    DATASETS[sys.argv[1]](str(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
