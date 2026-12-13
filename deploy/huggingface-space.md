# Deploying to a Hugging Face Space

A Docker Space reads its settings from the top of the Space's own README.md. Create a Space
(SDK: Docker), push this repository to it, and put this block at the very top of the Space's README.md:

    ---
    title: LetterLens
    emoji: 📮
    colorFrom: red
    colorTo: gray
    sdk: docker
    app_port: 7860
    pinned: false
    license: mit
    ---

Then, in the Space settings, add one secret: `ANTHROPIC_API_KEY`. Optionally add the variables
`LETTERLENS_MODEL` and `LETTERLENS_DAILY_LIMIT`. Never put the key in a file.

Without the secret the Space still runs: the three sample letters are answered from `cache/`
and pasted text goes through the rule-based demo pipeline.
