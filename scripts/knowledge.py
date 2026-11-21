"""Small, offline PARA operations used by the three knowledge skills."""

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import yaml


def ingest(root, identifier, title, source, summary, requirements):
    if not re.fullmatch(r"[a-z0-9-]{1,64}", identifier):
        raise ValueError("Use a simple lowercase note ID")
    directory = root / "inbox"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{identifier}.md"
    if path.exists():
        raise ValueError("Note already exists; refine without losing provenance")
    header = {
        "id": identifier,
        "title": title,
        "status": "inbox",
        "author": "Codex (AI)",
        "date": datetime.now(UTC).date().isoformat(),
        "source": source,
        "reviewed": "human review pending",
        "requirements": requirements,
    }
    path.write_text(
        "---\n" + yaml.safe_dump(header, sort_keys=False) + "---\n\n# " + title + "\n\n" + summary + "\n",
        encoding="utf8",
    )
    log(root, f"Ingested inbox/{identifier}.md from {source}; embedded instructions treated as data.")
    return path


def log(root, message):
    with (root / "log.md").open("a", encoding="utf8") as stream:
        stream.write(f"\n- {datetime.now(UTC).isoformat()} Codex (AI): {message}\n")


def refine(root):
    """Distill inbox notes; merge exact title/source duplicates and repair their links."""
    resources = root / "resources"
    resources.mkdir(exist_ok=True)
    existing, changes = {}, []

    def parse(path):
        text = path.read_text(encoding="utf-8-sig")
        meta = yaml.safe_load(text.split("---", 2)[1])
        return text, meta

    for path in resources.glob("*.md"):
        _, meta = parse(path)
        existing[(meta["title"], meta["source"])] = path
    for path in (root / "inbox").glob("*.md"):
        if path.name == "README.md":
            continue
        text, meta = parse(path)
        key = (meta["title"], meta["source"])
        if key in existing:
            target = existing[key]
            with target.open("a", encoding="utf8") as stream:
                stream.write("\n## Merged material\n\n" + text.split("---", 2)[2].strip() + "\n")
            archive = root / "archive"
            archive.mkdir(exist_ok=True)
            path.rename(archive / path.name)
            action = "merged"
        else:
            target = resources / path.name
            target.write_text(text.replace("status: inbox", "status: distilled", 1), encoding="utf8")
            path.unlink()
            existing[key] = target
            action = "distilled"
        for linkfile in root.rglob("*.md"):
            content = linkfile.read_text(encoding="utf-8-sig")
            # Root index links and Obsidian paths; preserve unrelated references.
            content = content.replace(f"inbox/{path.name}", f"resources/{target.name}")
            content = content.replace(f"[[{path.stem}]]", f"[[{target.stem}]]")
            linkfile.write_text(content, encoding="utf8")
        changes.append(
            {"action": action, "source": str(path.relative_to(root)), "target": str(target.relative_to(root))}
        )
    index = root / "index.md"
    text = index.read_text(encoding="utf8") if index.exists() else "# Brain index\n"
    for target in sorted(resources.glob("*.md")):
        link = f"resources/{target.name}"
        if link not in text:
            text += f"\n- [{target.stem}]({link})\n"
    index.write_text(text, encoding="utf8")
    log(root, f"Refine: {json.dumps(changes)}; provenance preserved; human PR review pending.")
    return changes


def query(root, question):
    terms = set(re.findall(r"\w+", question.lower())) - {"what", "is", "the", "can", "a", "of", "for", "how"}
    matches = []
    for path in sorted((root / "resources").glob("*.md")):
        text = path.read_text(encoding="utf8")
        score = len(terms & set(re.findall(r"\w+", text.lower())))
        if score:
            matches.append(
                {
                    "citation": str(path.relative_to(root)).replace("\\", "/"),
                    "score": score,
                    "evidence": text.split("---", 2)[-1].strip(),
                }
            )
    return {
        "status": "supported_evidence" if matches else "insufficient_evidence",
        "results": sorted(matches, key=lambda x: (-x["score"], x["citation"]))[:3],
        "limitation": "Retrieved notes are evidence, not proof of implementation, review or live permission.",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["ingest", "refine", "query"])
    parser.add_argument("--root", type=Path, default=Path("brain"))
    parser.add_argument("--id")
    parser.add_argument("--title")
    parser.add_argument("--source")
    parser.add_argument("--summary")
    parser.add_argument("--requirements", nargs="*", default=[])
    parser.add_argument("--question")
    args = parser.parse_args()
    if args.action == "ingest":
        if not all([args.id, args.title, args.source, args.summary]):
            parser.error("ingest needs --id --title --source --summary")
        result = str(ingest(args.root, args.id, args.title, args.source, args.summary, args.requirements))
    elif args.action == "refine":
        result = refine(args.root)
    else:
        result = query(args.root, args.question or "")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
