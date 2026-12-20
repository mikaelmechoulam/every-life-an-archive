"""Import public working material without running site JavaScript or publishing to GitHub."""
import argparse
import ast
import hashlib
import html
import io
import re
import sys
import zipfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://every-life-an-archive.socialblackbird.chatgpt.site/"
ISSUES = "https://github.com/mikaelmechoulam/every-life-an-archive/issues/new/choose"
KIT = "transfer-v1.zip"


def fetch(folder, name):
    if folder:
        return (folder / name).read_bytes()
    with urlopen(SITE + ("" if name == "index.html" else name), timeout=30) as response:
        return response.read(4_000_000)


def array(source, name, count=8):
    # The current site uses arrays of four quoted strings per row.
    match = re.search(r"const\s+" + name + r"\s*=\s*(\[\s*\[.*?\]\s*\])", source, re.S)
    if not match:
        raise ValueError(f"Missing site data: {name}")
    rows = ast.literal_eval(match[1])
    if len(rows) != count or any(len(row) != 4 or not all(
            isinstance(value, str) and value.strip() for value in row) for row in rows):
        raise ValueError(f"Review the structure and numbering of {name} before importing")
    return rows


def initiatives(page):
    section = page.split('id="initiatives"', 1)[1].split('</section>', 1)[0]
    groups = []
    for block in re.findall(r'<details\b[^>]*>(.*?)</details>', section, re.S):
        labels = [(html.unescape(en), html.unescape(fr)) for fr, en in
                  re.findall(r'data-fr="([^"]+)">([^<]+)<', block)]
        urls = [html.unescape(url) for url in re.findall(r'<a [^>]*href="(https://[^"]+)"', block)]
        if len(urls) != 3 or len(labels) != 7:
            raise ValueError("Check initiative titles, descriptions and URLs")
        groups.append((labels[0], list(zip(urls, labels[1::2], labels[2::2]))))
    if len(groups) != 4:
        raise ValueError("Review the number of examples and the two project guides")
    return groups


def validate_kit(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest = archive.read("SHA256SUMS").decode().splitlines()
        for row in manifest:
            expected, path = row.split(maxsplit=1)
            if hashlib.sha256(archive.read(path)).hexdigest() != expected:
                raise ValueError(f"Kit checksum mismatch for {path}")
        if len(manifest) != 9 or len(archive.namelist()) != 10:
            raise ValueError("Review the new kit before importing")


def render(folder):
    page = fetch(folder, "index.html").decode()
    clauses = array(page, "clauses")
    situations = array(page, "situations")
    introduction = array(page, "charterIntro", count=1)[0]
    checks = array(fetch(folder, "review.js").decode(), "checks")
    examples = initiatives(page)
    if f'href="{KIT}"' not in page:
        raise ValueError("Check the kit version")
    kit = fetch(folder, KIT)
    validate_kit(kit)
    files = {"06-experiments/" + KIT: kit}
    for lang in (0, 1):
        def tr(en, fr):
            return (en, fr)[lang]

        charter = tr("README.en.md", "README.md")
        refs = tr("examples.en.md", "exemples.md")
        note = "<!-- Generated from the project site by tools/sync_site.py -->"
        heading = tr("A draft charter for personal stories", "Projet de charte pour les récits de vie")
        offset = 2 * lang
        intro = introduction[offset:offset+2]
        nav = tr("[Français](README.md) · [Review on the website]", "[English](README.en.md) · [Relire sur le site]")
        links = tr("[Deposit form](fiche-de-depot.md) · [Disputed accounts](contestation.md) · [Propose a change]",
                   "[Fiche de dépôt](fiche-de-depot.md) · [Contestation](contestation.md) · [Proposer une modification]")
        parts = [note, "# " + heading, nav + f"({SITE}#charter)", *intro, links + f"({ISSUES})"]
        for n, (clause, check) in enumerate(zip(clauses, checks), 1):
            title, text = clause[offset:offset+2]
            fields, test = check[offset:offset+2]
            details, story = situations[n-1][offset:offset+2]
            parts.extend([f"## {n}. {title}", text, details,
                          "> **" + tr("Jeanne’s notebooks", "Les cahiers de Jeanne") + "** — " + story,
                          "<details><summary>" + tr("What to record and how to check it", "Métadonnées et test proposé") + "</summary>",
                          "**" + tr("Metadata to keep", "Métadonnées à conserver") + "** — " + fields,
                          "**" + tr("Suggested test", "Test proposé") + "** — " + test,
                          "</details>"])
        parts.append(tr("[How to try article 8](../06-experiments/transfert.md)",
                        "[Comment tester l’article 8](../06-experiments/transfert.md)"))
        files["04-charter/" + charter] = ("\n\n".join(parts) + "\n").encode()
        parts = [note, tr("# Learning from existing work", "# Partir de l’existant"),
                 tr("[Français](exemples.md) · [Website]", "[English](examples.en.md) · [Site]") + f"({SITE}#initiatives)",
                 tr("These organisations are cited for reference. No affiliation or endorsement is implied.",
                    "Ces organismes sont cités à titre documentaire. Leur présence ici n’implique ni partenariat ni soutien au projet.")]
        for question, items in examples:
            parts.append("## " + question[lang])
            for url, title, detail in items:
                parts.append(f"- [{title[lang]}]({url}) — {detail[lang]}")
        parts.append(tr("[Compare deposit practices](README.md)", "[Comparer les pratiques de dépôt](README.md)"))
        files["02-initiatives/" + refs] = ("\n\n".join(parts) + "\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="Local published files instead of the public URL")
    parser.add_argument("--write", action="store_true", help="Update the working tree instead of checking")
    options = parser.parse_args()
    outputs = render(options.dist)
    changed = []
    for name, content in outputs.items():
        path = ROOT / name
        if not path.exists() or path.read_bytes() != content:
            changed.append(name)
            if options.write:
                path.write_bytes(content)
    print("\n".join(changed) if changed else "Charter, examples and test kit match.")
    return int(bool(changed) and not options.write)


if __name__ == "__main__":
    sys.exit(main())
