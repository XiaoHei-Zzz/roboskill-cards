# RoboSkill Cards Schema 0.1

Schema 0.1 is intentionally small. It describes a robot skill as a reproducible
metadata object rather than an executable controller.

## Required Fields

- `version`: must be `"0.1"`.
- `development_stage`: must be `"0.1"` to make the stage explicit.
- `name`: lowercase slug, for example `pick-and-place`.
- `summary`: one sentence explaining the skill.
- `embodiment`: robot platform and control assumptions.
- `task`: task type and observable task description.
- `inputs`: observation, language, proprioception, or other inputs.
- `outputs`: action space and control rate.
- `datasets`: one or more datasets or logs used for the skill.
- `metrics`: scalar reported metrics.
- `assets`: local demo assets such as SVG, PNG, GIF, or MP4.
- `repro_steps`: commands or notes for reproducing the card artifact.

## Recommended Fields

- `failure_modes`: known ways the skill fails.
- `limitations`: current boundaries or caveats.
- `references`: papers, repos, datasets, or docs.

## Non-Goals for 0.1

- Robot execution.
- Policy training.
- Automatic skill mining.
- Scientific verification of claimed metrics.
- Universal conversion across all simulators and real robot logs.
