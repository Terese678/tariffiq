# server.py: the API the React app calls.
# AI narrows the choices, the database gives the rate, plain code does the math.
import os, sqlite3, datetime, logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from ai import guess_headings, pick_code, explain
from codes import normalize_code
from duty import duty
from rates import parse_rate

DB = "backend/tariffs.db"
# websites allowed to call this server, separated by commas
SITES = os.environ.get("ALLOWED_ORIGIN", "http://localhost:5173").split(",")

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=SITES,
                   allow_methods=["*"], allow_headers=["*"])

class Shipment(BaseModel):  # the four fields the form sends
  product: str
  originCountry: str
  quantity: float = Field(gt=0)
  unitPrice: float = Field(gt=0)

# daily safety limits, so nobody can drain the shared Backboard credit
DAILY_TOTAL = 100        # analyses per day across everyone (about $0.28 at most)
DAILY_PER_VISITOR = 10   # analyses per day for one visitor
usage = {"day": "", "total": 0, "by_ip": {}}  # lives in memory, resets on restart

def check_limit(request: Request):
  today = datetime.date.today().isoformat()
  if usage["day"] != today:  # new day, start the counts again
    usage.update(day=today, total=0, by_ip={})
  # behind Render's proxy, the real visitor address arrives in this header
  ip = request.headers.get("x-forwarded-for") or (request.client.host if request.client else "unknown")
  ip = ip.split(",")[0].strip()
  if usage["total"] >= DAILY_TOTAL or usage["by_ip"].get(ip, 0) >= DAILY_PER_VISITOR:
    raise HTTPException(429, "Daily limit reached. Please try again tomorrow.")
  usage["total"] += 1
  usage["by_ip"][ip] = usage["by_ip"].get(ip, 0) + 1

# runs one AI call; if the AI service fails, the visitor gets a clear message
def safe(fn, *args):
  try:
    return fn(*args)
  except Exception:
    logging.exception("AI call failed")  # the real error goes to the server log
    raise HTTPException(503, "The AI service is temporarily unavailable. Please try again later.")

@app.post("/analyze")
def analyze(s: Shipment, request: Request):
  check_limit(request)  # refuse before spending any AI credit

  # step 1: get the real tariff lines under the headings the AI guessed
  heads = safe(guess_headings, s.product)
  con = sqlite3.connect(DB)
  marks = ",".join("?" * len(heads))
  rows = con.execute(f"SELECT code, description, rate FROM rates WHERE substr(code, 1, 4) IN ({marks})", heads).fetchall()
  if not rows:
    raise HTTPException(422, "No matching tariff lines loaded for this product")

  # step 2: the AI picks one line, and it must be a real one from the list
  code = normalize_code(safe(pick_code, s.product, rows, s.unitPrice))
  match = next((r for r in rows if r[0] == code), None)
  rate = parse_rate(match[2]) if match else None
  if rate is None:
    raise HTTPException(422, "No simple percentage rate found for this product")

  # step 3: plain code does the math
  duty_amount, landed = duty(s.quantity, s.unitPrice, rate)
  return {
    "tariffRate": f"{rate}%",
    "dutyAmount": duty_amount,
    "landedCost": landed,
    "marginImpact": f"Matched line {code}: {match[1][:300]}. Base duty adds ${duty_amount:,.2f} to a ${s.quantity * s.unitPrice:,.2f} shipment. Extra tariffs on {s.originCountry} are not included.",
    "alternatives": [],  # needs country-by-country data, not built yet
    "advice": safe(explain, s.product, s.originCountry, match[1][:150], rate, duty_amount, landed),
  }