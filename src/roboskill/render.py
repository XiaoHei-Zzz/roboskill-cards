"""HTML and Markdown renderers for skill cards."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any


def render_markdown(card: dict[str, Any]) -> str:
    lines = [
        f"# {card.get('name', 'unnamed-skill')}",
        "",
        str(card.get("summary", "")),
        "",
        f"Schema stage: `{card.get('development_stage', '0.1')}`",
        "",
        "## Task",
        "",
        _mapping_lines(card.get("task", {})),
        "",
        "## Embodiment",
        "",
        _mapping_lines(card.get("embodiment", {})),
        "",
        "## Inputs",
        "",
        _mapping_lines(card.get("inputs", {})),
        "",
        "## Outputs",
        "",
        _mapping_lines(card.get("outputs", {})),
        "",
        "## Metrics",
        "",
        _mapping_lines(card.get("metrics", {})),
        "",
        "## Reproduce",
        "",
    ]
    lines.extend(f"- `{step}`" for step in card.get("repro_steps", []))
    return "\n".join(lines).rstrip() + "\n"


def render_html(card: dict[str, Any], *, source_name: str = "skill.yaml") -> str:
    name = escape(str(card.get("name", "unnamed-skill")))
    summary = escape(str(card.get("summary", "")))
    task = card.get("task", {})
    assets = card.get("assets", {})
    demo = assets.get("demo") if isinstance(assets, dict) else None
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{name} | RoboSkill Card</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #172033;
      --muted: #5d6678;
      --line: #d9deea;
      --paper: #ffffff;
      --soft: #f4f7fb;
      --accent: #14776f;
      --warn: #a65600;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: var(--ink);
      background: #eef2f6;
      line-height: 1.55;
    }}
    .shell {{ max-width: 1120px; margin: 0 auto; padding: 32px 20px 48px; }}
    header {{ display: grid; grid-template-columns: 1.2fr .8fr; gap: 24px; align-items: start; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(32px, 6vw, 64px); line-height: 1; letter-spacing: 0; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; }}
    p {{ margin: 0; }}
    .tagline {{ color: var(--muted); font-size: 18px; max-width: 780px; }}
    .stage {{ display: inline-flex; gap: 8px; align-items: center; margin-top: 18px; padding: 6px 10px; border: 1px solid var(--line); border-radius: 6px; background: var(--paper); font-size: 13px; }}
    .stage strong {{ color: var(--accent); }}
    .demo {{ border: 1px solid var(--line); background: var(--paper); border-radius: 8px; overflow: hidden; min-height: 220px; }}
    .demo img {{ display: block; width: 100%; height: auto; }}
    .demo .empty {{ padding: 28px; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 26px; }}
    section {{ background: var(--paper); border: 1px solid var(--line); border-radius: 8px; padding: 18px; }}
    dl {{ margin: 0; }}
    dt {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
    dd {{ margin: 2px 0 12px; word-break: break-word; }}
    ul {{ margin: 0; padding-left: 18px; }}
    code {{ background: var(--soft); border: 1px solid var(--line); border-radius: 5px; padding: 2px 5px; }}
    .wide {{ grid-column: span 2; }}
    .full {{ grid-column: 1 / -1; }}
    .metric {{ display: flex; justify-content: space-between; border-bottom: 1px solid var(--line); padding: 8px 0; gap: 16px; }}
    .metric:last-child {{ border-bottom: 0; }}
    .source {{ margin-top: 24px; color: var(--muted); font-size: 13px; }}
    @media (max-width: 820px) {{
      header, .grid {{ grid-template-columns: 1fr; }}
      .wide {{ grid-column: auto; }}
    }}
  </style>
</head>
<body>
  <main class="shell">
    <header>
      <div>
        <h1>{name}</h1>
        <p class="tagline">{summary}</p>
        <div class="stage">RoboSkill Cards <strong>0.1</strong> experimental schema</div>
      </div>
      <div class="demo">
        {_render_demo(demo)}
      </div>
    </header>
    <div class="grid">
      <section>{_section_mapping("Task", task)}</section>
      <section>{_section_mapping("Embodiment", card.get("embodiment", {}))}</section>
      <section>{_section_mapping("I/O Contract", {"inputs": card.get("inputs", {}), "outputs": card.get("outputs", {})})}</section>
      <section>{_section_list("Datasets", card.get("datasets", []))}</section>
      <section>{_section_mapping("Metrics", card.get("metrics", {}), metric=True)}</section>
      <section>{_section_list("Failure Modes", card.get("failure_modes", []))}</section>
      <section class="wide">{_section_list("Reproduce", card.get("repro_steps", []), code=True)}</section>
      <section>{_section_list("Limitations", card.get("limitations", []))}</section>
      <section class="full">{_section_list("References", card.get("references", []))}</section>
    </div>
    <p class="source">Rendered from {escape(source_name)}. RoboSkill Cards is currently a 0.1-stage metadata and publishing tool, not a robot execution runtime.</p>
  </main>
</body>
</html>
"""


def write_card_html(card: dict[str, Any], source_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    html = render_html(card, source_name=str(source_path.name))
    output_path.write_text(html, encoding="utf-8")


def _mapping_lines(value: Any) -> str:
    if not isinstance(value, dict):
        return f"- {value}"
    return "\n".join(f"- **{key}**: {item}" for key, item in value.items())


def _render_demo(demo: Any) -> str:
    if isinstance(demo, str) and demo:
        suffix = Path(demo).suffix.lower()
        if suffix in {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}:
            return f'<img src="{escape(demo)}" alt="Skill demo">'
        if suffix in {".mp4", ".webm"}:
            return f'<video src="{escape(demo)}" controls muted playsinline style="width:100%"></video>'
    return '<div class="empty">No demo asset declared.</div>'


def _section_mapping(title: str, value: Any, *, metric: bool = False) -> str:
    body = [f"<h2>{escape(title)}</h2>"]
    if not isinstance(value, dict):
        body.append(f"<p>{escape(str(value))}</p>")
        return "\n".join(body)
    if metric:
        for key, item in value.items():
            body.append(f'<div class="metric"><span>{escape(str(key))}</span><strong>{escape(str(item))}</strong></div>')
        return "\n".join(body)
    body.append("<dl>")
    for key, item in value.items():
        body.append(f"<dt>{escape(str(key))}</dt><dd>{_format_html_value(item)}</dd>")
    body.append("</dl>")
    return "\n".join(body)


def _section_list(title: str, value: Any, *, code: bool = False) -> str:
    body = [f"<h2>{escape(title)}</h2>"]
    if not isinstance(value, list) or not value:
        body.append("<p>Not declared.</p>")
        return "\n".join(body)
    body.append("<ul>")
    for item in value:
        text = escape(str(item))
        if code:
            text = f"<code>{text}</code>"
        body.append(f"<li>{text}</li>")
    body.append("</ul>")
    return "\n".join(body)


def _format_html_value(value: Any) -> str:
    if isinstance(value, dict):
        return "<br>".join(f"{escape(str(k))}: {escape(str(v))}" for k, v in value.items())
    if isinstance(value, list):
        return ", ".join(escape(str(item)) for item in value)
    return escape(str(value))
