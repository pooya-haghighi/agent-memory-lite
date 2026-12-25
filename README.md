# agent-memory-lite

[فارسی](README.fa.md)

**Zero-dependency, local-first long-term memory for AI agents.** One SQLite
file, pure Python standard library, no API key, no vector database, no
network. Keyword search that also understands Persian/Arabic-script text
(Arabic ي/ك, ZWNJ, Persian digits) — the part most memory tools miss.

## Why

Agents forget everything between sessions. The usual fixes are heavy: a
hosted memory API, an embeddings model, a vector database to run. For a
personal agent, a bot, or a prototype, you often just need: store facts,
find the relevant ones later, forget the stale ones. That is exactly this.

## Install

```bash
git clone https://github.com/pooya-haghighi/agent-memory-lite
cd agent-memory-lite
pip install -e .
```

Or without installing: `PYTHONPATH=src python your_script.py`
(Python 3.10+, no dependencies.)

## Quickstart

```python
from agent_memory_lite import MemoryStore

store = MemoryStore("agent-memory.db")   # or ":memory:"
store.add("User prefers tea over coffee", tags=["preference"], importance=0.8)
store.add("کاربر چای سبز دوست دارد", tags=["preference"])

for hit in store.search("tea"):
    print(hit.score, hit.text)

# Arabic ي/ك in the query still matches Persian text:
for hit in store.search("كاربر چاي"):
    print(hit.score, hit.text)

store.forget_older_than(90)   # drop memories older than 90 days
store.prune(1000)             # keep at most 1000, lowest importance goes first
```

## CLI

```bash
python -m agent_memory_lite --db memory.db add "Deploy is Friday 09:00 UTC" --tag work
python -m agent_memory_lite --db memory.db search "deploy friday"
python -m agent_memory_lite --db memory.db list --limit 10
```

## How search ranks (honestly)

Keyword matching with a documented formula — not embeddings:

```
relevance = sum(1 + ln(term frequency)) / sqrt(memory length in tokens)
score     = relevance * (0.7 + 0.3 * importance) * 1 / (1 + age_days / 30)
```

Text is normalized on both sides: case, Latin accents, Arabic ي/ك/ة,
ZWNJ (می‌رود = می رود), Persian/Arabic digits (۹ = 9). Tags filter before
ranking. Export/import is plain JSON.

## Limitations

- **Keyword search, not semantic search.** Synonyms do not match unless
  the same words appear. If you need meaning-based recall, use an
  embeddings store; this is the lightweight layer before that.
- **Single process.** SQLite file locking applies; do not share one file
  between many writers.
- **No automatic extraction.** You decide what is worth remembering;
  there is no LLM summarization inside.
- Search scans stored memories in Python; comfortable for thousands of
  memories, not millions.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python examples/demo.py
```

## License

MIT — see [LICENSE](LICENSE).
