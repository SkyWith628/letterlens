# Deploying to Render (free plan)

Hugging Face now asks for a paid plan to create Docker Spaces, so the live demo runs on Render's free web service.

1. Sign in at render.com with GitHub and choose New, then Blueprint.
2. Pick this repository. Render reads `render.yaml` and builds the `Dockerfile`.
3. When asked for `ANTHROPIC_API_KEY`, paste the key into the dashboard field. It is stored as a secret.
4. The service comes up at `https://letterlens.onrender.com` or a similar address.

What to expect on the free plan: the service sleeps after 15 minutes without visitors and takes about a minute to wake. The three sample letters are answered from `cache/`, so they need no key and no model call once the page is up. `LETTERLENS_DAILY_LIMIT` caps live model calls per day.
