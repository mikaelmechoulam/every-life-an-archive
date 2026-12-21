"""Import public working material without running site JavaScript or publishing to GitHub."""
import argparse
import ast
import csv
import hashlib
import html
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://every-life-an-archive.socialblackbird.chatgpt.site/"
ISSUES = "https://github.com/mikaelmechoulam/every-life-an-archive/issues/new/choose"
KIT = "transfer-v1.zip"


def fetch(folder, name):
    if folder:
        return (folder / name).read_bytes()
    with urlopen(SITE + ("" if name == "index.html" else name), timeout=30) as response:
        return response.read(4_000_000)


def array(source, name, count=9):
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


def guide_sections(guides, language):
    for page, anchor, count in guides:
        match = re.search(r'<section\b[^>]*id="' + anchor + r'">(.*?)</section>', page, re.S)
        if not match:
            raise ValueError(f"Missing section: {anchor}")
        blocks = re.findall(r'<(h2|h3|p|a)\b([^>]*?) data-fr="([^"]+)">([^<]+)</\1>', match[1])
        if sum(tag == "h3" for tag, *_ in blocks) != count or len(blocks) != match[1].count("data-fr=") - 1:
            raise ValueError(f"Check the layout and translations of {anchor}")
        for tag, attrs, fr, en in blocks:
            label = html.unescape((en, fr)[language])
            if tag == "a":
                url = urljoin(SITE, html.unescape(re.search(r'href="([^"]+)"', attrs)[1]))
                if not url.startswith("https://"):
                    raise ValueError(f"Check guide link: {url}")
                yield f"[{label}]({url})"
            else:
                yield {"h2": "## ", "h3": "### ", "p": ""}[tag] + label


def render(folder):
    page = fetch(folder, "charter.html").decode()
    clauses = array(page, "clauses")
    levels = array(page, "levelNames", count=3)
    features = array(page, "featureTitles", count=len(clauses) * len(levels))
    topics = array(page, "topics")
    steps = array(page, "steps", count=len(clauses) * len(levels))
    level_guide = array(page, "levelGuide", count=1)[0]
    situations = array(page, "situations")
    functions = array(page, "capabilities")
    terms = array(page, "commitments", count=1)[0]
    introduction = array(page, "charterIntro", count=1)[0]
    checks = array(fetch(folder, "review.js").decode(), "checks")
    examples = initiatives(fetch(folder, "resources.html").decode())
    practice = fetch(folder, "practice.html").decode()
    guides = [(practice, "start", 3), (fetch(folder, "rights.html").decode(), "law", 4),
              (fetch(folder, "network.html").decode(), "governance", 4)]
    if f'href="{KIT}"' not in practice:
        raise ValueError("Check the kit version")
    kit = fetch(folder, KIT)
    validate_kit(kit)
    atlas = fetch(folder, "atlas.json")
    directory = json.loads(atlas)
    entries, groups = directory["entries"], directory["groups"]
    if not entries or len({row["id"] for row in entries}) != len(entries):
        raise ValueError("Empty map or duplicate map identifiers")
    for row in entries:
        if not (row["fr"] and row["en"] and row["source"].startswith("https://")
                and -90 <= row["lat"] <= 90 and -180 <= row["lon"] <= 180
                and (row["group"] is None or row["group"] in groups)):
            raise ValueError(f"Invalid map entry {row['id']}")
    files = {"06-experiments/" + KIT: kit, "02-initiatives/atlas.json": atlas}
    for lang in (0, 1):
        def tr(en, fr):
            return (en, fr)[lang]

        charter = tr("README.en.md", "README.md")
        refs = tr("examples.en.md", "exemples.md")
        note = "<!-- Generated from the project site by tools/sync_site.py -->"
        guide = tr("guide.en.md", "guide.fr.md")
        guide_title = tr("Putting the draft charter into practice", "Mettre la charte en pratique")
        guide_nav = tr("[Français](guide.fr.md) · [Draft charter](README.en.md)",
                       "[English](guide.en.md) · [Projet de charte](README.md)")
        guide_status = tr("Proposals for discussion. No host organisation has been appointed.",
                          "Pistes de discussion. Aucun organisme hôte du réseau n’a été désigné.")
        offset = 2 * lang
        matrix = ["| Article | " + " | ".join(x[offset] for x in levels) + " |",
                  "| --- | --- | --- | --- |"]
        for i, subject in enumerate(topics):
            additions = " | ".join(x[offset] for x in features[i * 3:i * 3 + 3])
            matrix.append(f"| {i+1} · {subject[offset]} | {additions} |")
        table = "\n".join(matrix)
        content = [note, "# " + guide_title, guide_nav, guide_status, *level_guide[offset:offset+2], table, *guide_sections(guides, lang)]
        files["04-charter/" + guide] = ("\n\n".join(content) + "\n").encode()
        heading = tr("A draft charter for personal stories", "Projet de charte pour les récits de vie")
        intro = introduction[offset:offset+2]
        nav = tr("[Français](README.md) · [Review on the website]", "[English](README.en.md) · [Relire sur le site]")
        links = tr("[Deposit form](fiche-de-depot.md) · [Disputed accounts](contestation.md) · [Propose a change]",
                   "[Fiche de dépôt](fiche-de-depot.md) · [Contestation](contestation.md) · [Proposer une modification]")
        sheet = tr("checklist-en.csv", "checklist-fr.csv")
        checklist = io.StringIO(newline="")
        writer = csv.writer(checklist, delimiter=tr(",", ";"))
        writer.writerow(tr(
            ["Article", "Question", "Level", "Service", "Function added", "Offered / not offered / not applicable", "Suggested check", "Metadata for this article", "Organisation", "Responsible person or team", "How provided or by which partner", "Test date", "Result", "Evidence reference", "Corrective action", "Retest date", "Retest result"],
            ["Article", "Question", "Niveau", "Service", "Fonction ajoutée", "Proposé / non proposé / sans objet", "Vérification possible", "Métadonnées de l’article", "Organisme", "Personne ou équipe responsable", "Moyen utilisé ou partenaire", "Date du test", "Résultat", "Référence de la preuve", "Action corrective", "Date du nouvel essai", "Résultat du nouvel essai"]))
        parts = [note, "# " + heading, nav + f"({SITE}charter.html)", f"[{guide_title}]({guide})", *intro,
                 tr("## What would signing mean?", "## À quoi engagerait la signature ?"),
                 *terms[offset:offset+2], *level_guide[offset:offset+2], table,
                 tr("[Contact Mikaël on LinkedIn]", "[Écrire à Mikaël sur LinkedIn]") + "(https://www.linkedin.com/in/mikael-m-545a722/)",
                 tr("[Signatory checklist]", "[Grille de vérification du signataire]") + f"({sheet}) · " + links + f"({ISSUES})"]
        for n, (clause, check) in enumerate(zip(clauses, checks), 1):
            title, text = clause[offset:offset+2]
            fields, test = check[offset:offset+2]
            details, story = situations[n-1][offset:offset+2]
            function, evidence = functions[n-1][offset:offset+2]
            progression, tests = [], []
            for j, labels in enumerate(levels):
                label = labels[offset]
                index = (n - 1) * len(levels) + j
                service = features[index][offset]
                action, check_step = steps[index][offset:offset+2]
                writer.writerow([n, title, label, service, action, "", check_step, fields] + [""] * 9)
                progression.append(f"**{label} · {service}** — {action}")
                tests.append(f"**{service}** — {check_step}")
            parts.extend([f"## {n}. {title}", text, details,
                          "> **" + tr("Jeanne’s notebooks", "Les cahiers de Jeanne") + "** — " + story,
                          "**" + tr("What the signatory must be able to do", "Ce que le signataire doit pouvoir faire") + "**",
                          function, *progression,
                          "<details><summary>" + tr("How can we check?", "Comment le vérifier ?") + "</summary>",
                          *tests,
                          "**" + tr("Sample test for relevant services", "Exemple de test selon les services proposés") + "** — " + test,
                          "**" + tr("Example of evidence", "Exemple de preuve") + "** — " + evidence,
                          "**" + tr("Metadata to keep", "Métadonnées à conserver") + "** — " + fields,
                          "</details>"])
        generated = checklist.getvalue().encode("utf-8-sig")
        published = fetch(folder, sheet)
        if published.replace(b"\r\n", b"\n") != generated.replace(b"\r\n", b"\n"):
            raise ValueError(f"{sheet} on the website does not match the charter")
        files["04-charter/" + sheet] = generated
        parts.append(tr("[How to try article 8](../06-experiments/transfert.md)",
                        "[Comment tester l’article 8](../06-experiments/transfert.md)"))
        files["04-charter/" + charter] = ("\n\n".join(parts) + "\n").encode()
        parts = [note, tr("# Learning from existing work", "# Partir de l’existant"),
                 tr("[Français](exemples.md) · [Website]", "[English](examples.en.md) · [Site]") + f"({SITE}resources.html#initiatives)",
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
    print("\n".join(changed) if changed else "Charter, guides, map, examples and test kit match.")
    return int(bool(changed) and not options.write)


if __name__ == "__main__":
    sys.exit(main())
