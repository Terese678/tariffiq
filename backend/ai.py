# ai.py: the three jobs I give the AI. It picks and explains, it never does math.
import os, re, asyncio
from backboard import BackboardClient
from dotenv import load_dotenv

load_dotenv("backend/.env")  # keys are read from this file on the server
PROVIDER, MODEL = "openai", "gpt-4o"  # same model ORACLE uses
NAME = "tariffiq"
assistant_id = None  # remembered after the first call

# Backboard needs an assistant first: find ours by name, or create it once
async def get_assistant(client):
  global assistant_id
  if not assistant_id:
    found = await client.list_assistants(name=NAME, limit=1)
    if found:
      assistant_id = found[0].assistant_id
    else:
      made = await client.create_assistant(name=NAME, system_prompt="Answer briefly and exactly as asked.")
      assistant_id = made.assistant_id
  return assistant_id

# sends one prompt in a fresh thread and returns the text answer
async def ask_async(prompt):
  async with BackboardClient(api_key=os.environ["BACKBOARD_API_KEY"]) as client:
    thread = await client.create_thread(await get_assistant(client))
    res = await client.add_message(thread_id=thread.thread_id, content=prompt,
                                   llm_provider=PROVIDER, model_name=MODEL, stream=False)
    return res.content.strip()

def ask(prompt):
  return asyncio.run(ask_async(prompt))  # the server functions are plain sync, so run it here

# job 1: the AI guesses which 4-digit headings the product sits under
def guess_headings(product):
  reply = ask(f"Up to two 4-digit US HTS headings for: {product}. Reply with digits only, comma separated.")
  return re.findall(r"\d{4}", reply)[:2]  # keep only 4-digit numbers, two at most

# job 2: the AI picks one line from real codes in my database, or says NONE if nothing fits
def pick_code(product, rows, unit_price):
  lines = "\n".join(f"{code} | {desc[:200]} | {rate}" for code, desc, rate in rows)
  return ask(f"Which line best fits: {product}, priced at ${unit_price:,.2f} each?\n{lines}\n"
             "Some lines depend on the value of each item, so use the price to choose. "
             "Only choose a line if the product really belongs there; if none fits, reply NONE. "
             "Reply with the code only.")
             
# job 3: the AI explains numbers my own code already worked out
def explain(product, country, desc, rate, duty_amount, landed):
  return ask(
    f"A small business is planning to import {product} from {country}, classified as: {desc}. "
    f"Base duty rate {rate}%, duty ${duty_amount:,.2f}, landed cost ${landed:,.2f}. "
    "This is an estimate before buying, not money already paid. "
    "Do not explain how duty is calculated and do not guess which extra tariffs apply. "
    "Write one short plain-English paragraph of advice. Use only these numbers, "
    "and say extra country-specific tariffs may apply.")