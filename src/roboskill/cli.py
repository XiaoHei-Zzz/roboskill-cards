"""Command line interface for RoboSkill Cards."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

from . import __version__, SCHEMA_STAGE
from .gallery import build_gallery
from .render import render_markdown, write_card_html
from .schema import load_card, validate_card
from .yamlish import dump_document


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except BrokenPipeError:
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="roboskill", description="Validate, render, and publish RoboSkill Cards.")
    parser.add_argument("--version", action="version", version=f"roboskill {__version__} (schema {SCHEMA_STAGE})")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create a new skill card folder")
    init.add_argument("name", help="lowercase skill slug, e.g. push-button")
    init.add_argument("--out", default=".", help="output directory")
    init.set_defaults(func=_cmd_init)

    validate = sub.add_parser("validate", help="validate one or more skill cards")
    validate.add_argument("paths", nargs="+", help="skill.yaml files or directories")
    validate.add_argument("--strict", action="store_true", help="treat warnings as errors")
    validate.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    validate.set_defaults(func=_cmd_validate)

    render = sub.add_parser("render", help="render a skill card")
    render.add_argument("path")
    render.add_argument("--out", required=True)
    render.add_argument("--format", choices=["html", "md"], default="html")
    render.set_defaults(func=_cmd_render)

    gallery = sub.add_parser("gallery", help="render a static gallery from a skills directory")
    gallery.add_argument("root")
    gallery.add_argument("--out", required=True)
    gallery.add_argument("--strict", action="store_true")
    gallery.set_defaults(func=_cmd_gallery)

    diff = sub.add_parser("diff", help="compare two skill cards")
    diff.add_argument("old")
    diff.add_argument("new")
    diff.set_defaults(func=_cmd_diff)

    badge = sub.add_parser("badge", help="print a README badge for a skill card")
    badge.add_argument("path")
    badge.set_defaults(func=_cmd_badge)

    report = sub.add_parser("report", help="summarize a skill directory")
    report.add_argument("root")
    report.add_argument("--out")
    report.set_defaults(func=_cmd_report)

    pack = sub.add_parser("pack", help="package a skill card folder as a zip archive")
    pack.add_argument("path")
    pack.add_argument("--out")
    pack.set_defaults(func=_cmd_pack)
    return parser


def _cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.out) / args.name
    target.mkdir(parents=True, exist_ok=True)
    assets = target / "assets"
    assets.mkdir(exist_ok=True)
    card = _starter_card(args.name)
    (target / "skill.yaml").write_text(dump_document(card), encoding="utf-8")
    (assets / "demo.svg").write_text(_starter_svg(args.name), encoding="utf-8")
    print(f"created {target / 'skill.yaml'}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    paths = _expand_card_paths(args.paths)
    results = [validate_card(path, strict=args.strict) for path in paths]
    if args.json:
        print(json.dumps([_result_json(result) for result in results], indent=2))
    else:
        for result in results:
            status = "ok" if result.ok else "failed"
            print(f"{result.path}: {status}")
            for issue in result.issues:
                print(f"  {issue.line()}")
    return 0 if all(result.ok for result in results) else 2


def _cmd_render(args: argparse.Namespace) -> int:
    result = validate_card(args.path)
    if not result.ok:
        for issue in result.issues:
            print(issue.line(), file=sys.stderr)
        return 2
    out = Path(args.out)
    if args.format == "md":
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_markdown(result.card), encoding="utf-8")
    else:
        _copy_assets(result.card, Path(args.path).parent, out.parent)
        write_card_html(result.card, Path(args.path), out)
    print(f"rendered {out}")
    return 0


def _cmd_gallery(args: argparse.Namespace) -> int:
    count, messages = build_gallery(args.root, args.out, strict=args.strict)
    for message in messages:
        print(message, file=sys.stderr)
    print(f"rendered {count} cards to {args.out}")
    return 0 if count else 2


def _cmd_diff(args: argparse.Namespace) -> int:
    old = load_card(args.old)
    new = load_card(args.new)
    lines = []
    for key in sorted(set(old) | set(new)):
        if old.get(key) != new.get(key):
            lines.append(f"{key}: {old.get(key)!r} -> {new.get(key)!r}")
    if not lines:
        print("no card-level changes")
        return 0
    print("\n".join(lines))
    return 1


def _cmd_badge(args: argparse.Namespace) -> int:
    result = validate_card(args.path)
    color = "14776f" if result.ok else "a65600"
    label = "roboskill"
    message = "0.1%20valid" if result.ok else "needs%20fix"
    print(f"![{label}](https://img.shields.io/badge/{label}-{message}-{color})")
    return 0 if result.ok else 2


def _cmd_report(args: argparse.Namespace) -> int:
    paths = _expand_card_paths([args.root])
    results = [validate_card(path) for path in paths]
    valid = [result for result in results if result.ok]
    robots = sorted({
        str(result.card.get("embodiment", {}).get("robot"))
        for result in valid
        if isinstance(result.card.get("embodiment"), dict)
    })
    summary = {
        "schema_stage": SCHEMA_STAGE,
        "cards_total": len(results),
        "cards_valid": len(valid),
        "robots": robots,
        "skills": [str(result.card.get("name")) for result in valid],
    }
    text = json.dumps(summary, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if len(valid) == len(results) else 2


def _cmd_pack(args: argparse.Namespace) -> int:
    card_path = Path(args.path)
    if card_path.is_dir():
        source_dir = card_path
        card_file = source_dir / "skill.yaml"
    else:
        source_dir = card_path.parent
        card_file = card_path
    result = validate_card(card_file)
    if not result.ok:
        for issue in result.issues:
            print(issue.line(), file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else source_dir.with_suffix(".zip")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(source_dir.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(source_dir))
    print(f"packed {out}")
    return 0


def _expand_card_paths(paths: list[str]) -> list[Path]:
    expanded: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            expanded.extend(sorted(path.rglob("skill.yaml")))
            expanded.extend(sorted(path.rglob("skill.yml")))
            expanded.extend(sorted(path.rglob("skill.json")))
        else:
            expanded.append(path)
    return expanded


def _copy_assets(card: dict, source_dir: Path, target_dir: Path) -> None:
    assets = card.get("assets", {})
    if not isinstance(assets, dict):
        return
    for value in assets.values():
        values = value if isinstance(value, list) else [value]
        for rel in values:
            if not isinstance(rel, str):
                continue
            src = source_dir / rel
            dst = target_dir / rel
            if src.exists() and src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)


def _result_json(result) -> dict:
    return {
        "path": str(result.path),
        "ok": result.ok,
        "issues": [issue.__dict__ for issue in result.issues],
    }


def _starter_card(name: str) -> dict:
    return {
        "version": SCHEMA_STAGE,
        "development_stage": SCHEMA_STAGE,
        "name": name,
        "summary": "A reusable robot skill card for an experimental manipulation behavior.",
        "embodiment": {"robot": "franka-panda", "control": "end-effector-delta", "gripper": "parallel-jaw"},
        "task": {"type": "manipulation", "description": "Describe the skill in one observable sentence."},
        "inputs": {"observation": "rgb, depth, proprioception", "language": f"perform {name}"},
        "outputs": {"action": "7d end-effector delta plus gripper command", "rate_hz": 10},
        "datasets": ["local/demo-dataset"],
        "metrics": {"success_rate": 0.0, "episodes": 0},
        "assets": {"demo": "assets/demo.svg"},
        "failure_modes": ["not evaluated yet"],
        "limitations": ["0.1-stage metadata card; not an execution runtime"],
        "references": ["https://github.com/huggingface/lerobot"],
        "repro_steps": ["roboskill validate skill.yaml", "roboskill render skill.yaml --out card.html"],
    }


def _starter_svg(name: str) -> str:
    safe = name.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="520" viewBox="0 0 900 520">
  <rect width="900" height="520" fill="#f4f7fb"/>
  <rect x="54" y="54" width="792" height="412" rx="18" fill="#ffffff" stroke="#d9deea"/>
  <text x="84" y="126" font-family="Segoe UI, Arial" font-size="42" fill="#172033">{safe}</text>
  <text x="84" y="174" font-family="Segoe UI, Arial" font-size="24" fill="#5d6678">RoboSkill Card 0.1</text>
  <circle cx="684" cy="260" r="74" fill="#14776f" opacity="0.16"/>
  <path d="M600 304 L682 220 L760 304" fill="none" stroke="#14776f" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="110" y="248" width="350" height="26" rx="13" fill="#d9deea"/>
  <rect x="110" y="302" width="260" height="26" rx="13" fill="#d9deea"/>
</svg>
"""
