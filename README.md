# Supplier Rescue AI

When a supplier emails to say a shipment is late, Supplier Rescue AI reads the email,
works out which customer orders are now at risk, compares the backup suppliers on cost
and timing, and recommends the cheapest way to still meet every deadline.

Claude (an AI model from Anthropic) does the reading and writing. Ordinary, tested
Python code does all the maths and makes the choice. A person confirms the details and
approves the plan. Nothing is ever sent automatically.

> Class prototype for MOS 2198A. All suppliers, orders and prices are fictional.

**No API key is needed to try it.** The whole sample scenario runs without one (see
[Try the sample scenario](#try-the-sample-scenario)).

---

## Run it

You need **Python 3.9 or newer** and an internet connection the first time, to
install packages. The first run takes about a minute. After that it starts in a few
seconds.

### Mac

1. **Download the project.** On GitHub, click the green **Code** button →
   **Download ZIP**, then double-click the ZIP to unzip it.
   (Or, if you use git: `git clone https://github.com/jsunil-lol/MOS-2198A-Project.git`)
2. **Open Terminal** (press Cmd+Space, type *Terminal*, press Enter).
3. **Go into the project folder.** Type `cd ` (with a space), drag the unzipped folder
   onto the Terminal window, then press Enter.
4. **Start the app:**
   ```bash
   bash run.sh
   ```
5. Your browser opens at **http://localhost:8501**. If it doesn't, open that address
   yourself.

Python 3 comes with macOS. If Terminal says `python3: command not found`, or offers to
install the "command line developer tools", accept that and run step 4 again.

### Windows

1. **Install Python** (once) from https://www.python.org/downloads/. On the first
   screen of the installer, **tick "Add python.exe to PATH"**.
2. **Download the project.** On GitHub, click the green **Code** button →
   **Download ZIP**. Right-click the ZIP → **Extract All**.
3. **Open the extracted folder** and **double-click `run.bat`**.
   If Windows shows "Windows protected your PC", click **More info → Run anyway**.
4. Your browser opens at **http://localhost:8501**. If it doesn't, open that address
   yourself.

If you'd rather type the commands yourself, open **Command Prompt** in the project
folder and run:

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python -m streamlit run app.py
```

### Stopping the app

Press **Ctrl+C** in the Terminal or Command Prompt window, or just close that window.

---

## Try the sample scenario

The fictional scenario: a manufacturer owes customer order **CO-1001** 100 conveyor
repair kits by Friday, and each kit needs one bearing. They have 40 bearings in stock.
The supplier just emailed to say the 100 bearings on **PO-2841** will arrive on Monday,
not Thursday.

1. Click **Load sample email**.
2. Read the email:
   - **With an API key:** click **Extract delay details**. Claude fills in the four
     fields.
   - **Without an API key:** click **Use saved sample result**. This is Claude's
     recorded answer for the sample email, checked by the same rules as a live answer.
     Or click **Enter details by hand**.
3. Check the four fields (PO-2841, BRG-6204, 100, 2026-11-23), then click
   **Confirm details**.
4. Steps 2–4 appear straight away:

   | Option | Extra cost | CO-1001 (due Fri) | CO-1002 (due Mon) | Every deadline met? |
   |---|---|---|---|---|
   | Wait for original supplier | CAD 0.00 | 60 short | on time | ❌ |
   | ⭐ **Northline Bearings** | **CAD 120.00** | on time | on time | ✅ |
   | Lakeshore Components | CAD 40.00 | 20 short | on time | ❌ |

   **Recommended: Northline Bearings**, the lowest-cost option that meets every
   deadline.
5. **With an API key**, click **Write explanation and draft emails with Claude**.
   Claude explains the choice and drafts emails to the supplier and the customer. Code
   then checks that every number Claude used comes from the calculations.
   **Without a key**, code writes the explanation instead.

## Use Claude live (optional)

1. Get an API key at https://console.anthropic.com.
2. Open the `.env` file in the project folder. It's created on the first run; on a
   Mac it's hidden, so press Cmd+Shift+. in Finder to see it. Paste the key after
   `ANTHROPIC_API_KEY=` and save.
3. Restart the app, then click **Test Claude connection** in the sidebar.

The sidebar shows how many Claude calls the app has made and their estimated cost. A
full run on the default model (`claude-haiku-5-5`) costs well under one US cent. To use
a different model, set `CLAUDE_MODEL` in `.env`.

Never commit or share `.env`. It's already listed in `.gitignore`.

---

## How it works

| Step | What happens | Who does it |
|---|---|---|
| 1. Email received | Read the PO, part, quantity and new date from the email; a person confirms them | Claude, checked by code |
| 2. Impact | Work out which customer orders fall short if we just wait | Code (`impact.py`) |
| 3. Options | Compare each backup supplier on extra cost and units still short | Code (`impact.py`) |
| 4. Recommendation | Pick the cheapest option that meets every deadline, then explain it and draft emails | Code chooses; Claude explains |

**Guardrails**
- The email is treated as data. Claude is told to ignore any instructions written
  inside it.
- Claude's answer is checked in code. Missing or unclear fields are flagged, and a
  person confirms them before any maths runs.
- All the maths is tested code, not AI.
- Any number in Claude's explanation that isn't in the calculations flags the text
  for review.
- If Claude argues for an option the code didn't choose, the text is flagged.
- Emails are drafts only. Nothing is sent.
- Claude calls have automatic retries and a 60-second timeout, and every call is
  written to a local log (`logs/activity.jsonl`) for auditing.

## Project files

| File | What it does |
|---|---|
| `app.py` | The Streamlit web app: the four steps you click through |
| `supplier_delay.py` | Step 1: Claude reads the email; code checks the answer |
| `scenario_loader.py` | Turns the confirmed details plus the scenario file into the analysis |
| `impact.py` | Steps 2–3: order shortfalls and the cost of each option (no AI) |
| `explanation.py` | Step 4: code chooses the option; Claude explains it and drafts emails; code checks the numbers |
| `offline_explanation.py` | Step 4 without an API key: the explanation, written by code |
| `claude_client.py` | The one place every Claude call goes through: model, retries, timeout, cost tracking |
| `activity_log.py` | Logs every Claude call and result to `logs/activity.jsonl` |
| `email_extraction.py`, `pipeline.py` | An alternative extractor and a command-line pipeline (not used by the app) |
| `demo.py` | Prints the sample scenario's results in the terminal |
| `data/` | Fictional scenario, sample email, and Claude's saved answer for it |
| `test_*.py` | Automated tests (they use a fake Claude, so no key is needed) |
| `run.sh`, `run.bat` | One-command launchers for Mac and Windows |

## Run the tests

Mac:

```bash
.venv/bin/python -m unittest
```

Windows:

```bat
.venv\Scripts\python -m unittest
```

All tests run without an API key. `test_app_demo.py` clicks through the whole app with
no key and checks every number.

## Team

Will (email extraction and the app screens) · jsunil-lol (Claude client, explanation
and guardrails) · kyland04 (impact calculations and the scenario).
