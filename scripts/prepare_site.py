"""Give the generated pages their existing public URLs."""

import json
import re
from pathlib import Path
from shutil import copytree
from xml.etree import ElementTree as ET

import yaml

from learning_notes import article_notes

root = Path(__file__).resolve().parents[1]
site = root / "_site"
pages = {
    "pages/index.html": "index.html",
    "pages/learnings.html": "learnings/index.html",
    "notebooks/p2wsh/index.html": "analysing/index.html",
    "notebooks/p2sh/index.html": "sha-1-bounty-winner/index.html",
    "notebooks/merkle_tree/index.html": "using-merkle-trees-to-prove-transaction-inclusion/index.html",
    "notebooks/calculating-target/index.html": "proof-of-work-target-and-difficulty/index.html",
    "notebooks/block-version/index.html": "block-version/index.html",
    "notebooks/Sending some bitcoins (testnet)/index.html": "sending-some-bitcoins-testnet/index.html",
    "notebooks/validating-each-input-has-a-correct-scriptsig/index.html":
        "validating-each-input-has-a-correct-scriptsig/index.html",
    "notebooks/uncompressing-a-public-key/Uncompressing a public key.html":
        "uncompressing-a-public-key/index.html",
    "notebooks/proving-knowledge-of-a-secret/index.html":
        "proving-knowledge-of-a-secret/index.html",
    "notebooks/elliptical-curves/index.html": "elliptical-curves/index.html",
    "notebooks/division-in-a-finite-field/index.html": "division-in-a-finite-field/index.html",
    "notebooks/finite-fields-in-cryptography/index.html": "finite-fields-in-cryptography/index.html",
    "notebooks/verifying-bitcoin-transaction-signature/index.html":
        "verifying-bitcoin-transaction-signature/index.html",
    "notebooks/deconstructing-a-payment-transaction/index.html":
        "deconstructing-a-payment-transaction/index.html",
}
for source, target in pages.items():
    rendered = site / source
    # A single-page build can run before the other page has been rendered.
    if not rendered.exists():
        continue
    destination = site / target
    destination.parent.mkdir(parents=True, exist_ok=True)
    html = rendered.read_text()
    # Keep the original pages' standards mode after Quarto's HTML processing.
    if not html.lstrip().lower().startswith("<!doctype html>"):
        html = "<!doctype html>\n" + html
    destination.write_text(html)
    # Relative links to notebook figures must also work at the public URL.
    resources = rendered.with_name(rendered.stem + "_files")
    if resources.is_dir():
        copytree(resources, destination.parent / resources.name, dirs_exist_ok=True)

# Read only pages in the current render list. Old preview files can outlive a post.
targets = yaml.safe_load((root / "_quarto.yml").read_text())["project"]["render"]
notes = []
sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for target in targets:
    source = str(Path(target).with_suffix(".html"))
    public = pages.get(source, source)
    rendered = site / source
    if not rendered.is_file():
        continue
    url = "/" + public.removesuffix("index.html")
    entry = ET.SubElement(sitemap, "url")
    ET.SubElement(entry, "loc").text = "https://arjunrajkumar.github.io" + url
    if public != "index.html":
        notes.extend(article_notes(rendered.read_text(), url))

ET.indent(sitemap)
ET.ElementTree(sitemap).write(site / "sitemap.xml", encoding="utf-8", xml_declaration=True)

# Keep dated exercise work from the chapter notebooks and archived workbook.
notes.extend(json.loads((root / "data" / "programmingbitcoin-history.json").read_text()))

def write_redirect(old_url, url, title, link_text):
    destination = site / old_url
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta http-equiv="refresh" content="0; url={url}">
<link rel="canonical" href="{url}">
</head>
<body><p><a href="{url}">{link_text}</a></p></body>
</html>
''')


# Keep old bookmarks working when a page moves.
sha1_bounty_title = "Analysing Peter Todd's SHA-1 bounty winner"
write_redirect(
    "p2sh/index.html", "/sha-1-bounty-winner/",
    sha1_bounty_title, sha1_bounty_title,
)

analysis_title = "Analysing 50 bitcoin that moved after 17 years"
for old_url in ("p2wsh/index.html", "segwit/index.html", "notebooks/segwit/index.html"):
    write_redirect(old_url, "/analysing/", analysis_title, analysis_title)

merkle_title = "Using Merkle trees to prove transaction inclusion"
merkle_url = "/using-merkle-trees-to-prove-transaction-inclusion/"
for old_url in ("merkle_root/index.html", "merkle_tree/index.html"):
    write_redirect(old_url, merkle_url, merkle_title, merkle_title)

proof_title = "Proof-of-work, target &amp; difficulty"
write_redirect(
    "calculating-target/index.html", "/proof-of-work-target-and-difficulty/",
    proof_title, proof_title,
)

book_url = "https://github.com/arjunrajkumar/programmingbitcoin/"
for old_url in ("programmingbitcoin/index.html", "notebooks/programmingbitcoin/index.html"):
    write_redirect(old_url, book_url, "Programming Bitcoin", "Programming Bitcoin exercises on GitHub")

post_title = "Uncompressing a public key"
for old_url in ("serialization/index.html", "notebooks/serializaion/index.html"):
    write_redirect(old_url, "/uncompressing-a-public-key/", post_title, post_title)

validation_title = "Validating each input has a correct ScriptSig"
write_redirect(
    "validating-transactions/index.html", "/validating-each-input-has-a-correct-scriptsig/",
    validation_title, validation_title,
)

assets = site / "assets"
assets.mkdir(exist_ok=True)
# Keep this file available for older cached chart scripts.
(assets / "proof-of-work.json").write_text(json.dumps(notes, ensure_ascii=False) + "\n")

# Escape HTML delimiters so a note cannot close the JSON script element.
history = json.dumps(notes, ensure_ascii=False, separators=(",", ":"))
for character, escaped in (("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e")):
    history = history.replace(character, escaped)
pattern = r'<script id="proof-history" type="application/json">.*?</script>'
for name in ("index.html", "pages/index.html"):
    homepage = site / name
    if not homepage.exists():
        continue
    html, count = re.subn(
        pattern,
        lambda _: f'<script id="proof-history" type="application/json">{history}</script>',
        homepage.read_text(),
        flags=re.S,
    )
    if count != 1:
        raise ValueError(f"Expected one learning-history element in {name}, found {count}")
    homepage.write_text(html)
