import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
errors = []
notes = list((ROOT / "brain/resources").glob("*.md"))
if len(notes) < 10:
    errors.append("At least ten distilled notes required")
for path in notes:
    text = path.read_text(encoding="utf-8-sig")
    for key in ["id", "title", "status", "source", "reviewed", "author", "date", "requirements"]:
        if not re.search(rf"^{key}:", text, re.MULTILINE):
            errors.append(f"{path}: missing {key}")
    if "status: distilled" not in text:
        errors.append(f"{path}: not distilled")
skill_root = ROOT / "skills"
skills = sorted(skill_root.rglob("SKILL.md"))
for path in skills + list((ROOT / "docs/adr").glob("*.md")):
    text = path.read_text(encoding="utf-8-sig")
    if "brain/resources/" not in text:
        errors.append(f"{path}: missing distilled brain citation")
    if path.name == "SKILL.md":
        if (
            not text.startswith("---\n")
            or not re.search(r"^name: .+", text, re.MULTILINE)
            or not re.search(r"^description: .+", text, re.MULTILINE)
        ):
            errors.append(f"{path}: invalid frontmatter")
        else:
            meta = yaml.safe_load(text.split("---", 2)[1])
            if meta["name"] != path.parent.name or not re.fullmatch(r"[a-z0-9-]{1,64}", meta["name"]):
                errors.append(f"{path}: name must match folder")
            if not isinstance(meta["description"], str) or not meta["description"].strip():
                errors.append(f"{path}: description required")
if {p.relative_to(skill_root).as_posix() for p in skills} != {
    "video-to-playlist/SKILL.md",
    "local-check/SKILL.md",
    "brain-ingest/SKILL.md",
    "brain/brain-refine/SKILL.md",
    "brain/brain-query/SKILL.md",
}:
    errors.append("Exactly the five required skills must be distributed at their submission paths")
note_names = {p.stem for p in (ROOT / "brain").rglob("*.md")}
for directory in ["brain", "skills", "docs"]:
    for path in (ROOT / directory).rglob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8-sig")):
            if "://" not in target and not (path.parent / target.split("#")[0]).exists():
                errors.append(f"{path}: broken {target}")
        for target in re.findall(r"\[\[([^\]|#]+)(?:[^\]]*)\]\]", path.read_text(encoding="utf-8-sig")):
            if directory == "brain" and Path(target).stem not in note_names:
                errors.append(f"{path}: broken wikilink {target}")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Knowledge validation passed: {len(notes)} distilled notes, linked skills/ADRs, local links.")
