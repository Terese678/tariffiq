# ingest.py: downloads the tariff schedule, saves only rows that are new or changed
import sys, sqlite3, hashlib, requests
from codes import normalize_code

URL = "https://hts.usitc.gov/reststop/exportList?from={}&to={}&format=JSON&styles=false"
DB = "backend/tariffs.db"

# saves rows into the database, gives back how many were new or changed
def save(rows, con):
  con.execute("CREATE TABLE IF NOT EXISTS rates (code TEXT PRIMARY KEY, description TEXT, rate TEXT, hash TEXT)")
  before = con.total_changes
  path = []  # the text of the lines above the current one, one per indent level

  for r in rows:
    desc = (r.get("description") or "").strip()
    try:
      level = int(r.get("indent") or 0)
    except ValueError:
      level = 0
    path = path[:level]  # step back up to this line's level
    context = [p for p in path[-2:] if p]  # the two lines directly above it
    path.append(desc)  # headings and no-rate lines count too, they are parents

    code = normalize_code(r.get("htsno") or "")
    rate = r.get("general") or ""
    if not code or not rate:
      continue  # headings have no rate, skip saving them
    code = code[:8]  # lookups use 8 digits
    # "Other" alone means nothing, so add what it sits under: "Other (Handbags; Trunks...)"
    full = f"{desc} ({'; '.join(reversed(context))})" if context else desc
    fingerprint = hashlib.sha256(f"{full}|{rate}".encode()).hexdigest()
    # new row: insert. old row: update only if the fingerprint changed
    con.execute(
      "INSERT INTO rates VALUES (?, ?, ?, ?) ON CONFLICT(code) DO UPDATE SET "
      "description = excluded.description, rate = excluded.rate, hash = excluded.hash "
      "WHERE rates.hash != excluded.hash",
      (code, full, rate, fingerprint))

  con.commit()
  return con.total_changes - before

def ingest(start="0101", end="9999.99.99.99"):
  rows = requests.get(URL.format(start, end), timeout=120).json()
  con = sqlite3.connect(DB)
  changed = save(rows, con)
  total = con.execute("SELECT COUNT(*) FROM rates").fetchone()[0]
  print(f"downloaded {len(rows)} lines, {changed} new or changed, {total} saved")

if __name__ == "__main__":
  ingest(*sys.argv[1:3])  # optional start and end codes