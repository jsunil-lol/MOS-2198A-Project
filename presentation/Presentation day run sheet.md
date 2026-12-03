# Supplier Rescue AI: presentation day run sheet

15 minutes in total. Will's laptop runs both the slides and the app.

## The day before

1. ✅ **All four pull requests are merged into `main`** (done on Dec 2).
2. **On Will's laptop**, get the latest version and run every test:
   ```bash
   cd "/Users/will/Desktop/Mos Project"
   git switch main
   git pull
   .venv/bin/python -m unittest
   ```
   Expect "OK" (94 tests).
3. **Do one full rehearsal** with the timer running (see "The talk" below). Each person reads their own speaker notes. In PowerPoint, View → Notes shows them.
4. **Each teammate runs the no-key test** on their own laptop. Download a fresh copy, leave `ANTHROPIC_API_KEY` empty, run `./run.sh`, and click through the sample. Post ✅ in the group chat.

## 30 minutes before class

1. Plug in the charger, connect to the class Wi-Fi, and turn on Do Not Disturb.
2. Start the app:
   ```bash
   cd "/Users/will/Desktop/Mos Project"
   ./run.sh
   ```
   Leave that terminal window open. Closing it stops the app.
3. Open **http://localhost:8501** in Chrome or Safari and zoom in to about 125% (Cmd +) so the back row can read it.
4. Check the sidebar. It should show **Model: claude-haiku-5-5** and **API key found in .env**. Click **Test Claude connection**, and it should say "Connection OK".
5. Click through the sample once (steps 1–5 below), then **refresh the page** (Cmd+R) so it starts empty for the real demo.
6. Open `presentation/Supplier Rescue AI.pptx` in PowerPoint and start the slideshow from slide 1. Use Presenter View so you can see your notes.

## The talk (about 15 minutes)

| Slide | Who | What happens | Time |
|---|---|---|---|
| 1 Title | Will | Introduce the team and the one-sentence pitch | 0:45 |
| 2 The problem | kyland04 | The five manual steps today | 1:00 |
| 3 Why it matters | kyland04 | 100 kits due Friday, 40 on hand, 60 late if we wait | 1:00 |
| 4 Competitors | kyland04 | Four kinds of competitor, and the gap we fill | 0:45 |
| 5 Solution | Will | Four steps: AI reads, code calculates, AI explains, a person decides | 0:45 |
| 6 Architecture | jsunil-lol | How the files fit together | 0:45 |
| 7 Email extraction | Will | Claude's instructions and code's checks | 1:00 |
| 8 Impact and options | kyland04 | The results table and why there's no AI in the maths | 1:00 |
| 9 Recommendation | jsunil-lol | Code chooses, Claude explains, code checks | 1:00 |
| 10 Tools | jsunil-lol | Claude Haiku, Python, Streamlit, tests, GitHub | 0:30 |
| **11 Live demo** | **All three** | **Switch to the browser (see below)** | **3:00** |
| 12–13 Backup | — | **Skip these** unless the demo failed | 0:00 |
| 14 Return | kyland04 | About 1.5 s to read the email; 140 of 140 kits on time; cost under a tenth of a cent | 1:00 |
| 15 Risks and guardrails | jsunil-lol | Seven risks, each with its guardrail | 1:15 |
| 16 Status | Will | Built and tested; what's left before Dec 9 | 0:30 |
| 17 Close | jsunil-lol | Three takeaways, then questions | 0:45 |

## The live demo (slide 11, about 3 minutes)

Switch from PowerPoint to the browser (Cmd+Tab).

1. **Will:** click **Load sample email**. Point at the email: purchase order PO-2841, 100 bearings, and the delivery moved from Thursday to Monday.
2. **Will:** click **Extract delay details**. In a second or two, the four boxes fill in with PO-2841, BRG-6204, 100 and 2026-11-23, and a green bar says "All four details were found". Say: *"If Claude had missed anything, that box would show a ⚠️ and we'd fix it before going on."*
3. **Will:** click **Confirm details**. Steps 2, 3 and 4 appear straight away, because they're plain code with no AI.
4. **kyland04:** scroll down.
   - **2. Impact:** the yellow bar says CO-1001 is **60 units short** on Friday if we wait.
   - **3. Options:** waiting costs CAD 0.00 but is 60 short ❌. Lakeshore costs CAD 40.00 but is still 20 short ❌. **⭐ Northline costs CAD 120.00 and every order is on time ✅.**
5. **jsunil-lol:** in **4. Recommendation**, the green bar says "Recommended: Northline Bearings, CAD 120.00 extra".
   - Click **Write explanation and draft emails with Claude**. It takes about 5 seconds.
   - Read the first sentence of Claude's explanation, and point at **"✅ Checked: every number is from the calculations"**.
   - Open **Draft email to customer CO-1001** for a few seconds.
   - Finish with: *"Drafts only. Nothing is sent automatically."*
6. Switch back to PowerPoint and go to **slide 14**, skipping the backup slides.

### If something goes wrong

| What you see | What to do |
|---|---|
| A red error after **Extract delay details** (no Wi-Fi, Claude down) | Say *"That's a guardrail: it fails safely."* Click **Use saved sample result** and carry on from step 3. Everything after that works without AI. |
| The explanation button shows "Needs review" or an error | The recommendation and numbers are already on screen. Point at them and skip the drafts. |
| The page is blank or won't load | Check the `./run.sh` terminal is still open. Restart it if needed, then refresh. If it's still broken, go to **slides 12–13** (backup). |
| The laptop or projector fails | Present slides 12–13 from any computer. The PowerPoint file is all you need. |

## Likely questions

| Question | Who answers | Short answer |
|---|---|---|
| Why not let the AI do the maths? | kyland04 | The numbers drive a real decision, so they come from tested code that gives the same answer every time. |
| What if the email is messy or missing details? | Will | Missing or unclear fields get a ⚠️, and a person types them in before anything is calculated. |
| How much does it cost to run? | jsunil-lol | Under a tenth of a US cent for a full run on Haiku. The sidebar shows the cost of every run. |
| Could it send emails by itself? | jsunil-lol | No, on purpose. It only writes drafts, and a person approves everything. |
| Does it work without the internet or an API key? | Will | Yes. It uses Claude's saved answer for the sample email, and code writes the explanation. Our tests check this. |
| What about a real company's data? | kyland04 | Today it uses one fictional scenario file. A real version would read the company's orders and supplier quotes instead. |
