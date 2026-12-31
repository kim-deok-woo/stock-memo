#!/usr/bin/env python3
"""Sync Notion '① 중요 뉴스' into the JSON embedded in news/index.html.

- Reads the Notion data source with the official API (secret NOTION_TOKEN).
- Skips rows with '보관' checked and rows with an empty date or title.
- Drops sentences that mention personal holdings / accounts.
- Keeps existing items unchanged, except filling empty 'summary' on existing
  columns ('종류' == '칼럼') when the source is not fool.com (or subdomain).
- Skips new columns whose summary is empty (originally or after filtering),
  except fool.com (or subdomain) rows which are added with title/link only.
- Appends only Notion rows that are not on the page yet.
- Does nothing (exit 0) when NOTION_TOKEN is missing.

Local test without a token:
    python3 scripts/sync_news.py --fixture fixture.json --page /tmp/copy.html
Forbidden-word check only:
    python3 scripts/sync_news.py --check-only
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

DATA_SOURCE_ID = "4194f651-3b14-8103-bfbb-000b4de3250c"
NOTION_VERSION = "2025-09-03"
DEFAULT_PAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "news", "index.html")

ALLOWED_FIELDS = (
    "date",
    "title",
    "companies",
    "tags",
    "kind",
    "importance",
    "summary",
    "source",
    "archived",
)
ALLOWED_FIELD_SET = frozenset(ALLOWED_FIELDS)

NEWS_RE = re.compile(r"const NEWS = (\[.*?\n\]);", re.S)

# Sentences containing any of these are dropped (personal holdings / account info).
HOLDING_PATTERNS = [
    r"보유\s*종목", r"보유\s*계좌", r"계좌", r"수익률", r"평가\s*금액", r"평가액",
    r"평단", r"매입\s*단가", r"매수\s*단가", r"보유\s*수량", r"보유\s*비중", r"내\s*비중",
]

# Patterns that must never appear in the embedded news JSON (checked before commit).
FORBIDDEN = [
    ("Grok Bot", r"grok\s*-?\s*bot|그록\s*봇"),
    ("봇 이름", r"소하|마균|승상|육손|장완|사마천|마량|관중|제갈량|강유|간옹|미축|황월영|진복|코난|소교|미부인|채문희|상관완아|위징|포청천|순욱"),
    ("작성자", r"작성자"),
    ("Notion URL", r"notion\.(so|com|site)|notion\.site|app\.notion"),
    ("계좌", r"계좌"),
    ("보유 종목/계좌", r"보유\s*(종목|계좌)"),
    ("수익률", r"수익률"),
    ("평가금액", r"평가\s*금액|평가액"),
    ("수량", r"보유\s*수량|주식\s*수량"),
]


def log(msg):
    print(msg, flush=True)


def load_page(path):
    with open(path, encoding="utf-8") as f:
        html = f.read()
    m = NEWS_RE.search(html)
    if not m:
        raise SystemExit("news/index.html: 'const NEWS = [...]' 블록을 찾지 못했습니다.")
    return html, m, json.loads(m.group(1))


# ---------- Notion ----------

def notion_request(token, cursor=None):
    url = f"https://api.notion.com/v1/data_sources/{DATA_SOURCE_ID}/query"
    body = {"page_size": 100}
    if cursor:
        body["start_cursor"] = cursor
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def plain(prop):
    if not prop:
        return ""
    t = prop.get("type")
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in prop.get(t, []))
    if t == "select":
        return (prop.get("select") or {}).get("name", "") or ""
    if t == "multi_select":
        return [x.get("name", "") for x in prop.get("multi_select", [])]
    if t == "date":
        return ((prop.get("date") or {}).get("start") or "")
    if t == "url":
        return prop.get("url") or ""
    if t == "checkbox":
        return bool(prop.get("checkbox"))
    return ""


def api_rows(token):
    rows, cursor = [], None
    while True:
        data = notion_request(token, cursor)
        for page in data.get("results", []):
            if page.get("archived") or page.get("in_trash"):
                continue
            p = page.get("properties", {})
            companies = plain(p.get("회사"))
            tags = plain(p.get("산업 태그"))
            rows.append({
                "제목": plain(p.get("제목")),
                "date:날짜:start": plain(p.get("날짜")),
                "회사": companies if isinstance(companies, list) else [],
                "산업 태그": tags if isinstance(tags, list) else [],
                "종류": plain(p.get("종류")),
                "중요도": plain(p.get("중요도")),
                "요약": plain(p.get("요약")),
                "출처 URL": plain(p.get("출처 URL")),
                "보관": plain(p.get("보관")),
            })
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
    return rows


def as_list(v):
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x]
    if isinstance(v, str):
        s = v.strip()
        if s.startswith("["):
            try:
                return [str(x) for x in json.loads(s) if x]
            except json.JSONDecodeError:
                pass
        return [s]
    return []


def is_archived(v):
    if isinstance(v, bool):
        return v
    return str(v or "").strip().upper() in ("__YES__", "TRUE", "YES", "1")


# ---------- cleaning ----------

SENT_SPLIT = re.compile(r"(\n+|(?<=[.。])[ \t]+)")


def drop_holding_sentences(text, dropped):
    if not text:
        return text or ""
    parts = SENT_SPLIT.split(text)
    out = []
    i = 0
    while i < len(parts):
        sent = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if sent and any(re.search(p, sent) for p in HOLDING_PATTERNS):
            dropped.append(sent.strip())
        else:
            out.append(sent)
            out.append(sep)
        i += 2
    result = "".join(out)
    # tidy separators left at the ends
    result = re.sub(r"[ \t]+\n", "\n", result).strip()
    return result


def clean_author_word(text):
    # "글 작성자 주장" -> "해당 글의 주장" (same wording already used on the public page)
    return re.sub(r"글\s*작성자", "해당 글의", text or "")


def notion_date(v):
    s = str(v or "").strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else ""


def is_fool_source(url):
    s = (url or "").strip()
    if not s:
        return False
    try:
        parsed = urlparse(s)
    except ValueError:
        return False
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    host = (parsed.hostname or "").rstrip(".").lower()
    return host == "fool.com" or host.endswith(".fool.com")


def clean_summary_text(text, dropped=None):
    buf = dropped if dropped is not None else []
    cleaned = drop_holding_sentences(text or "", buf)
    return clean_author_word(cleaned)


def normalize_item(item):
    return {
        "date": item.get("date", ""),
        "title": item.get("title", ""),
        "companies": as_list(item.get("companies")),
        "tags": as_list(item.get("tags")),
        "kind": (item.get("kind") or "").strip(),
        "importance": (item.get("importance") or "").strip(),
        "summary": item.get("summary") or "",
        "source": (item.get("source") or "").strip(),
        "archived": bool(item.get("archived", False)),
    }


def transform(rows):
    items, dropped_all, skipped = [], [], {"archived": 0, "empty": 0}
    for r in rows:
        if is_archived(r.get("보관")):
            skipped["archived"] += 1
            continue
        title = (r.get("제목") or "").strip()
        date = notion_date(r.get("date:날짜:start"))
        if not title or not date:
            skipped["empty"] += 1
            continue
        dropped = []
        source = (r.get("출처 URL") or "").strip()
        if re.search(r"notion\.(so|com|site)", source, re.I):
            source = ""
        title_clean = clean_author_word(drop_holding_sentences(title, dropped))
        if is_fool_source(source):
            summary = ""
        else:
            summary = clean_summary_text(r.get("요약") or "", dropped)
        for d in dropped:
            dropped_all.append((date, title, d))
        items.append({
            "date": date,
            "title": title_clean,
            "companies": as_list(r.get("회사")),
            "tags": as_list(r.get("산업 태그")),
            "kind": (r.get("종류") or "").strip(),
            "importance": (r.get("중요도") or "").strip(),
            "summary": summary,
            "source": source,
            "archived": False,
        })
    return items, dropped_all, skipped


def key(item):
    return (item.get("date", ""), (item.get("title") or "").strip())


def merge(existing, notion_items):
    """Keep existing items unchanged except filling empty column summaries; add new rows."""
    result = [dict(e) for e in existing]
    existing_idx = {}
    for i, e in enumerate(result):
        existing_idx.setdefault(key(e), i)
    stats = {"filled": 0, "skipped_empty_column": 0}
    added = []
    seen_new = set()
    for n in notion_items:
        k = key(n)
        if k in existing_idx:
            cur = result[existing_idx[k]]
            if is_fool_source(cur.get("source")) or is_fool_source(n.get("source")):
                continue
            if (cur.get("kind") or "").strip() != "칼럼":
                continue
            if (cur.get("summary") or "").strip():
                continue
            cleaned_summary = clean_summary_text(n.get("summary") or "")
            if not cleaned_summary.strip():
                continue
            if forbidden_hits(cleaned_summary):
                continue
            cur["summary"] = cleaned_summary
            stats["filled"] += 1
            continue
        if k in seen_new:
            continue
        item = normalize_item(n)
        if is_fool_source(item["source"]):
            item["summary"] = ""
        else:
            item["summary"] = clean_summary_text(item["summary"])
            if item["kind"] == "칼럼" and not item["summary"].strip():
                stats["skipped_empty_column"] += 1
                continue
        if forbidden_hits(json.dumps(item, ensure_ascii=False)):
            continue
        seen_new.add(k)
        added.append(item)
    # newest date first; within one date keep Notion order, 지면 하이라이트 last
    added.sort(key=lambda n: (tuple(-int(x) for x in n["date"].split("-")), 1 if n["title"].startswith("지면 하이라이트") else 0))
    for n in added:
        pos = len(result)
        for i, e in enumerate(result):
            if e.get("date", "") < n["date"]:
                pos = i
                break
        # if same-date existing items exist, place after them
        last_same = None
        for i, e in enumerate(result):
            if e.get("date") == n["date"]:
                last_same = i
        if last_same is not None:
            pos = last_same + 1
        result.insert(pos, n)
    return result, added, stats


def render(html, m, items):
    dumped = json.dumps(items, ensure_ascii=False, indent=2)
    return html[:m.start(1)] + dumped + html[m.end(1):]


def forbidden_hits(html):
    m = NEWS_RE.search(html)
    blob = m.group(1) if m else html
    hits = []
    for label, pat in FORBIDDEN:
        for mm in re.finditer(pat, blob, re.I):
            s = max(0, mm.start() - 25)
            hits.append((label, blob[s:mm.end() + 25].replace("\n", " ")))
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", default=DEFAULT_PAGE)
    ap.add_argument("--fixture", help="local JSON of Notion rows (connector/SQL shape) instead of the API")
    ap.add_argument("--check-only", action="store_true", help="only run the forbidden-word check")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    html, m, existing = load_page(args.page)

    if args.check_only:
        hits = forbidden_hits(html)
        for label, _ in hits:
            log(f"FORBIDDEN [{label}]")
        log(f"forbidden-word check: {len(hits)} hit(s)")
        return 1 if hits else 0

    if args.fixture:
        with open(args.fixture, encoding="utf-8") as f:
            rows = json.load(f)
        if isinstance(rows, dict):
            rows = rows.get("results", [])
    else:
        token = os.environ.get("NOTION_TOKEN", "").strip()
        if not token:
            log("NOTION_TOKEN이 설정되지 않아 뉴스 동기화를 건너뜁니다. (저장소 Settings > Secrets에 NOTION_TOKEN을 추가하면 동작합니다)")
            return 0
        try:
            rows = api_rows(token)
        except urllib.error.HTTPError as e:
            log(f"Notion API 오류: HTTP {e.code}. 토큰 권한과 DB 공유 설정을 확인하세요. 파일은 바꾸지 않았습니다.")
            return 1

    notion_items, dropped, skipped = transform(rows)
    clean = []
    for n in notion_items:
        labels = sorted({label for label, _ in forbidden_hits(json.dumps(n, ensure_ascii=False))})
        if labels:
            log(f"  ! skipped ({', '.join(labels)}): {n['date']}")
        else:
            clean.append(n)
    notion_items = clean
    merged, added, merge_stats = merge(existing, notion_items)

    log(
        f"Notion rows read: {len(rows)} | skipped archived: {skipped['archived']} "
        f"| skipped empty date/title: {skipped['empty']} "
        f"| skipped empty column: {merge_stats['skipped_empty_column']}"
    )
    log(
        f"existing page items: {len(existing)} | added: {len(added)} "
        f"| filled summaries: {merge_stats['filled']} | result: {len(merged)}"
    )
    for n in added:
        log(f"  + {n['date']} {n['title']}")
    log(f"dropped sentences: {len(dropped)}")

    new_html = render(html, m, merged)
    hits = forbidden_hits(new_html)
    for label, _ in hits:
        log(f"FORBIDDEN [{label}]")
    if hits:
        log("금지 단어가 있어 파일을 바꾸지 않았습니다.")
        return 1

    if new_html == html:
        log("변경 없음.")
        return 0
    if args.dry_run:
        log("dry-run: 파일을 쓰지 않았습니다.")
        return 0
    with open(args.page, "w", encoding="utf-8") as f:
        f.write(new_html)
    log("news/index.html 갱신.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
