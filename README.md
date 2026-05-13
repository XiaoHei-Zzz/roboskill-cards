# RoboSkill Cards

[![CI](https://github.com/XiaoHei-Zzz/roboskill-cards/actions/workflows/ci.yml/badge.svg)](https://github.com/XiaoHei-Zzz/roboskill-cards/actions/workflows/ci.yml)
![stage](https://img.shields.io/badge/project_stage-0.1-14776f)
![license](https://img.shields.io/badge/license-MIT-blue)

Model Cards for Robot Skills.

RoboSkill Cards is a 0.1-stage, dependency-free toolkit for describing,
validating, rendering, and sharing reusable robot skills. It helps embodied AI
researchers answer the small questions that make reproduction possible: what
robot was used, what observation and action spaces are assumed, which dataset
backs the skill, what metrics were reported, and how someone can rerun the
example.

![RoboSkill Cards demo](docs/demo.svg)

```bash
python -m roboskill validate examples/skills
python -m roboskill gallery examples/skills --out site
```

## Why

Robot learning projects often ship a mixture of code, videos, datasets, and
tables. A reader can see that a skill exists, but not always what contract it
expects or how transferable the result is. RoboSkill Cards keeps that contract
small and explicit.

The current project is intentionally **0.1**:

- It is a metadata standard, validator, and static publisher.
- It is not a robot execution runtime.
- It does not train policies or verify reported success rates.
- It is designed so LeRobot, ROS2, ManiSkill, and Isaac adapters can be added
  later without bloating the core.

## Install

From a clone:

```bash
conda env create -f environment.yml
conda activate roboskill-cards
python -m pip install -e .
```

For a no-install smoke test:

```bash
$env:PYTHONPATH="src"   # PowerShell
python -m roboskill --version
```

On Linux or macOS:

```bash
PYTHONPATH=src python -m roboskill --version
```

## Quick Start

Create a new card:

```bash
roboskill init push-button --out skills
roboskill validate skills/push-button/skill.yaml
roboskill render skills/push-button/skill.yaml --out skills/push-button/card.html
```

Build a static gallery:

```bash
roboskill gallery examples/skills --out site
```

Open `site/index.html` in a browser to browse all generated cards.

## Skill Card Example

```yaml
version: "0.1"
development_stage: "0.1"
name: push-button
summary: Press a visible button with a parallel-jaw robot arm.
embodiment:
  robot: franka-panda
  control: end-effector-delta
task:
  type: contact-rich manipulation
  description: Move to the button and press until the target activates.
inputs:
  observation: rgb, depth, proprioception
  language: press the red button
outputs:
  action: 7d end-effector delta plus gripper command
datasets:
  - local/push-button-demo
metrics:
  success_rate: 0.86
  episodes: 50
assets:
  demo: assets/demo.svg
repro_steps:
  - roboskill validate skill.yaml
```

## CLI Reference

```text
roboskill init NAME --out skills/
roboskill validate PATH [--strict] [--json]
roboskill render skill.yaml --out card.html [--format html|md]
roboskill gallery skills/ --out site/
roboskill diff old.yaml new.yaml
roboskill badge skill.yaml
roboskill report skills/ [--out summary.json]
roboskill pack skills/push-button --out push-button.zip
```

Exit codes:

- `0`: command succeeded.
- `1`: comparison commands found a meaningful difference.
- `2`: validation or rendering failed.

## Repository Layout

```text
src/roboskill/        Dependency-free CLI, schema validation, renderer, gallery.
examples/skills/      Publishable 0.1 skill cards.
tests/                Unit tests and smoke checks.
docs/schema-0.1.md    Current schema notes and non-goals.
```

## CI

The included GitHub Action validates examples, runs tests, renders one card,
and builds the gallery on Ubuntu with Python 3.10, 3.11, and 3.12.

## Project Status

RoboSkill Cards is currently at **0.1**. The intended use is lightweight,
research-friendly publishing and review of robot skill metadata. Treat cards as
structured claims that still need experiment logs, datasets, and paper context
for scientific evidence.

## Roadmap

- LeRobot import/export helpers.
- ROS2 bag metadata extractor.
- ManiSkill trajectory summary adapter.
- Card-to-paper appendix renderer.
- Community skill gallery template.

