#!/usr/bin/env python
"""
Fuzz all analytics endpoints and try to surface issues.

Usage:
    python test_analytics.py
    python fuzz_analytics.py --base-url http://localhost:8000/api/v1 --verbose
"""

import argparse
import json
import random
from typing import Any, Dict, Optional, Tuple

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fuzz analytics endpoints.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000/api/v1",
        help="Base URL of the API (default: http://127.0.0.1:8000/api/v1)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Request timeout in seconds (default: 5.0)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print all requests, not only problematic ones",
    )
    return parser.parse_args()


def pretty_json_snippet(data: Any, max_len: int = 300) -> str:
    try:
        text = json.dumps(data, indent=2, ensure_ascii=False)
    except TypeError:
        text = str(data)
    if len(text) > max_len:
        return text[:max_len] + "... (truncated)"
    return text


def call_endpoint(
    session: requests.Session,
    base_url: str,
    path: str,
    params: Optional[Dict[str, Any]] = None,
    timeout: float = 5.0,
) -> Tuple[int, bool, Any]:

    params = params or {}
    url = base_url.rstrip("/") + "/" + path.lstrip("/")

    try:
        resp = session.get(url, params=params, timeout=timeout)
    except Exception as e:
        return 0, False, f"Request error: {e}"

    status = resp.status_code
    try:
        data = resp.json()
        return status, True, data
    except ValueError:
        return status, False, resp.text[:300]


def fuzz_blog_views(
    session: requests.Session,
    base_url: str,
    timeout: float,
    verbose: bool,
    stats: Dict[str, int],
) -> None:
    path = "/analytics/blog-views/"

    object_types = [None, "", "country", "user", "blog", "invalid"]
    periods = [None, "", "week", "month", "year", "invalid"]

    filter_cases = [
        None,
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"}]}',
        '{"field":"blog__country__code","op":"ne","value":"US"}',
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"',
        "eq:blog__country__code:US",
        "and:eq:blog__country__code:US,eq:blog__author_id:1",
        "not:eq:blog__country__code:US",
        "or:eq:blog__country__code:US,eq:blog__country__code:GB",
    ]

    for object_type in object_types:
        for period in periods:
            for filters in filter_cases:
                params: Dict[str, Any] = {}
                if object_type is not None:
                    params["object_type"] = object_type
                if period is not None:
                    params["range"] = period
                if filters is not None:
                    params["filters"] = filters

                status, is_json, data = call_endpoint(
                    session, base_url, path, params=params, timeout=timeout
                )

                key = f"blog_views_{status}"
                stats[key] = stats.get(key, 0) + 1

                is_error = (status >= 500) or (not is_json) or (status == 0)

                if verbose or is_error:
                    print("=" * 80)
                    print(f"[BLOG-VIEWS] GET {path}")
                    print(f"Query params: {params}")
                    print(f"Status: {status} | JSON: {is_json}")
                    print("-" * 80)
                    print(pretty_json_snippet(data))
                    print()

                if is_error:
                    print(">>> POSSIBLE ISSUE in /analytics/blog-views/ <<<\n")


def fuzz_top(
    session: requests.Session,
    base_url: str,
    timeout: float,
    verbose: bool,
    stats: Dict[str, int],
) -> None:
    path = "/analytics/top/"

    top_types = [None, "", "user", "country", "blog", "INVALID"]
    periods = [None, "", "week", "month", "year", "invalid"]
    limits = ["10", "0", "-1", "abc", "10000"]

    filter_cases = [
        None,
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"}]}',
        '{"field":"blog__country__code","op":"ne","value":"US"}',
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"',  # invalid JSON
        "eq:blog__country__code:US",
        "and:eq:blog__country__code:US,eq:blog__author_id:1",
    ]

    for top in top_types:
        for period in periods:
            for limit in limits:
                for filters in filter_cases:
           
                    params: Dict[str, Any] = {}
           
                    if top is not None:
                        params["top"] = top
                    if period is not None:
                        params["range"] = period
                    params["limit"] = limit
           
                    if filters is not None:
                        params["filters"] = filters

                    status, is_json, data = call_endpoint(
                        session, base_url, path, params=params, timeout=timeout
                    )

                    key = f"top_{status}"
                    stats[key] = stats.get(key, 0) + 1

                    is_error = (status >= 500) or (not is_json) or (status == 0)

                    if verbose or is_error:
                        print("=" * 80)
                        print(f"[TOP] GET {path}")
                        print(f"Query params: {params}")
                        print(f"Status: {status} | JSON: {is_json}")
                        print("-" * 80)
                        print(pretty_json_snippet(data))
                        print()

                    if is_error:
                        print(">>> POSSIBLE ISSUE in /analytics/top/ <<<\n")


def fuzz_performance(
    session: requests.Session,
    base_url: str,
    timeout: float,
    verbose: bool,
    stats: Dict[str, int],
) -> None:
    path = "/analytics/performance/"

    compares = [None, "", "day", "week", "month", "year", "invalid"]
    author_ids = [None, "1", "abc", "-1", "999999", "0"]

    filter_cases = [
        None,
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"}]}',
        '{"field":"blog__country__code","op":"ne","value":"US"}',
        '{"and":[{"field":"blog__country__code","op":"eq","value":"US"',  # invalid JSON
        "eq:blog__country__code:US",
        "and:eq:blog__country__code:US,eq:blog__author_id:1",
        "not:eq:blog__country__code:US",
    ]

    combinations = []
    for compare in compares:
        for author_id in author_ids:
            for filters in filter_cases:
                combinations.append((compare, author_id, filters))

    random.shuffle(combinations)
    max_tests = min(len(combinations), 80)  # cap to avoid too many requests

    for i in range(max_tests):
        compare, author_id, filters = combinations[i]
        params: Dict[str, Any] = {}
        if compare is not None:
            params["compare"] = compare
        if author_id is not None:
            params["author_id"] = author_id
        if filters is not None:
            params["filters"] = filters

        status, is_json, data = call_endpoint(
            session, base_url, path, params=params, timeout=timeout
        )

        key = f"performance_{status}"
        stats[key] = stats.get(key, 0) + 1

        is_error = (status >= 500) or (not is_json) or (status == 0)

        if verbose or is_error:
            print("=" * 80)
            print(f"[PERFORMANCE] GET {path}")
            print(f"Query params: {params}")
            print(f"Status: {status} | JSON: {is_json}")
            print("-" * 80)
            print(pretty_json_snippet(data))
            print()

        if is_error:
            print(">>> POSSIBLE ISSUE in /analytics/performance/ <<<\n")


def main() -> None:
    args = parse_args()

    session = requests.Session()
    base_url = args.base_url
    timeout = args.timeout
    verbose = args.verbose

    stats: Dict[str, int] = {}

    print("=== Fuzzing /analytics/blog-views/ ===")
    fuzz_blog_views(session, base_url, timeout, verbose, stats)

    print("=== Fuzzing /analytics/top/ ===")
    fuzz_top(session, base_url, timeout, verbose, stats)

    print("=== Fuzzing /analytics/performance/ ===")
    fuzz_performance(session, base_url, timeout, verbose, stats)

    print("\n=== Summary ===")
    for key, count in sorted(stats.items()):
        print(f"{key}: {count}")


if __name__ == "__main__":
    main()
