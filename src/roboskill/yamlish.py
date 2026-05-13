"""A tiny YAML subset reader for dependency-free skill cards.

It intentionally supports only the readable subset used by RoboSkill Cards:
indented mappings, lists, quoted strings, numbers, booleans, and inline lists.
For full YAML features, convert the card to JSON or install a richer parser in
your downstream workflow.
"""

from __future__ import annotations

from pathlib import Path
import json
import re
from typing import Any


class YamlishError(ValueError):
    """Raised when a skill card uses unsupported YAML syntax."""


def load_document(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
    else:
        data = parse(text)
    if not isinstance(data, dict):
        raise YamlishError("skill card root must be a mapping")
    return data


def dump_document(data: dict[str, Any]) -> str:
    return _dump_value(data, 0).rstrip() + "\n"


def parse(text: str) -> Any:
    lines = []
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        if "\t" in raw[:indent]:
            raise YamlishError(f"line {number}: tabs are not supported")
        lines.append((number, indent, raw[indent:]))
    if not lines:
        return {}
    value, index = _parse_block(lines, 0, lines[0][1])
    if index != len(lines):
        number, _, content = lines[index]
        raise YamlishError(f"line {number}: unexpected content: {content}")
    return value


def _parse_block(lines: list[tuple[int, int, str]], index: int, indent: int) -> tuple[Any, int]:
    if index >= len(lines):
        return {}, index
    number, current_indent, content = lines[index]
    if current_indent < indent:
        return {}, index
    if current_indent > indent:
        raise YamlishError(f"line {number}: unexpected indentation")
    if content.startswith("- "):
        return _parse_list(lines, index, indent)
    return _parse_mapping(lines, index, indent)


def _parse_mapping(lines: list[tuple[int, int, str]], index: int, indent: int) -> tuple[dict[str, Any], int]:
    result: dict[str, Any] = {}
    while index < len(lines):
        number, current_indent, content = lines[index]
        if current_indent < indent:
            break
        if current_indent > indent:
            raise YamlishError(f"line {number}: unexpected nested mapping line")
        if content.startswith("- "):
            break
        key, rest = _split_key_value(content, number)
        if rest == "":
            if index + 1 < len(lines) and lines[index + 1][1] > indent:
                value, index = _parse_block(lines, index + 1, lines[index + 1][1])
            else:
                value, index = {}, index + 1
        else:
            value = _parse_scalar(rest)
            index += 1
        result[key] = value
    return result, index


def _parse_list(lines: list[tuple[int, int, str]], index: int, indent: int) -> tuple[list[Any], int]:
    result: list[Any] = []
    while index < len(lines):
        number, current_indent, content = lines[index]
        if current_indent < indent:
            break
        if current_indent > indent:
            raise YamlishError(f"line {number}: unexpected list indentation")
        if not content.startswith("- "):
            break
        item = content[2:].strip()
        if item == "":
            if index + 1 >= len(lines) or lines[index + 1][1] <= indent:
                result.append({})
                index += 1
            else:
                value, index = _parse_block(lines, index + 1, lines[index + 1][1])
                result.append(value)
        elif _looks_like_key_value(item):
            key, rest = _split_key_value(item, number)
            value: dict[str, Any] = {key: _parse_scalar(rest) if rest else {}}
            index += 1
            if index < len(lines) and lines[index][1] > indent:
                child, index = _parse_block(lines, index, lines[index][1])
                if isinstance(child, dict):
                    value.update(child)
                else:
                    value[key] = child
            result.append(value)
        else:
            result.append(_parse_scalar(item))
            index += 1
    return result, index


def _split_key_value(content: str, number: int) -> tuple[str, str]:
    if ":" not in content:
        raise YamlishError(f"line {number}: expected 'key: value'")
    key, rest = content.split(":", 1)
    key = key.strip()
    if not key:
        raise YamlishError(f"line {number}: empty key")
    return key, rest.strip()


def _looks_like_key_value(text: str) -> bool:
    return bool(re.match(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:", text))


def _parse_scalar(text: str) -> Any:
    if text in {"null", "Null", "NULL", "~"}:
        return None
    if text in {"true", "True", "TRUE"}:
        return True
    if text in {"false", "False", "FALSE"}:
        return False
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        return text[1:-1]
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part.strip()) for part in inner.split(",")]
    if re.match(r"^-?\d+$", text):
        return int(text)
    if re.match(r"^-?\d+\.\d+$", text):
        return float(text)
    return text


def _dump_value(value: Any, indent: int) -> str:
    pad = " " * indent
    if isinstance(value, dict):
        chunks = []
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                chunks.append(f"{pad}{key}:\n{_dump_value(item, indent + 2)}")
            else:
                chunks.append(f"{pad}{key}: {_format_scalar(item)}")
        return "\n".join(chunks)
    if isinstance(value, list):
        chunks = []
        for item in value:
            if isinstance(item, dict):
                if not item:
                    chunks.append(f"{pad}- {{}}")
                    continue
                first_key, first_value = next(iter(item.items()))
                if isinstance(first_value, (dict, list)):
                    chunks.append(f"{pad}- {first_key}:\n{_dump_value(first_value, indent + 4)}")
                else:
                    chunks.append(f"{pad}- {first_key}: {_format_scalar(first_value)}")
                rest = dict(list(item.items())[1:])
                if rest:
                    chunks.append(_dump_value(rest, indent + 2))
            elif isinstance(item, list):
                chunks.append(f"{pad}-\n{_dump_value(item, indent + 2)}")
            else:
                chunks.append(f"{pad}- {_format_scalar(item)}")
        return "\n".join(chunks)
    return f"{pad}{_format_scalar(value)}"


def _format_scalar(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value)
    if not text or any(ch in text for ch in ":#[]{}") or text.strip() != text:
        return json.dumps(text)
    return text
