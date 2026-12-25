import time
import unittest

from agent_memory_lite import MemoryStore


class CrudTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(":memory:")

    def tearDown(self):
        self.store.close()

    def test_add_returns_id_and_get_roundtrip(self):
        mid = self.store.add("User prefers tea", tags=["preference"], importance=0.8)
        memory = self.store.get(mid)
        self.assertEqual(memory.text, "User prefers tea")
        self.assertEqual(memory.tags, ["preference"])
        self.assertAlmostEqual(memory.importance, 0.8)

    def test_get_missing_returns_none(self):
        self.assertIsNone(self.store.get(9999))

    def test_delete(self):
        mid = self.store.add("temporary note")
        self.assertTrue(self.store.delete(mid))
        self.assertIsNone(self.store.get(mid))
        self.assertFalse(self.store.delete(mid))

    def test_count(self):
        self.assertEqual(self.store.count(), 0)
        self.store.add("one")
        self.store.add("two")
        self.assertEqual(self.store.count(), 2)

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add("   ")

    def test_importance_range_checked(self):
        with self.assertRaises(ValueError):
            self.store.add("x", importance=1.5)
        with self.assertRaises(ValueError):
            self.store.add("x", importance=-0.1)

    def test_metadata_roundtrip(self):
        mid = self.store.add("fact", metadata={"source": "chat", "turn": 3})
        self.assertEqual(self.store.get(mid).metadata["turn"], 3)

    def test_tags_deduplicated_and_normalized(self):
        mid = self.store.add("fact", tags=["Work", "work", " work "])
        self.assertEqual(self.store.get(mid).tags, ["work"])

    def test_list_recent_newest_first(self):
        self.store.add("first")
        self.store.add("second")
        texts = [m.text for m in self.store.list_recent()]
        self.assertEqual(texts, ["second", "first"])

    def test_list_recent_limit_and_tag(self):
        self.store.add("a", tags=["x"])
        self.store.add("b", tags=["y"])
        self.store.add("c", tags=["x"])
        self.assertEqual(len(self.store.list_recent(limit=2)), 2)
        tagged = [m.text for m in self.store.list_recent(tag="X")]
        self.assertEqual(tagged, ["c", "a"])

    def test_timestamps_are_utc_iso(self):
        mid = self.store.add("now")
        self.assertTrue(self.store.get(mid).created_iso.endswith("+00:00"))


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(":memory:")
        self.store.add("The user loves strong coffee in the morning")
        self.store.add("Coffee shops near the office open at seven")
        self.store.add("The deploy pipeline runs every Friday")

    def tearDown(self):
        self.store.close()

    def test_keyword_search_finds_matches(self):
        hits = self.store.search("coffee")
        self.assertEqual(len(hits), 2)

    def test_no_match_returns_empty(self):
        self.assertEqual(self.store.search("spaceship"), [])

    def test_empty_query_returns_empty(self):
        self.assertEqual(self.store.search("  "), [])

    def test_case_insensitive(self):
        self.assertEqual(len(self.store.search("COFFEE")), 2)

    def test_limit_respected(self):
        self.assertEqual(len(self.store.search("coffee", limit=1)), 1)

    def test_more_term_hits_rank_higher(self):
        store = MemoryStore(":memory:")
        store.add("python and testing and python tooling")
        store.add("python mentioned once in a much longer sentence about cooking dinner tonight")
        hits = store.search("python testing")
        self.assertIn("tooling", hits[0].text)
        store.close()

    def test_importance_breaks_ties(self):
        store = MemoryStore(":memory:")
        store.add("alpha beta", importance=0.1)
        store.add("alpha beta", importance=0.9)
        hits = store.search("alpha")
        self.assertAlmostEqual(hits[0].importance, 0.9)
        store.close()

    def test_tag_filter(self):
        store = MemoryStore(":memory:")
        store.add("deploy on friday", tags=["work"])
        store.add("deploy the tent", tags=["trip"])
        hits = store.search("deploy", tag="work")
        self.assertEqual(len(hits), 1)
        self.assertIn("friday", hits[0].text)
        store.close()

    def test_scores_positive_and_sorted(self):
        hits = self.store.search("coffee morning")
        scores = [h.score for h in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(s > 0 for s in scores))


class PersianSearchTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(":memory:")

    def tearDown(self):
        self.store.close()

    def test_arabic_yeh_kaf_match_persian(self):
        self.store.add("کاربر چای سبز دوست دارد")  # Persian ی/ک
        hits = self.store.search("كاربر چاي")  # Arabic ك/ي
        self.assertEqual(len(hits), 1)

    def test_zwnj_matches_space(self):
        self.store.add("او هر روز به آموزشگاه می‌رود")
        self.assertEqual(len(self.store.search("می رود")), 1)
        self.assertEqual(len(self.store.search("می‌رود")), 1)

    def test_persian_digits_match_ascii(self):
        self.store.add("کلاس ساعت ۹ صبح شروع می‌شود")
        self.assertEqual(len(self.store.search("ساعت 9")), 1)

    def test_persian_tag_filter(self):
        self.store.add("قرار ملاقات فردا", tags=["کاری"])
        self.store.add("قرار خرید", tags=["شخصی"])
        hits = self.store.search("قرار", tag="كاري")  # Arabic ك/ي in tag
        self.assertEqual(len(hits), 1)


class ForgetTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore(":memory:")

    def tearDown(self):
        self.store.close()

    def _backdate(self, mid, days):
        old = time.time() - days * 86400
        self.store._conn.execute(
            "UPDATE memories SET created_at = ? WHERE id = ?", (old, mid)
        )
        self.store._conn.commit()

    def test_forget_older_than(self):
        old = self.store.add("old memory")
        self.store.add("fresh memory")
        self._backdate(old, 40)
        self.assertEqual(self.store.forget_older_than(30), 1)
        self.assertEqual(self.store.count(), 1)

    def test_prune_keeps_most_important(self):
        self.store.add("low", importance=0.1)
        self.store.add("mid", importance=0.5)
        self.store.add("high", importance=0.9)
        self.assertEqual(self.store.prune(2), 1)
        texts = {m.text for m in self.store.list_recent()}
        self.assertEqual(texts, {"mid", "high"})

    def test_prune_noop_when_under_limit(self):
        self.store.add("only")
        self.assertEqual(self.store.prune(10), 0)

    def test_prune_rejects_negative(self):
        with self.assertRaises(ValueError):
            self.store.prune(-1)


class ExportImportTests(unittest.TestCase):
    def test_roundtrip(self):
        source = MemoryStore(":memory:")
        source.add("first fact", tags=["a"], importance=0.7, metadata={"k": 1})
        source.add("دومین خاطره", tags=["ب"])
        payload = source.export_json()

        target = MemoryStore(":memory:")
        self.assertEqual(target.import_json(payload), 2)
        self.assertEqual(target.count(), 2)
        self.assertEqual(len(target.search("خاطره")), 1)
        self.assertEqual(target.list_recent(tag="a")[0].metadata, {"k": 1})
        source.close()
        target.close()

    def test_import_rejects_non_list(self):
        store = MemoryStore(":memory:")
        with self.assertRaises(ValueError):
            store.import_json('{"text": "x"}')
        store.close()


if __name__ == "__main__":
    unittest.main()
