from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

import json
from django.db.models import Q


FilterNode = Dict[str, Any]


@dataclass
class ParsedFilters:
    q: Q | None


def _leaf_to_q(node: FilterNode) -> Q:
    # Leaf example: {"field": "blog__country__code", "op": "eq", "value": "US"}
    field = node["field"]
    op = node.get("op", "eq")

    if op == "eq":
        return Q(**{field: node["value"]})

    raise ValueError(f"Unsupported op: {op}")


def _build_q(node: FilterNode) -> Q:
    """
    Build a Q object from the original JSON-based filter structure:
    {
      "and": [
        {"field": "blog__country__code", "op": "eq", "value": "US"},
        ...
      ]
    }
    """

    if "and" in node:
        children = node["and"]
        q = Q()
        for child in children:
            q &= _build_q(child)
        return q

    if "or" in node:
        children = node["or"]
        q = Q()
        first = True
        for child in children:
            child_q = _build_q(child)
            q = child_q if first else (q | child_q)
            first = False
        return q

    if "not" in node:
        inner = node["not"]
        return ~_build_q(inner)

    # Leaf node
    return _leaf_to_q(node)


def _parse_simple_dsl(expr: str) -> Q:
    """
    Parse a single filter expression of the form:

        eq:field.path:value

    Example:
        "eq:blog__country__code:US"
    """
    expr = expr.strip()
    if not expr:
        raise ValueError("Empty filter expression.")

    parts = expr.split(":", 3)
    if len(parts) < 3:
        raise ValueError(f"Invalid filter expression: {expr!r}")

    op = parts[0]
    field = parts[1]
    # value may contain ':' so we re-join the rest
    value = ":".join(parts[2:])

    if op == "eq":
        return Q(**{field: value})

    raise ValueError(f"Unsupported op in DSL: {op}")


def _parse_dsl(raw: str) -> Q:
    """
    Parse a compact DSL string into a Q object.

    Supported forms:

      - Implicit AND of multiple filters:
          "eq:blog__country__code:US,eq:blog__author_id:1"

      - Explicit AND:
          "and:eq:blog__country__code:US,eq:blog__author_id:1"

      - Explicit OR:
          "or:eq:blog__country__code:US,eq:blog__author_id:1"

      - NOT (unary, can wrap another expression):
          "not:eq:blog__country__code:US"
          "not:and:eq:blog__author_id:1,eq:blog__country__code:US"
    """

    s = raw.strip()
    if not s:
        raise ValueError("Empty filters string.")

    if s.startswith("not:"):
        inner = s[4:]
        inner_q = _parse_dsl(inner)
        return ~inner_q

    logical_op: str | None = None

    if s.startswith("and:"):
        logical_op = "and"
        s = s[4:]
    elif s.startswith("or:"):
        logical_op = "or"
        s = s[3:]
    else:
        # default logical operator when not specified
        logical_op = "and"

    parts = [
        p.strip() for p in s.split(",") if p.strip()
    ]
    if not parts:
        raise ValueError("No filter expressions found in DSL.")

    if logical_op == "and":
        q = Q()
        for part in parts:
            q &= _parse_simple_dsl(part)
        return q

    if logical_op == "or":
        q = Q()
        first = True
        for part in parts:
            child_q = _parse_simple_dsl(part)
            q = child_q if first else (q | child_q)
            first = False
        return q

    raise ValueError(f"Unsupported logical operator in DSL: {logical_op}")


def parse_filters(raw: str | None) -> ParsedFilters:
    """
    Parse the filters query parameter into a ParsedFilters instance.

    Supported formats:

    1) JSON
       Example:
         {"and":[{"field":"blog__country__code","op":"eq","value":"US"}]}

    2) Compact DSL
       Examples:
         "eq:blog__country__code:US"
         "and:eq:blog__country__code:US,eq:blog__author_id:1"
         "or:eq:blog__country__code:US,eq:blog__author_id:1"
         "not:eq:blog__country__code:US"
    """
    
    if not raw:
        return ParsedFilters(q=None)

    raw = raw.strip()
    if not raw:
        return ParsedFilters(q=None)

    # Heuristic: if it looks like JSON, parse as JSON; otherwise treat as DSL.
    if raw.startswith("{") or raw.startswith("["):
        try:
            data: FilterNode = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid filters JSON: {e}")
        q = _build_q(data)
        return ParsedFilters(q=q)

    q = _parse_dsl(raw)
    return ParsedFilters(q=q)
