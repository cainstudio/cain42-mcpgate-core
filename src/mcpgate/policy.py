from __future__ import annotations

import fnmatch
import posixpath
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import unquote

from .message import strict_json

ACTIONS = {"allow", "deny", "require_approval"}


def _load_yaml_or_json(text: str, path: Path) -> dict[str, Any]:
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except Exception as e:
            raise ValueError(
                f"YAML policy {path} requires PyYAML. Install with: pip install cain42-mcpgate-core[yaml]"
            ) from e

        class Strict(yaml.SafeLoader):
            """Refuse repeated keys: YAML would silently keep the last one."""
            def construct_mapping(self, node, deep=False):
                keys = [self.construct_object(key, deep=True) for key, _ in node.value if key.tag != "tag:yaml.org,2002:merge"]
                if any(keys.count(key) > 1 for key in keys):
                    raise ValueError(f"Policy {path} repeats a key")
                return super().construct_mapping(node, deep)

        data = yaml.load(text, Loader=Strict)
    else:
        data = strict_json(text)
    if not isinstance(data, dict):
        raise ValueError("Policy must be a JSON/YAML object")
    return data


def _get_path(obj: Any, dotted: str) -> Any:
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _match_condition(value: Any, cond: dict[str, Any]) -> bool:
    if "equals" in cond and value != cond["equals"]:
        return False
    if "not_equals" in cond and value == cond["not_equals"]:
        return False
    if "in" in cond:
        if value not in cond["in"]:
            return False
    if "not_in" in cond:
        if value in cond["not_in"]:
            return False
    if "starts_with" in cond:
        if not isinstance(value, str) or not value.startswith(str(cond["starts_with"])):
            return False
    if "ends_with" in cond:
        if not isinstance(value, str) or not value.endswith(str(cond["ends_with"])):
            return False
    if "contains" in cond:
        needle = cond["contains"]
        if isinstance(value, str):
            if str(needle) not in value:
                return False
        elif isinstance(value, list):
            if needle not in value:
                return False
        else:
            return False
    if "matches" in cond:
        if not isinstance(value, str) or not fnmatch.fnmatchcase(value, str(cond["matches"])):
            return False
    if "exists" in cond:
        exists = value is not None
        if bool(cond["exists"]) != exists:
            return False
    return True


def _tidy(value: str) -> str:
    """Resolve "." and ".." the way a file server would, keeping a URI scheme and a final slash."""
    scheme, mark, rest = value.partition("://")
    if not mark:
        scheme, rest = "", value
    if not rest:
        return value
    tail = "/" if rest.endswith("/") else ""
    path = posixpath.normpath(rest)
    if path.startswith("//"):
        path = path[1:]
    return scheme + mark + (path if path.endswith("/") else path + tail)


def _spellings(value: str) -> tuple[list[str], bool]:
    """Every form a lenient reader could take a path for, and whether it can be judged as a path."""
    forms = [value]
    current = value
    clean = False
    for _ in range(8):
        following = unquote(unicodedata.normalize("NFKC", current)).replace("\\", "/")
        following = "".join(char for char in following if unicodedata.category(char) != "Cf")  # invisible
        if following == current:
            clean = True
            break
        forms.append(following)
        current = following
    if any(ord(char) < 32 or char in "\x7f\ufffd" for char in current):
        clean = False
    return forms + [_tidy(form) for form in forms], clean


def _leaves(value: Any) -> Iterator[Any]:
    yield value
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from _leaves(item)


def _is_path_condition(cond: dict[str, Any]) -> bool:
    texts = [x for v in cond.values() for x in (v if isinstance(v, list) else [v])]
    return any(isinstance(text, str) and "/" in text for text in texts)


def _fold(value: Any) -> Any:
    if isinstance(value, str):
        return value.casefold()
    if isinstance(value, list):
        return [_fold(item) for item in value]
    return value


def _allows(value: Any, cond: dict[str, Any]) -> bool:
    """A permissive rule applies only if every spelling of the value satisfies it."""
    if not _match_condition(value, cond):
        return False
    if not isinstance(value, str) or not _is_path_condition(cond):
        return True
    forms, clean = _spellings(value)
    return clean and all(_match_condition(form, cond) for form in forms)


def _restricts(value: Any, cond: dict[str, Any]) -> bool:
    """A restrictive rule applies if any spelling, in any letter case, satisfies it."""
    if _match_condition(value, cond):
        return True
    if cond.get("exists") is False:
        return False
    folded = {key: _fold(item) for key, item in cond.items()}
    for leaf in _leaves(value):
        if not isinstance(leaf, str):
            continue
        if any(_match_condition(form, cond) or _match_condition(_fold(form), folded) for form in _spellings(leaf)[0]):
            return True
    return False


@dataclass
class Rule:
    id: str
    tool: str
    action: str
    when: dict[str, dict[str, Any]] = field(default_factory=dict)
    reason: str = ""

    def matches(self, tool_name: str, args: dict[str, Any]) -> bool:
        restrictive = self.action != "allow"
        if not fnmatch.fnmatchcase(tool_name, self.tool) and not (
            restrictive and fnmatch.fnmatchcase(tool_name.casefold(), self.tool.casefold())
        ):
            return False
        applies = _restricts if restrictive else _allows
        payload = {"tool": tool_name, "args": args}
        for key, cond in self.when.items():
            value = _get_path(payload, key)
            if not isinstance(cond, dict) or not applies(value, cond):
                return False
        return True


@dataclass
class Policy:
    version: str
    name: str
    default: str
    rules: list[Rule]
    source: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any], source: str = "") -> "Policy":
        version = str(data.get("version", "1"))
        name = str(data.get("name", "unnamed-policy"))
        default = str(data.get("default", "deny")).lower()
        if default not in ACTIONS:
            raise ValueError(f"Invalid default action: {default}")
        rules: list[Rule] = []
        for i, raw in enumerate(data.get("rules", [])):
            if not isinstance(raw, dict):
                raise ValueError(f"Rule {i} must be an object")
            action = str(raw.get("action", "deny")).lower()
            if action not in ACTIONS:
                raise ValueError(f"Rule {i} has invalid action: {action}")
            rule = Rule(
                id=str(raw.get("id", f"rule-{i+1}")),
                tool=str(raw.get("tool", "*")),
                action=action,
                when=raw.get("when", {}) or {},
                reason=str(raw.get("reason", "")),
            )
            if not isinstance(rule.when, dict):
                raise ValueError(f"Rule {rule.id} 'when' must be an object")
            rules.append(rule)
        return cls(version=version, name=name, default=default, rules=rules, source=source)

    @classmethod
    def load(cls, path: str | Path) -> "Policy":
        p = Path(path)
        data = _load_yaml_or_json(p.read_text(encoding="utf-8"), p)
        return cls.from_dict(data, source=str(p))

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "name": self.name,
            "default": self.default,
            "rules": [
                {"id": r.id, "tool": r.tool, "action": r.action, "when": r.when, "reason": r.reason}
                for r in self.rules
            ],
        }
