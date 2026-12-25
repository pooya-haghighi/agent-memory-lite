"""Runnable demo: PYTHONPATH=src python examples/demo.py"""

from agent_memory_lite import MemoryStore


def main() -> None:
    with MemoryStore(":memory:") as store:
        store.add("User prefers tea over coffee in the morning",
                  tags=["preference"], importance=0.8)
        store.add("Deploy window is Friday 09:00 UTC", tags=["work"])
        store.add("کاربر چای سبز دوست دارد و ساعت ۹ بیدار می‌شود",
                  tags=["preference"], importance=0.7)
        store.add("The office coffee machine is broken again", tags=["work"])

        print("== search: coffee ==")
        for hit in store.search("coffee"):
            print(f"  #{hit.id} [{hit.score:.3f}] {hit.text}")

        print("== search with Arabic ي/ك: كاربر چاي ==")
        for hit in store.search("كاربر چاي"):
            print(f"  #{hit.id} [{hit.score:.3f}] {hit.text}")

        print("== tag filter: preference ==")
        for memory in store.list_recent(tag="preference"):
            print(f"  #{memory.id} {memory.text}")

        print(f"total memories: {store.count()}")
        print("export preview:")
        print(store.export_json()[:200], "...")


if __name__ == "__main__":
    main()
