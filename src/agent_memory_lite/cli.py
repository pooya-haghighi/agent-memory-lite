"""Command line: python -m agent_memory_lite add|search|list."""

from __future__ import annotations

import argparse
import sys

from .store import MemoryStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-memory-lite",
        description="Lightweight local-first memory for AI agents.",
    )
    parser.add_argument(
        "--db", default="agent-memory.db",
        help="SQLite file path (default: agent-memory.db)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="store a memory")
    p_add.add_argument("text")
    p_add.add_argument("--tag", action="append", default=[])
    p_add.add_argument("--importance", type=float, default=0.5)

    p_search = sub.add_parser("search", help="keyword-search memories")
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5)
    p_search.add_argument("--tag", default=None)

    p_list = sub.add_parser("list", help="list recent memories")
    p_list.add_argument("--limit", type=int, default=20)
    p_list.add_argument("--tag", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    with MemoryStore(args.db) as store:
        if args.command == "add":
            memory_id = store.add(
                args.text, tags=args.tag, importance=args.importance
            )
            print(f"stored memory #{memory_id}")
        elif args.command == "search":
            hits = store.search(args.query, limit=args.limit, tag=args.tag)
            if not hits:
                print("no memories matched")
            for hit in hits:
                print(f"#{hit.id} [{hit.score:.3f}] {hit.text}")
        elif args.command == "list":
            memories = store.list_recent(limit=args.limit, tag=args.tag)
            if not memories:
                print("no memories stored")
            for memory in memories:
                tags = ",".join(memory.tags)
                print(f"#{memory.id} {memory.text}" + (f"  ({tags})" if tags else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
