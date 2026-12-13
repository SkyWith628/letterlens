# Corpus

Snapshots of official Korean government pages, one markdown file per page. These are the only
texts LetterLens accepts as evidence.

Each file starts with a header and then holds the page text, one paragraph per block:

    ---
    title: <page title in Korean>
    source_url: <https URL of the official page>
    checked_at: <YYYY-MM-DD the page was opened and copied>
    ---

Rules
- Only pages from the issuing authority (hikorea.go.kr, immigration.go.kr, nhis.or.kr, easylaw.go.kr, law.go.kr).
- Copy the text as published. Do not summarise or reword it, because quotes are matched word for word.
- Files without the header (like this one) are ignored by the loader.
