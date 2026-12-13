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

What is here now (checked 2026-12-13, all from law.go.kr, the National Law Information Center)
- Immigration Act: articles 17, 25, 31, 33, 35, 36, 46, 94, 98, 100, 102, and article 72 of its enforcement rule (fees)
- National Health Insurance Act: articles 78, 80, 81, 109
- Act on the Regulation of Violations of Public Order: articles 16, 18, 20, 24, and article 5 of its enforcement decree
- Act on the Collection of Insurance Premiums for Employment Insurance and Industrial Accident Compensation Insurance: articles 16-7, 25, 27, 28 (added after a real employment insurance notice was matched to the health insurance act by mistake)

One file per article, so every quote points at one article. The wording is the published text with
two cuts: the amendment-history tags ("<개정 ...>", "<신설 ...>") are removed, and for long lists only
the items the sample letters rely on are kept (for example items 7 and 17 of article 94). An item
is always kept in the same paragraph as the sentence it belongs to. The optional `version` header
line records which enforcement date was copied.

Not covered yet: guidance pages from hikorea.go.kr and nhis.or.kr (how to book a visit, how to pay,
visa limits for unpaid premiums). Statements that rest on those show as "Not verified".
