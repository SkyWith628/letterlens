# LetterLens

**Live demo:** https://letterlens-2yxx.onrender.com (free host: after an idle spell the server takes about a minute to wake)

Got a letter in Korean? Take a photo. LetterLens tells a foreign resident of Korea what the letter
asks for, the deadline and the amount, in their own language, and shows the sentence of Korean law each rule comes from.
Points it cannot find in an official source are marked **Not verified** instead of being stated as fact.

Built for **SLAY HACKS 2026** (https://slayy-hacks.devpost.com/).

![A fine notice whose discount differs from the enforcement decree](docs/screenshots/differs-from-official-text.png)

More screens: [verified rule with the law open](docs/screenshots/verified-official-text.png), [not verified](docs/screenshots/not-verified.png), [phone view in Vietnamese and Chinese](docs/screenshots/phone-vietnamese-chinese.png).

> Evidence: 21 articles of Korean law (43 passages). On 15 made-up letters with a live model: letter facts 44 of 45, quotes matching the source 30 of 30, rule statements confirmed 22 of 31, conflict calls 15 of 15.

## What it does

1. You upload a photo of a notice (stay-period expiry, health insurance bill, fine notice).
2. It shows a D-day card: what, by when, how much, who sent it.
3. It lists each point in English, Vietnamese or Chinese.
4. Each point is checked against the text of Korean law copied from law.go.kr. A point is **Verified** only
   when a sentence quoted word for word from one of those pages supports it. You can open the sentence and its source.

## How it works

```
photo ─► read ─► extract ─► retrieve ─► verify ─► plan ─► action plan + evidence
         vision   facts      BM25 over    per-fact   target
         model    (typed)    corpus/      verdict    language
```

- **LangGraph** runs the five steps (`app/graph.py`).
- **Claude Sonnet 5.5** (Anthropic API) reads the image, extracts typed facts, judges each fact against retrieved
  passages and writes the plan. Every call returns a Pydantic model through structured outputs (`app/llm.py`).
- **The verified label is set by code, not by the model.** If the quote the model gives is not found
  word for word in the cited passage, the point is downgraded to Not verified (`quote_is_verbatim`).
- **Corpus**: `corpus/` holds articles of law from law.go.kr with their URL and the date they were checked.

## Run it

```bash
git clone https://github.com/SkyWith628/letterlens
cd letterlens
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # put ANTHROPIC_API_KEY here; never commit .env
set -a && source .env && set +a
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Without a key (or with `LETTERLENS_FAKE=1`) the app runs in demo mode:
the bundled sample letters and pasted text work through a rule-based pipeline, with no translation.

Deploy (any host that runs a container; see `deploy/render.md` for the free Render setup):

```bash
python -m eval.build_cache    # once, with a key: saves real answers for the 3 sample letters x 3 languages
docker build -t letterlens . && docker run -p 7860:7860 -e ANTHROPIC_API_KEY letterlens
```

Sample letters are answered from the saved files in `cache/`, so they cost nothing. New letters
call the model, up to `LETTERLENS_DAILY_LIMIT` a day (default 200); after that the app says so and
the samples keep working. Without a key the container still runs in demo mode.

Tests and evaluation:

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests     # no key needed
python -m eval.run_eval       # 15 sample letters: extraction, grounding, and with a key, tokens and estimated cost
```

## Responsible AI

- Not legal advice. Every result says so and points to the sending office and the 1345 Immigration Contact Center.
- Unverified points are labelled, never hidden and never presented as confirmed.
- Uploaded photos are processed in memory and are not stored.
- The sample letters are made up. They carry a SAMPLE mark and contain no real person's data.
- Letter text is treated as data: instructions written inside a letter are not followed.

## Limits

- Three kinds of letter and three languages for now.
- Evidence is limited to the pages in `corpus/`, as of their `checked_at` date. Rules change.
- Depends on the Anthropic API for live runs.

## Built with

Python, FastAPI, LangGraph, Anthropic API, rank-bm25, plain HTML/CSS/JS.

## AI tools used

Code and documentation were written with Claude Code.

## License

MIT
