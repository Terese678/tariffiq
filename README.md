# Tariffiq
 
A tool that helps small business owners estimate US import duty before they order.
 
Live app: [tariffiq-gamma.vercel.app](https://tariffiq-gamma.vercel.app)
 
## What it does
 
Enter a product, the country it comes from, the quantity and the unit price. Tariffiq shows:
 
- The base tariff rate and which tariff line it matched
- The duty amount
- The total landed cost
- A short plain-English note about the estimate
 
This is an estimate only. See [Limits](#limits) below.
 
## How it works
 
The AI never does the math. It only picks and explains. Real data and plain code do the rest.
 
1. **The AI guesses the heading.** It suggests up to two 4-digit US tariff headings for the product.
2. **The database gives the real lines.** The server looks up every tariff line under those headings in a local database of the US tariff schedule. Each line keeps the text of the lines above it, so lines with the same wording (like "Of leather") can be told apart.
3. **The AI picks one line** from that real list, using the product name and the unit price. If nothing fits, it can answer NONE and the server says no rate was found.
4. **Plain code calculates** the duty and landed cost from the rate.
5. **The AI explains** the numbers in one short paragraph.
 
Because the AI must choose from real tariff lines, it cannot invent a code. This is a light form of RAG (retrieval-augmented generation): the retrieval is a normal database query, not a vector search.
 
## Tech
 
- **Frontend:** React and Vite, hosted on Vercel
- **Backend:** Python and FastAPI, hosted on Render
- **Data:** SQLite database built from the US Harmonized Tariff Schedule, downloaded from the US International Trade Commission (hts.usitc.gov)
- **AI:** gpt-4o through [Backboard](https://backboard.io)
 
The AI key lives on the server only. It is never sent to the browser.
 
## Limits
 
- **Base duty only.** Extra country-specific tariffs are not included.
- **The country does not change the rate.** It is only used in the wording of the result.
- **The AI can pick a different line between runs.** For example, ceramic mugs may match a 10% line one time and a 14% line another time. The matched line is shown on screen so you can check it. The math is always right for the line it picked.
- **The AI can occasionally match a product that doesn't really fit.** This is most likely for unusual products. Always check the matched line shown in the result.
- **Only simple percentage rates are used.** Products with rates like cents per kilogram are not supported and show a "No simple percentage rate found" message.
- **Lines that depend on item value use the unit price.** For example, handbags valued over $20 each and handbags valued not over $20 each are separate lines with different rates, so the AI is given the unit price when it chooses.
- **Daily limits.** The server allows 100 analyses a day in total and 10 a day per visitor, to protect the AI credit. The counts live in memory and reset each day and whenever the server restarts.
- **The free server sleeps.** The first request after a quiet period can take up to a minute.
- **Alternative sourcing countries are not built yet.** The result always shows an empty list for this.
- **Always confirm with a licensed customs broker** before you buy. A broker gives the official tariff code and the full duties.
 
## WebMCP integration
 
This app exposes two tools through [WebMCP](https://github.com/webmachinelearning/webmcp), so an AI agent can run a tariff analysis directly on the page.
 
- `analyze_tariff` runs a full analysis for a product, origin country, quantity and unit price.
- `switch_origin_country` re-runs the last analysis with a different origin country, so an agent does not need the product, quantity and price again.
 
Both tools use the same analysis code as the form, so the page updates live while the agent works.
 
**How to test:**
 
1. Open the live app in Google Chrome with `chrome://flags/#enable-webmcp-testing` enabled.
2. Open DevTools, then Application, then WebMCP. Both tools should be listed.
3. Run a tool from the panel and watch the result appear on the page.
 
## Run it on your computer
 
You need Node.js and Python 3.12.
 
**1. Get the code**
 
```bash
git clone https://github.com/Terese678/tariffiq.git
cd tariffiq
```
 
**2. Set up the backend**
 
```bash
pip install -r requirements.txt
python backend/ingest.py
```
 
`ingest.py` downloads the tariff schedule and builds `backend/tariffs.db`. It needs an internet connection.
 
Create a file called `backend/.env` with your Backboard key:
 
```
BACKBOARD_API_KEY=your_key_here
```
 
Never commit this file. It is already listed in `.gitignore`.
 
**3. Start the backend**
 
```bash
python -m uvicorn server:app --app-dir backend --reload
```
 
The server runs at http://localhost:8000. Open http://localhost:8000/docs to try it in the browser.
 
**4. Start the frontend**
 
In a second terminal:
 
```bash
npm install
npm run dev
```
 
The app runs at http://localhost:5173.
 
## Environment variables
 
| Name | Where | What it does |
| --- | --- | --- |
| `BACKBOARD_API_KEY` | Backend (`backend/.env` or Render) | Key for the AI service |
| `ALLOWED_ORIGIN` | Backend (Render) | Website address allowed to call the server. Defaults to `http://localhost:5173` |
| `VITE_API_URL` | Frontend (Vercel) | Address of the backend. Defaults to `http://localhost:8000` |
 
## Tests
 
The tests run offline and use no AI credit. The AI is replaced with a fake one.
 
```bash
python backend/test_codes.py
python backend/test_duty.py
python backend/test_ingest.py
python backend/test_rates.py
python backend/test_server.py
```
 
Each one prints a "passed" line. A red `AI call failed` message in `test_server.py` is expected: one test breaks the AI on purpose to check that visitors see a clear message.
 
The server tests check that:
 
- the duty and landed cost come from my own code, not the AI
- a made-up tariff code from the AI is refused
- the AI answering NONE is refused cleanly
- an AI outage gives a clear "temporarily unavailable" message
- the unit price reaches the AI's choice
- the daily limits work, and each visitor has their own count
 
The ingest tests check that rates are saved once, updated only when they change, and that lines with the same wording get different text from the lines above them.
 
## Deploy
 
- **Backend (Render):** build command `pip install -r requirements.txt && python backend/ingest.py`, start command `python -m uvicorn server:app --app-dir backend --host 0.0.0.0 --port $PORT`. Add `BACKBOARD_API_KEY` and `ALLOWED_ORIGIN` as environment variables. The build downloads the tariff schedule again, so the database is rebuilt on every deploy.
- **Frontend (Vercel):** set `VITE_API_URL` to the Render address.
 
## License
 
MIT. See [LICENSE](./LICENSE).