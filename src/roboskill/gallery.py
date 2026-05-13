"""Static gallery generation."""

from __future__ import annotations

from html import escape
from pathlib import Path
import shutil
from typing import Any

from .render import write_card_html
from .schema import validate_card


def find_skill_cards(root: str | Path) -> list[Path]:
    root = Path(root)
    candidates = list(root.rglob("skill.yaml")) + list(root.rglob("skill.yml")) + list(root.rglob("skill.json"))
    return sorted({path.resolve() for path in candidates})


def build_gallery(root: str | Path, out: str | Path, *, strict: bool = False) -> tuple[int, list[str]]:
    root_path = Path(root)
    out_path = Path(out)
    out_path.mkdir(parents=True, exist_ok=True)
    messages: list[str] = []
    cards: list[tuple[Path, dict[str, Any], str]] = []
    for card_path in find_skill_cards(root_path):
        result = validate_card(card_path, strict=strict)
        if not result.ok:
            messages.append(f"skip {card_path}: validation failed")
            continue
        slug = str(result.card.get("name", card_path.parent.name))
        card_dir = out_path / "cards" / slug
        card_dir.mkdir(parents=True, exist_ok=True)
        _copy_declared_assets(result.card, card_path.parent, card_dir)
        write_card_html(result.card, card_path, card_dir / "index.html")
        cards.append((card_path, result.card, f"cards/{slug}/index.html"))
    (out_path / "index.html").write_text(_render_index(cards), encoding="utf-8")
    return len(cards), messages


def _copy_declared_assets(card: dict[str, Any], source_dir: Path, target_dir: Path) -> None:
    assets = card.get("assets", {})
    if not isinstance(assets, dict):
        return
    for value in assets.values():
        paths = value if isinstance(value, list) else [value]
        for rel in paths:
            if not isinstance(rel, str):
                continue
            src = source_dir / rel
            dst = target_dir / rel
            if src.exists() and src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)


def _render_index(cards: list[tuple[Path, dict[str, Any], str]]) -> str:
    rows = "\n".join(_card_tile(card, link) for _, card, link in cards)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RoboSkill Cards Gallery</title>
  <style>
    body {{ margin: 0; font-family: Inter, ui-sans-serif, system-ui, sans-serif; color: #182033; background: #eef2f6; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 34px 20px 56px; }}
    h1 {{ margin: 0; font-size: clamp(34px, 6vw, 68px); letter-spacing: 0; line-height: 1; }}
    .lead {{ color: #5c6678; max-width: 820px; font-size: 18px; margin-top: 12px; }}
    .toolbar {{ margin: 24px 0 18px; display: flex; flex-wrap: wrap; gap: 8px; }}
    input {{ min-width: min(440px, 100%); padding: 10px 12px; border: 1px solid #ccd4e2; border-radius: 6px; font-size: 15px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }}
    a.card {{ display: block; min-height: 210px; padding: 16px; background: white; border: 1px solid #d9deea; border-radius: 8px; color: inherit; text-decoration: none; }}
    a.card:hover {{ border-color: #14776f; box-shadow: 0 8px 22px rgba(23, 32, 51, .08); }}
    h2 {{ margin: 0 0 8px; font-size: 21px; }}
    p {{ margin: 0; color: #5c6678; }}
    .meta {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 18px; }}
    span {{ border: 1px solid #d9deea; background: #f4f7fb; border-radius: 999px; padding: 3px 8px; font-size: 12px; }}
  </style>
</head>
<body>
<main>
  <h1>RoboSkill Cards</h1>
  <p class="lead">A 0.1-stage gallery for reusable robot skill descriptions: what the skill does, which embodiment it assumes, which data it uses, and how to reproduce the reported result.</p>
  <div class="toolbar"><input id="filter" placeholder="Filter by robot, task, dataset, or skill name" aria-label="Filter cards"></div>
  <div class="grid" id="grid">
    {rows}
  </div>
</main>
<script>
  const input = document.getElementById('filter');
  const cards = [...document.querySelectorAll('.card')];
  input.addEventListener('input', () => {{
    const q = input.value.toLowerCase();
    cards.forEach(card => {{
      card.style.display = card.dataset.search.includes(q) ? 'block' : 'none';
    }});
  }});
</script>
</body>
</html>
"""


def _card_tile(card: dict[str, Any], link: str) -> str:
    name = str(card.get("name", "unnamed-skill"))
    summary = str(card.get("summary", ""))
    embodiment = card.get("embodiment", {})
    task = card.get("task", {})
    datasets = card.get("datasets", [])
    tags = [
        str(embodiment.get("robot", "robot")) if isinstance(embodiment, dict) else "robot",
        str(task.get("type", "task")) if isinstance(task, dict) else "task",
        f"success {card.get('metrics', {}).get('success_rate', 'n/a')}" if isinstance(card.get("metrics"), dict) else "metrics",
    ]
    search = " ".join([name, summary, str(embodiment), str(task), str(datasets)]).lower().replace('"', "")
    tag_html = "".join(f"<span>{escape(tag)}</span>" for tag in tags)
    return (
        f'<a class="card" href="{escape(link)}" data-search="{escape(search)}">'
        f"<h2>{escape(name)}</h2><p>{escape(summary)}</p><div class=\"meta\">{tag_html}</div></a>"
    )
