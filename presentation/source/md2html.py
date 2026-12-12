"""Render the three grading infographics (Markdown) to print HTML for PDF export."""
from pathlib import Path
import markdown
OUT = Path(__file__).resolve().parent.parent
CSS = """@font-face{font-family:Geist;src:url(../assets/fonts/Geist-Variable.woff2);font-weight:100 900}
@page{size:A4;margin:14mm 13mm}body{font:10pt/1.4 Geist,system-ui,sans-serif;color:#15171c}
h1{font-size:18pt;margin:0 0 4pt}h2{font-size:12pt;margin:12pt 0 4pt;color:#1f4fd1}
p{margin:3pt 0}table{border-collapse:collapse;width:100%;margin:3pt 0;font-size:9pt;break-inside:avoid}
th,td{border-bottom:1px solid #e0e3e8;padding:3pt 5pt;text-align:left;vertical-align:top}
th{border-bottom:1.5px solid #15171c;font-weight:600}code{font-size:8.5pt}img{display:block;max-width:100%;margin:4pt 0 2pt;border:1px solid #d6dae1;break-inside:avoid}
h2,h3{break-after:avoid}h3{font-size:10.5pt;margin:8pt 0 2pt}ul{margin:3pt 0;padding-left:14pt}
em{color:#4a505c;font-size:8.5pt;font-style:normal}"""
for name in ("product-info", "dev-info", "infra-info"):
    body = markdown.markdown((OUT / f"{name}.md").read_text(encoding="utf-8"), extensions=["tables"]).replace('src="assets/', 'src="../assets/')
    (OUT / "source" / f"{name}.html").write_text(f"<!doctype html><meta charset=utf-8><title>{name}</title><style>{CSS}</style>{body}", encoding="utf-8")
print("ok")
