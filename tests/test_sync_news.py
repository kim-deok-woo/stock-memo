"""Offline unit tests for scripts/sync_news.py (no network, dummy data only)."""
import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import tempfile
import unittest
from unittest import mock

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_PATH = os.path.join(ROOT_DIR, "scripts", "sync_news.py")
PAGE_PATH = os.path.join(ROOT_DIR, "news", "index.html")

SPEC = importlib.util.spec_from_file_location("sync_news", SCRIPT_PATH)
assert SPEC and SPEC.loader
sync_news = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync_news)


def make_item(**overrides):
    base = {
        "date": "2026-12-30",
        "title": "칼럼 · 예시 저자, 테스트 주제",
        "companies": ["시장 전체"],
        "tags": ["거시"],
        "kind": "칼럼",
        "importance": "중",
        "summary": "",
        "source": "https://example.com/article-1",
        "archived": False,
    }
    base.update(overrides)
    return base


def make_row(**overrides):
    base = {
        "제목": "칼럼 · 예시 저자, 테스트 주제",
        "date:날짜:start": "2026-12-30",
        "회사": ["시장 전체"],
        "산업 태그": ["거시"],
        "종류": "칼럼",
        "중요도": "중",
        "요약": "첫 번째 요약 문장입니다.\n두 번째 요약 문장입니다.",
        "출처 URL": "https://example.com/article-1",
        "보관": False,
    }
    base.update(overrides)
    return base


def write_test_page(tmpdir, items):
    dumped = json.dumps(items, ensure_ascii=False, indent=2) if items else "[\n]"
    html = (
        "<!doctype html><html><head><style>\n"
        ".summary { white-space: pre-line; }\n"
        "</style></head><body><script>\n"
        f"const NEWS = {dumped};\n"
        "</script></body></html>\n"
    )
    path = os.path.join(tmpdir, "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path


class _FakeHttpResponse:
    def __init__(self, payload):
        self._bytes = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class SyncNewsTests(unittest.TestCase):
    def test_backfills_empty_column_summary_only_and_keeps_other_fields(self):
        existing_col = make_item(
            companies=["기존 기업"],
            tags=["기존 태그"],
            importance="상",
            summary="",
            source="https://example.org/original",
            archived=True,
        )
        existing_news = make_item(
            title="일반 기사 예시",
            kind="산업",
            summary="",
            source="https://example.org/news",
        )
        incoming_col = make_item(
            companies=["변경 시도 기업"],
            tags=["변경 시도 태그"],
            importance="하",
            summary="채워질 요약 첫 문장입니다.\n채워질 요약 둘째 문장입니다.",
            source="https://example.org/changed",
            archived=False,
        )
        incoming_news = make_item(
            title="일반 기사 예시",
            kind="산업",
            summary="일반 기사는 채우지 않아야 합니다.",
            source="https://example.org/news",
        )

        before_existing = copy.deepcopy([existing_col, existing_news])
        merged, added, stats = sync_news.merge([existing_col, existing_news], [incoming_col, incoming_news])

        self.assertEqual(added, [])
        self.assertEqual(stats["filled"], 1)
        self.assertEqual(stats["skipped_empty_column"], 0)
        # Caller input must not be mutated.
        self.assertEqual(existing_col, before_existing[0])
        self.assertEqual(merged[0]["summary"], "채워질 요약 첫 문장입니다.\n채워질 요약 둘째 문장입니다.")
        for field in sync_news.ALLOWED_FIELDS:
            if field != "summary":
                self.assertEqual(merged[0][field], before_existing[0][field])
        # Non-column item stays untouched.
        self.assertEqual(merged[1], before_existing[1])

    def test_keeps_existing_non_empty_summary(self):
        existing = [make_item(summary="이미 공개된 요약입니다.")]
        incoming = [make_item(summary="새로 들어온 다른 요약입니다.")]

        merged, added, stats = sync_news.merge(existing, incoming)
        self.assertEqual(added, [])
        self.assertEqual(stats["filled"], 0)
        self.assertEqual(merged[0]["summary"], "이미 공개된 요약입니다.")

    def test_idempotent_across_two_runs_and_logs_counts_only(self):
        secret_summary = "비노출-로그-확인용-요약-문장-XYZ123."
        existing = [make_item(summary="")]
        rows = [make_row(요약=secret_summary)]

        with tempfile.TemporaryDirectory() as tmpdir:
            page_path = write_test_page(tmpdir, existing)
            fixture_path = os.path.join(tmpdir, "fixture.json")
            with open(fixture_path, "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False)

            out1 = io.StringIO()
            with contextlib.redirect_stdout(out1):
                rc1 = sync_news.main(["--fixture", fixture_path, "--page", page_path])
            self.assertEqual(rc1, 0)
            self.assertIn("filled summaries: 1", out1.getvalue())
            self.assertNotIn(secret_summary, out1.getvalue())

            with open(page_path, encoding="utf-8") as f:
                after_run1 = f.read()

            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc2 = sync_news.main(["--fixture", fixture_path, "--page", page_path])
            self.assertEqual(rc2, 0)
            self.assertIn("filled summaries: 0", out2.getvalue())
            self.assertIn("변경 없음.", out2.getvalue())
            self.assertNotIn(secret_summary, out2.getvalue())

            with open(page_path, encoding="utf-8") as f:
                after_run2 = f.read()
            self.assertEqual(after_run1, after_run2)

        # Direct merge() idempotency check
        once, added1, stats1 = sync_news.merge(existing, [make_item(summary=secret_summary)])
        twice, added2, stats2 = sync_news.merge(once, [make_item(summary=secret_summary)])
        self.assertEqual(stats1["filled"], 1)
        self.assertEqual(added1, [])
        self.assertEqual(stats2["filled"], 0)
        self.assertEqual(added2, [])
        self.assertEqual(once, twice)

    def test_skips_new_columns_with_empty_or_filtered_empty_summary(self):
        rows = [
            make_row(제목="칼럼 · 빈 요약", 요약=""),
            make_row(제목="칼럼 · 공백 요약", 요약="   \n  "),
            make_row(제목="칼럼 · 필터 후 빈 요약", 요약="개인 계좌 확인이 필요한 문장입니다."),
            make_row(제목="칼럼 · 정상 요약", 요약="공개 가능한 핵심 요약입니다."),
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            page_path = write_test_page(tmpdir, [])
            fixture_path = os.path.join(tmpdir, "fixture.json")
            with open(fixture_path, "w", encoding="utf-8") as f:
                json.dump(rows, f, ensure_ascii=False)

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = sync_news.main(["--fixture", fixture_path, "--page", page_path])
            self.assertEqual(rc, 0)
            logs = out.getvalue()
            self.assertIn("skipped empty column: 3", logs)
            self.assertNotIn("칼럼 · 빈 요약", logs)
            self.assertNotIn("칼럼 · 공백 요약", logs)
            self.assertNotIn("칼럼 · 필터 후 빈 요약", logs)
            self.assertNotIn("공개 가능한 핵심 요약입니다.", logs)

            _, _, items = sync_news.load_page(page_path)
            self.assertEqual([i["title"] for i in items], ["칼럼 · 정상 요약"])

    def test_fool_domain_exception_vs_lookalike_hosts(self):
        true_fool_urls = [
            "https://fool.com/investing/sample-1",
            "https://www.fool.com/investing/sample-2",
            "https://sub.news.fool.com:443/investing/sample-3",
            "https://www.fool.com./investing/sample-4",
        ]
        fake_fool_urls = [
            "https://notfool.com/article",
            "https://evil-fool.com/article",
            "https://fool.com.evil.example/article",
            "https://example.com/fool.com/article",
            "https://example.com/?ref=www.fool.com",
            "https://fool.com@evil.example/article",
        ]

        for url in true_fool_urls:
            self.assertTrue(sync_news.is_fool_source(url), url)
            # Existing fool.com item must never change.
            existing = [make_item(title="예외 기존", source=url, summary="")]
            incoming = [make_item(title="예외 기존", source=url, summary="들어가면 안 됨")]
            merged, added, stats = sync_news.merge(existing, incoming)
            self.assertEqual(merged[0]["summary"], "")
            self.assertEqual(stats["filled"], 0)
            self.assertEqual(added, [])

            # New fool.com column bypasses empty-column skip and clears summary.
            t_items, _, _ = sync_news.transform([make_row(제목="예외 신규", **{"출처 URL": url, "요약": "요약 제외 대상"})])
            self.assertEqual(t_items[0]["summary"], "")
            merged_new, added_new, stats_new = sync_news.merge([], t_items)
            self.assertEqual(len(added_new), 1)
            self.assertEqual(stats_new["skipped_empty_column"], 0)
            self.assertEqual(merged_new[0]["title"], "예외 신규")
            self.assertEqual(merged_new[0]["source"], url)
            self.assertEqual(merged_new[0]["summary"], "")

        # Existing non-fool item matched against incoming fool.com URL stays unchanged.
        merged_cross, _, stats_cross = sync_news.merge(
            [make_item(title="교차 예외", source="https://example.com/a", summary="")],
            [make_item(title="교차 예외", source="https://www.fool.com/a", summary="제외")],
        )
        self.assertEqual(merged_cross[0]["summary"], "")
        self.assertEqual(stats_cross["filled"], 0)

        for url in fake_fool_urls:
            self.assertFalse(sync_news.is_fool_source(url), url)
            # Fake host behaves like normal source: existing empty column IS filled.
            existing = [make_item(title="가짜 도메인 기존", source=url, summary="")]
            incoming = [make_item(title="가짜 도메인 기존", source=url, summary="정상 채움 요약입니다.")]
            merged, _, stats = sync_news.merge(existing, incoming)
            self.assertEqual(merged[0]["summary"], "정상 채움 요약입니다.")
            self.assertEqual(stats["filled"], 1)

            # New empty column on fake host IS skipped by Rule 2.
            _, added_empty, stats_empty = sync_news.merge(
                [], [make_item(title="가짜 도메인 빈 신규", source=url, summary="")]
            )
            self.assertEqual(added_empty, [])
            self.assertEqual(stats_empty["skipped_empty_column"], 1)

            # New valid column on fake host keeps summary.
            t_items, _, _ = sync_news.transform([make_row(제목="가짜 도메인 신규", **{"출처 URL": url, "요약": "정상 요약."})])
            self.assertEqual(t_items[0]["summary"], "정상 요약.")

    def test_drops_holding_sentences_and_blocks_forbidden_words(self):
        existing = [
            make_item(title="칼럼 · 혼합", summary=""),
            make_item(title="칼럼 · 보유전용", summary=""),
            make_item(title="칼럼 · 금지어", summary=""),
        ]
        incoming = [
            make_item(
                title="칼럼 · 혼합",
                summary="유효한 분석 문장입니다. 개인 계좌에서 수익률 확인. 보유 종목 언급 문장. 두 번째 유효 문장입니다.",
            ),
            make_item(title="칼럼 · 보유전용", summary="개인 계좌 점검 문장입니다."),
            make_item(title="칼럼 · 금지어", summary="작성자 표현이 포함된 금지 문장입니다."),
            make_item(title="칼럼 · 신규금지어", summary="작성자 표현이 포함된 신규 요약입니다."),
        ]

        merged, added, stats = sync_news.merge(existing, incoming)
        self.assertEqual(merged[0]["summary"], "유효한 분석 문장입니다. 두 번째 유효 문장입니다.")
        self.assertEqual(merged[1]["summary"], "")
        self.assertEqual(merged[2]["summary"], "")
        self.assertEqual(added, [])
        self.assertEqual(stats["filled"], 1)

        # Verify main() also blocks forbidden words without modifying page.
        with tempfile.TemporaryDirectory() as tmpdir:
            page_path = write_test_page(tmpdir, [make_item(title="칼럼 · 금지어", summary="")])
            fixture_path = os.path.join(tmpdir, "fixture.json")
            with open(fixture_path, "w", encoding="utf-8") as f:
                json.dump(
                    [make_row(제목="칼럼 · 금지어", 요약="작성자 표현이 남아 있는 요약.")],
                    f,
                    ensure_ascii=False,
                )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = sync_news.main(["--fixture", fixture_path, "--page", page_path])
            self.assertEqual(rc, 0)
            self.assertIn("filled summaries: 0", out.getvalue())
            _, _, items = sync_news.load_page(page_path)
            self.assertEqual(items[0]["summary"], "")

    def test_never_calls_notion_blocks_or_children_endpoints(self):
        called_urls = []
        called_bodies = []
        responses = [
            {
                "results": [
                    {
                        "archived": False,
                        "in_trash": False,
                        "properties": {
                            "제목": {"type": "title", "title": [{"plain_text": "페이지1 항목"}]},
                            "날짜": {"type": "date", "date": {"start": "2026-12-30"}},
                            "회사": {"type": "multi_select", "multi_select": [{"name": "시장 전체"}]},
                            "산업 태그": {"type": "multi_select", "multi_select": []},
                            "종류": {"type": "select", "select": {"name": "칼럼"}},
                            "중요도": {"type": "select", "select": {"name": "중"}},
                            "요약": {"type": "rich_text", "rich_text": [{"plain_text": "더미 요약 1."}]},
                            "출처 URL": {"type": "url", "url": "https://example.com/1"},
                            "보관": {"type": "checkbox", "checkbox": False},
                        },
                    }
                ],
                "has_more": True,
                "next_cursor": "cursor-2",
            },
            {
                "results": [],
                "has_more": False,
                "next_cursor": None,
            },
        ]

        def fake_urlopen(req, timeout=60):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            called_urls.append(url)
            called_bodies.append((req.data or b"").decode("utf-8"))
            idx = len(called_urls) - 1
            return _FakeHttpResponse(responses[idx])

        expected_url = f"https://api.notion.com/v1/data_sources/{sync_news.DATA_SOURCE_ID}/query"
        with mock.patch.object(sync_news.urllib.request, "urlopen", side_effect=fake_urlopen):
            rows = sync_news.api_rows("dummy-token")
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(called_urls), 2)
        for url, body in zip(called_urls, called_bodies):
            self.assertEqual(url, expected_url)
            self.assertRegex(url, r"^https://[^/]+/v1/data_sources/[^/]+/query$")
            self.assertNotIn("blocks", url.lower())
            self.assertNotIn("children", url.lower())
            self.assertNotIn("blocks", body.lower())
            self.assertNotIn("children", body.lower())

        # Also assert through main() using --dry-run and mocked token.
        called_urls.clear()
        called_bodies.clear()
        with tempfile.TemporaryDirectory() as tmpdir:
            page_path = write_test_page(tmpdir, [])
            with (
                mock.patch.dict(os.environ, {"NOTION_TOKEN": "dummy-token"}, clear=False),
                mock.patch.object(sync_news.urllib.request, "urlopen", side_effect=fake_urlopen),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                rc = sync_news.main(["--page", page_path, "--dry-run"])
            self.assertEqual(rc, 0)
            self.assertEqual(len(called_urls), 2)
            for url in called_urls:
                self.assertEqual(url, expected_url)
                self.assertNotIn("blocks", url.lower())
                self.assertNotIn("children", url.lower())

    def test_output_fields_strictly_within_allowed_list(self):
        noisy_row = make_row(
            blocks=["should-not-appear"],
            children=["should-not-appear"],
            extra_field="ignored",
        )
        t_items, _, _ = sync_news.transform([noisy_row])
        for item in t_items:
            self.assertLessEqual(set(item.keys()), sync_news.ALLOWED_FIELD_SET)

        noisy_item = make_item(
            title="칼럼 · 추가 키 제거",
            blocks=["x"],
            children=["y"],
            extra_field="z",
        )
        merged, added, _ = sync_news.merge([], [noisy_item])
        for item in merged + added:
            self.assertLessEqual(set(item.keys()), sync_news.ALLOWED_FIELD_SET)

        # Every item on the real public page must match the allowed fields.
        _, _, page_items = sync_news.load_page(PAGE_PATH)
        for item in page_items:
            self.assertLessEqual(set(item.keys()), sync_news.ALLOWED_FIELD_SET)

    def test_public_news_page_integrity(self):
        html, _, items = sync_news.load_page(PAGE_PATH)
        self.assertEqual(sync_news.forbidden_hits(html), [])
        self.assertRegex(html, re.compile(r"\.summary\s*\{[^}]*white-space:\s*pre-line;", re.S))
        target = [
            it
            for it in items
            if it.get("date") == "2026-12-28"
            and it.get("title") == "스페이스X, 팰컨9 퇴역 계획이 유인 우주비행 경쟁에 미칠 영향"
        ]
        self.assertEqual(len(target), 1)
        self.assertEqual(target[0]["summary"], "")
        self.assertTrue(target[0]["source"].startswith("https://www.fool.com/"))


if __name__ == "__main__":
    unittest.main()
