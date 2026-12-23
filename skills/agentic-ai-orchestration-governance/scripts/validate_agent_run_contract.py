#!/usr/bin/env python3
"""Validate a provider-neutral autonomous agent run contract."""
import argparse
import json
import math
import sys
from pathlib import Path

REQUIRED = {
    "agent_name",
    "max_iterations",
    "max_tool_calls",
    "context_budget_tokens",
    "tool_scope",
    "kill_switch",
    "human_escalation_trigger",
    "cost_ceiling_usd",
}
MAX_REASONABLE_ITERATIONS = 500
MAX_REASONABLE_TOOL_CALLS = 2000
MAX_REASONABLE_CONTEXT_TOKENS = 1_000_000


def _positive_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def load(path: Path):
    """Read strict JSON: UTF-8, no duplicate keys, no NaN or Infinity."""
    def pairs(items):
        if len({key for key, _ in items}) != len(items):
            raise ValueError("duplicate keys")
        return dict(items)

    def constant(name):
        raise ValueError(f"{name} is not valid JSON")

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs, parse_constant=constant)


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(data) -> list[str]:
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    errors = []
    missing = sorted(REQUIRED - data.keys())
    if missing:
        errors.append("missing fields: " + ", ".join(missing))

    max_iterations = data.get("max_iterations")
    if not _positive_int(max_iterations):
        errors.append("max_iterations must be a positive integer")
    elif max_iterations > MAX_REASONABLE_ITERATIONS:
        errors.append(f"max_iterations must not exceed {MAX_REASONABLE_ITERATIONS} without explicit override review")

    max_tool_calls = data.get("max_tool_calls")
    if not _positive_int(max_tool_calls):
        errors.append("max_tool_calls must be a positive integer")
    elif max_tool_calls > MAX_REASONABLE_TOOL_CALLS:
        errors.append(f"max_tool_calls must not exceed {MAX_REASONABLE_TOOL_CALLS} without explicit override review")

    context_budget = data.get("context_budget_tokens")
    if not _positive_int(context_budget):
        errors.append("context_budget_tokens must be a positive integer")
    elif context_budget > MAX_REASONABLE_CONTEXT_TOKENS:
        errors.append(f"context_budget_tokens must not exceed {MAX_REASONABLE_CONTEXT_TOKENS} (leave margin below the model limit)")

    tool_scope = data.get("tool_scope")
    if not isinstance(tool_scope, list) or not tool_scope:
        errors.append("tool_scope must be a non-empty list of explicitly named tools")
    elif not all(map(_text, tool_scope)):
        errors.append("tool_scope entries must be non-empty tool names")
    elif any("*" in t or t.strip().lower() in {"all", "any"} for t in tool_scope):
        errors.append("tool_scope must not use wildcard/all-tool grants")

    if data.get("kill_switch") is not True:
        errors.append("kill_switch must be true; every autonomous run needs a tested, externally reachable kill switch")

    if not _text(data.get("human_escalation_trigger")):
        errors.append("human_escalation_trigger must describe when the run stops for human confirmation")

    cost_ceiling = data.get("cost_ceiling_usd")
    if not _number(cost_ceiling) or cost_ceiling <= 0:
        errors.append("cost_ceiling_usd must be a positive number")

    if "agent_name" in data and not _text(data["agent_name"]):
        errors.append("agent_name must be a non-empty string")
    return errors


def validate_delegation(parent, child) -> list[str]:
    """A sub-agent inherits at most the scope and budgets of the agent that delegates to it."""
    errors = [f"parent: {e}" for e in validate(parent)] + [f"child: {e}" for e in validate(child)]
    if errors:
        return errors
    extra = sorted(set(child["tool_scope"]) - set(parent["tool_scope"]))
    if extra:
        errors.append("child tool_scope exceeds the parent: " + ", ".join(extra))
    for field in ("max_iterations", "max_tool_calls", "context_budget_tokens", "cost_ceiling_usd"):
        if child[field] > parent[field]:
            errors.append(f"child {field} exceeds the parent")
    if child["agent_name"].strip() == parent["agent_name"].strip():
        errors.append("an agent must not delegate to itself")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--parent", type=Path, help="Run contract of the delegating agent; checks scope and budgets")
    args = parser.parse_args()
    try:
        data = load(args.manifest)
        parent = load(args.parent) if args.parent else None
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}))
        return 2
    errors = validate_delegation(parent, data) if args.parent else validate(data)
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
