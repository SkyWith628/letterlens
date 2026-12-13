"""Write transcripts, expected answers, index.json and the HTML that render.cjs turns into PNGs.

    python samples/build/make_samples.py /tmp/letterlens-html
    node samples/build/render.cjs /tmp/letterlens-html samples /path/to/fontsource-noto-sans-kr/files
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from letters import LETTERS  # noqa: E402

SAMPLES = Path(__file__).resolve().parent.parent
PAGE = """<!doctype html><html lang="ko"><meta charset="utf-8"><style>
@font-face {{ font-family: L; font-weight: 400; src: url("FONT/noto-sans-kr-korean-400-normal.woff2"); }}
@font-face {{ font-family: L; font-weight: 700; src: url("FONT/noto-sans-kr-korean-700-normal.woff2"); }}
@font-face {{ font-family: L; font-weight: 400; src: url("FONT/noto-sans-kr-latin-400-normal.woff2"); unicode-range: U+0000-00FF; }}
@font-face {{ font-family: L; font-weight: 700; src: url("FONT/noto-sans-kr-latin-700-normal.woff2"); unicode-range: U+0000-00FF; }}
body {{ margin: 0; background: #d9d6cf; font-family: L, sans-serif; }}
.sheet {{ width: 720px; margin: 36px auto; background: #fdfcf8; padding: 56px 60px 64px; position: relative;
  box-shadow: 0 2px 14px rgba(0,0,0,.25); transform: rotate(-0.6deg); color: #1c1c1c; }}
.office {{ font-size: 15px; color: #444; border-bottom: 3px double #333; padding-bottom: 10px; }}
h1 {{ font-size: 28px; text-align: center; letter-spacing: 4px; margin: 34px 0 30px; }}
.who {{ border: 1px solid #888; padding: 12px 16px; font-size: 15px; line-height: 1.9; margin-bottom: 22px; }}
p {{ font-size: 17px; line-height: 1.85; margin: 0 0 10px; }}
.date {{ text-align: center; margin-top: 36px; }}
.issuer {{ text-align: center; font-size: 24px; font-weight: 700; letter-spacing: 3px; margin-top: 14px; }}
.seal {{ position: absolute; right: 92px; bottom: 50px; width: 74px; height: 74px; border: 3px solid #c0392b;
  color: #c0392b; border-radius: 6px; font-size: 13px; font-weight: 700; display: grid; place-items: center;
  text-align: center; opacity: .8; transform: rotate(8deg); }}
.mark {{ position: absolute; top: 14px; right: 18px; font: 700 12px sans-serif; color: #b03a2e;
  border: 1.5px solid #b03a2e; padding: 3px 8px; letter-spacing: 1px; }}
</style><div class="sheet"><div class="mark">SAMPLE · NOT A REAL DOCUMENT</div>
<div class="office">{office}</div><h1>{title}</h1><div class="who">{who}</div>{body}
<p class="date">{date}</p><div class="issuer">{issuer}</div><div class="seal">견본<br>SAMPLE</div></div></html>"""


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for letter in LETTERS:
        lines = letter["lines"]
        who = [line for line in lines[1:] if line.startswith(("성명", "외국인등록번호"))]
        body = [line for line in lines[1:-2] if line not in who]
        (SAMPLES / f"{letter['id']}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (SAMPLES / f"{letter['id']}.expected.json").write_text(
            json.dumps(letter["expected"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (out_dir / f"{letter['id']}.html").write_text(
            PAGE.format(
                office=html.escape(letter["office"]),
                title=html.escape(lines[0]),
                who="<br>".join(html.escape(line) for line in who),
                body="".join(f"<p>{html.escape(line)}</p>" for line in body),
                date=html.escape(lines[-2]),
                issuer=html.escape(lines[-1]),
            ),
            encoding="utf-8",
        )
        if letter.get("featured"):
            index.append({"id": letter["id"], "label": letter["label"]})
    (SAMPLES / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
