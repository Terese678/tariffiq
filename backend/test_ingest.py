import sqlite3
from ingest import save

# three fake lines shaped like the real download
rows = [
  {"htsno": "6912.00.44.00", "description": "Mugs and other steins", "general": "10%"},
  {"htsno": "6912.00", "description": "A heading with no rate", "general": ""},
  {"htsno": "6109.10.00", "description": "Of cotton", "general": "16.5%"},
]
con = sqlite3.connect(":memory:")  # a throwaway database, nothing saved to disk

assert save(rows, con) == 2   # the heading has no rate, so only 2 get saved
assert save(rows, con) == 0   # same data again, nothing to do
rows[0]["general"] = "12%"
assert save(rows, con) == 1   # one rate changed, so one row updates
assert con.execute("SELECT rate FROM rates WHERE code = '69120044'").fetchone()[0] == "12%"

# a line gets its parents' text, so lines with the same wording can be told apart
nested = [
  {"htsno": "4202", "indent": "0", "description": "Trunks and bags", "general": ""},
  {"htsno": "4202.2", "indent": "1", "description": "Handbags", "general": ""},
  {"htsno": "4202.21.00", "indent": "2", "description": "Of leather", "general": "17.6%"},
  {"htsno": "4202.3", "indent": "1", "description": "Articles carried in the pocket", "general": ""},
  {"htsno": "4202.31.00", "indent": "2", "description": "Of leather", "general": "8%"},
]
con2 = sqlite3.connect(":memory:")
save(nested, con2)
bag = con2.execute("SELECT description FROM rates WHERE code = '42022100'").fetchone()[0]
pocket = con2.execute("SELECT description FROM rates WHERE code = '42023100'").fetchone()[0]
assert "Handbags" in bag
assert "pocket" in pocket

print("all ingest tests passed")
