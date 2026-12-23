"""Writes docs/parameters.md from params.py."""
from pathlib import Path

from marsterrain.params import FIELDS, GROUPS, Settings
from marsterrain.sources import ASSUMPTION, SOURCES

used, lines = [], ["# Parameters", "", "Lengths of natural features are in metres on Mars, sizes of the terrain and the rover in metres of the model.", ""]
defaults = Settings()
for group, (_, title) in GROUPS.items():
    lines += [f"## {title}", "", "| Option | Name | Range | Default | Unit | Description | Source |", "|---|---|---|---|---|---|---|"]
    for key, f in FIELDS.items():
        if f.group != group:
            continue
        if f.source != ASSUMPTION and f.source not in used:
            used.append(f.source)
        source = "assumption" if f.source == ASSUMPTION else f"[{used.index(f.source) + 1}]"
        lines.append(f"| `{key}` | {f.en} | {f.lo:g} to {f.hi:g} | {getattr(defaults, key):g} | {f.unit or '1'} | {f.help_en} | {source} |")
    lines.append("")
lines += ["## Sources", ""] + [f"{i}. {SOURCES[s]}" for i, s in enumerate(used, 1)]
(Path(__file__).parent.parent / "docs/parameters.md").write_text("\n".join(lines) + "\n")
