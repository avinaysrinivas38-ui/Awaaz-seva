# Awaaz Seva (आवाज़ सेवा / ఆవాజ్ సేవ)

**Voice-first civic complaints for India.** Speak a problem in Telugu, Hindi or English, such as
*"The street light near Madhapur bus stop has not worked for a week"*, and Awaaz Seva turns it into a
structured complaint: category, department, place, duration, urgency. It reads the summary back, files it
after you say yes, and gives you a tracking ID.

Built for the *Build for Bharat* hackathon, theme: **Public infrastructure and civic services**.

## The one core flow
1. Tap the mic and speak.
2. Speech becomes text; an LLM extracts the complaint fields (rule-based fallback if no API key).
3. The app reads back the summary and asks for confirmation (voice "yes/no" or buttons).
4. Complaint is saved with GPS, a tracking ID, and a WhatsApp share message.
5. Say "status" to hear where your complaint stands.
6. Officials use `/admin` to filter by category and update status.

Extras: duplicate detection (same problem within 300 m), high-urgency flagging, code-mixed speech.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # add ANTHROPIC_API_KEY (optional) and ADMIN_TOKEN
uvicorn app.main:app --reload
```
Open http://localhost:8000 in **Chrome** (voice input needs Chrome or Android Chrome; Safari and Firefox
can still type). Admin: http://localhost:8000/admin

The app works without any API key: it falls back to keyword rules, which is enough to demo.

## Test
```bash
pytest
```

## Deploy (live link)
Push to GitHub, create a Render web service from the repo (`render.yaml` is included), and set
`ANTHROPIC_API_KEY` and `ADMIN_TOKEN` in the Render dashboard. Voice input needs HTTPS, which Render provides.
SQLite on free hosting resets on redeploy; use Supabase/Postgres for real use.

## Project layout
```
app/main.py       FastAPI routes
app/extract.py    LLM extraction + keyword fallback
app/db.py         SQLite, tracking IDs, duplicate check
static/index.html Citizen voice UI
static/admin.html Control room
docs/architecture.md
```

## Honest limits
- Does not integrate with official municipal grievance portals. It produces a structured complaint and a
  shareable message. Integration is the first step of the launch plan.
- Browser speech recognition quality varies by phone and background noise. The confirm-before-file step
  exists for this reason. Sarvam AI / Bhashini are the planned upgrade for Indic accuracy.
- Admin auth is a single shared token, fine for a prototype only.

## Launch plan
1. Pilot with one residents' welfare association in one ward.
2. Share the control room with the ward's municipal office.
3. Integrate with existing grievance systems; add more languages and photo attachments.

## Security
No secrets are committed. Keys live in `.env` (git-ignored); see `.env.example`.
