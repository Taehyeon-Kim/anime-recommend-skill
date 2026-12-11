#!/usr/bin/env python3
"""Render one step of the anime-recommend flow as a self-contained HTML fragment.

Facts (title, year, episodes, score, poster, streaming sites) come from AniList or Kitsu by id,
and posters are embedded as data: URIs so sandboxed chat surfaces can show them.
An id is an AniList id (154587) or a Kitsu id with a prefix (kitsu:46474).

  python3 cards.py probe                                     # which data source works here
  python3 cards.py taste                                     > taste.html
  python3 cards.py directions --reading "..." \\
      --dir "A|여정의 여운|프리렌|Travel,Iyashikei|154587" \\
      --dir "B|..." --dir "C|..."                             > directions.html
  python3 cards.py picks --title "A 여정의 여운" \\
      --pick "A1|154587|장송의 프리렌|왜 한 줄" --pick ...    > picks-a.html

--page wraps the fragment in a full HTML document; --out writes to a file.
Both work before or after the step name. Standard library only.
"""
import argparse
import base64
import html
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request

ANILIST = "https://graphql.anilist.co"
KITSU = "https://kitsu.io/api/edge/anime"
UA = "anime-recommend-skill"
QUERY = """query ($ids: [Int]) { Page(perPage: 50) { media(id_in: $ids, type: ANIME) {
  id title { romaji english } format episodes seasonYear averageScore genres
  coverImage { large color } externalLinks { site type } } } }"""
FORMATS = {"MOVIE": "영화", "movie": "영화", "special": "스페셜", "SPECIAL": "스페셜", "music": "MV", "MUSIC": "MV"}

CSS = """
#{id}{--bg:var(--card,var(--background,#14151b));--in:var(--background,#191b22);--soft:var(--muted,#1c1e26);--line:var(--border,#2a2c37);--ink:var(--foreground,#f3f3f6);--mute:var(--muted-foreground,#9b9daa);--acc:var(--primary,#9aa6ff);background:var(--bg);color:var(--ink);
 border:1px solid var(--line);border-radius:18px;padding:18px;max-width:720px;
 font:14px/1.55 var(--font-sans,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",Pretendard,system-ui,sans-serif)}
#{id} *{box-sizing:border-box}
#{id} .st{font-size:12px;color:var(--mute);letter-spacing:.02em}#{id} .st b{color:var(--ink)}
#{id} h3{margin:6px 0 4px;font-size:18px;letter-spacing:-.01em}
#{id} .sub{color:var(--mute);margin:0 0 14px}
#{id} .row{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:10px 0}
#{id} .k{width:64px;color:var(--mute);font-size:13px}
#{id} .chip{border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:13px}
#{id} .chip b{margin-right:6px;color:var(--acc)}
#{id} .slot{flex:1;min-width:180px;border:1px dashed var(--line);border-radius:10px;padding:8px 12px;color:var(--mute)}
#{id} .ex{margin-top:14px;padding:10px 12px;border-radius:10px;background:var(--soft);font-size:13px;color:var(--mute)}
#{id} .ex code{color:var(--ink)}
#{id} .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}
#{id} .card{--c:#8b96ff;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--in);display:flex;flex-direction:column}
#{id} .pos{position:relative;aspect-ratio:2/3;background:var(--c)}
#{id} .pos img{width:100%;height:100%;object-fit:cover;display:block}
#{id} .pos:after{content:"";position:absolute;inset:0;background:linear-gradient(to top,var(--in) 3%,transparent 48%)}
#{id} .lab{position:absolute;z-index:1;top:8px;left:8px;background:var(--c);color:#111;font-weight:800;font-size:12px;padding:2px 8px;border-radius:7px}
#{id} .sc{position:absolute;z-index:1;top:8px;right:8px;background:rgba(17,18,23,.8);color:#fff;font-weight:700;font-size:12px;padding:2px 8px;border-radius:7px}
#{id} .bd{position:relative;z-index:1;margin-top:-40px;padding:0 12px 12px;display:flex;flex-direction:column;gap:6px}
#{id} .t{font-weight:700;font-size:15px;line-height:1.3}#{id} .o{color:var(--mute);font-size:11px;margin-top:-4px}
#{id} .m{display:flex;flex-wrap:wrap;gap:4px}#{id} .m span{font-size:11px;color:var(--mute);border:1px solid var(--line);border-radius:5px;padding:0 6px}
#{id} .w{margin:0;font-size:13px}#{id} .w b,#{id} .v b{color:var(--ink);margin-right:5px}
#{id} .v{margin:0;font-size:12px;color:var(--mute)}
#{id} .dir{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}
#{id} .d{--c:#8b96ff;display:flex;gap:10px;border:1px solid var(--line);border-radius:14px;padding:10px;background:var(--in)}
#{id} .d img,#{id} .d .ph{width:54px;height:80px;object-fit:cover;border-radius:8px;background:var(--c);flex:none}
#{id} .d .L{background:var(--c);color:#111;font-weight:800;border-radius:5px;padding:0 5px}#{id} .d .n{font-weight:700}#{id} .d .s{color:var(--mute);font-size:12px}
#{id} .foot{margin-top:12px;color:var(--mute);font-size:12px}#{id} .foot code{color:var(--ink)}
"""

STEPS = ["① 취향", "② 방향", "③ 추천"]


def steps(active: int) -> str:
    parts = [f"<b>{s}</b>" if i == active else s for i, s in enumerate(STEPS)]
    return '<div class="st">' + " ─ ".join(parts) + "</div>"


def http_json(url, body=None, accept="application/json", timeout=30):
    headers = {"User-Agent": UA, "Accept": accept}
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=timeout) as r:
        return json.load(r)


def parse_ref(ref: str):
    """'154587' / 'anilist:154587' -> ('anilist', '154587'); 'kitsu:46474' -> ('kitsu', '46474')."""
    src, _, rid = ref.strip().rpartition(":")
    return (src or "anilist").lower(), rid


def fetch_anilist(ids):
    d = http_json(ANILIST, {"query": QUERY, "variables": {"ids": [int(i) for i in ids]}})
    out = {}
    for m in d["data"]["Page"]["media"]:
        t, c = m.get("title") or {}, m.get("coverImage") or {}
        out[str(m["id"])] = {
            "orig": t.get("english") or t.get("romaji") or "", "format": FORMATS.get(m.get("format"), m.get("format") or ""),
            "episodes": m.get("episodes"), "year": m.get("seasonYear"), "score": m.get("averageScore"),
            "genres": (m.get("genres") or [])[:2], "cover": c.get("large"), "color": c.get("color"),
            "where": [l["site"] for l in m.get("externalLinks") or [] if l.get("type") == "STREAMING"], "source": "AniList"}
    return out


def fetch_kitsu(ids):
    q = urllib.parse.urlencode({"filter[id]": ",".join(ids), "include": "categories,streamingLinks.streamer", "page[limit]": "20"})
    d = http_json(f"{KITSU}?{q}", accept="application/vnd.api+json")
    inc = {(i["type"], i["id"]): i for i in d.get("included", [])}
    out = {}
    for m in d.get("data", []):
        a, rel = m["attributes"], m["relationships"]
        cats = [inc[("categories", x["id"])]["attributes"]["title"] for x in rel["categories"].get("data") or [] if ("categories", x["id"]) in inc]
        where = []
        for x in rel["streamingLinks"].get("data") or []:
            link = inc.get(("streamingLinks", x["id"]))
            sid = ((link or {}).get("relationships", {}).get("streamer", {}).get("data") or {}).get("id")
            name = inc.get(("streamers", sid), {}).get("attributes", {}).get("siteName")
            if name:
                where.append(name)
        titles = a.get("titles") or {}
        score = a.get("averageRating")
        out[m["id"]] = {
            "orig": titles.get("en") or a.get("canonicalTitle") or "", "format": FORMATS.get(a.get("subtype"), a.get("subtype") or ""),
            "episodes": a.get("episodeCount"), "year": (a.get("startDate") or "")[:4] or None,
            "score": round(float(score)) if score else None, "genres": cats[:2],
            "cover": (a.get("posterImage") or {}).get("large"), "color": None, "where": where, "source": "Kitsu"}
    return out


def fetch(refs):
    """refs -> {ref: normalized media}. Missing ids are left out."""
    groups = {}
    for ref in refs:
        src, rid = parse_ref(ref)
        groups.setdefault(src, []).append((ref, rid))
    out = {}
    for src, items in groups.items():
        fn = {"anilist": fetch_anilist, "kitsu": fetch_kitsu}.get(src)
        if not fn:
            raise SystemExit(f"error: unknown source '{src}' (use an AniList id or kitsu:<id>)")
        try:
            got = fn([rid for _, rid in items])
        except urllib.error.HTTPError as err:
            raise SystemExit(f"error: {src} returned HTTP {err.code}. Run `cards.py probe` and use ids from a source marked ok.")
        except OSError as err:
            raise SystemExit(f"error: cannot reach {src} ({err}). Run `cards.py probe`.")
        for ref, rid in items:
            if rid in got:
                out[ref] = got[rid]
    return out


def probe() -> str:
    checks = {
        "anilist": lambda: http_json(ANILIST, {"query": "{Media(id:154587){id}}"}, timeout=12),
        "kitsu": lambda: http_json(f"{KITSU}/46474", accept="application/vnd.api+json", timeout=12),
    }
    lines, use = [], None
    for name, fn in checks.items():
        try:
            fn()
            lines.append(f"{name}: ok")
            use = use or name
        except urllib.error.HTTPError as err:
            lines.append(f"{name}: blocked (HTTP {err.code})")
        except OSError as err:
            lines.append(f"{name}: unreachable ({err.__class__.__name__})")
    hint = {"anilist": "AniList ids", "kitsu": "kitsu:<id> ids (see references/kitsu.md)"}
    lines.append(f"use: {use} — {hint[use]}" if use else "use: none — text cards from memory; mark score and episodes unverified")
    return "\n".join(lines) + "\n"


def poster(url):
    if not url:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
            kind = r.headers.get_content_type() or "image/jpeg"
            return f"data:{kind};base64," + base64.b64encode(r.read()).decode()
    except OSError:
        return ""


def wrap(body: str, page: bool) -> str:
    rid = "ar-" + secrets.token_hex(4)
    frag = f'<div id="{rid}"><style>{CSS.replace("{id}", rid)}</style>{body}</div>'
    if not page:
        return frag
    return ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>애니 추천</title></head>'
            f'<body style="margin:0;padding:8px">{frag}</body></html>')


def e(s) -> str:
    return html.escape(str(s))


def taste() -> str:
    moods = [("A", "잔잔하게"), ("B", "몰입"), ("C", "웃고 싶다"), ("D", "울고 싶다")]
    lengths = [("1", "영화"), ("2", "12화 안팎"), ("3", "상관없음")]
    chip = lambda k, v: f'<span class="chip"><b>{k}</b>{v}</span>'
    return (steps(0) + "<h3>오늘 볼 애니를 찾아볼게요</h3>"
            '<p class="sub">세 가지만 알려주세요.</p>'
            '<div class="row"><span class="k">좋아한 작품</span><span class="slot">최근 재밌게 본 작품 1~3개</span></div>'
            '<div class="row"><span class="k">기분</span>' + "".join(chip(k, v) for k, v in moods) + "</div>"
            '<div class="row"><span class="k">분량</span>' + "".join(chip(k, v) for k, v in lengths) + "</div>"
            '<div class="ex">이렇게 답해 주세요 <code>프리렌, 바이올렛 / D / 2</code></div>')


def directions(reading, dirs) -> str:
    parsed = []
    for d in dirs:
        label, name, basis, tags, *rest = [x.strip() for x in d.split("|")]
        parsed.append((label, name, basis, [t.strip() for t in tags.split(",") if t.strip()], rest[0] if rest and rest[0] else None))
    media = fetch([p[4] for p in parsed if p[4]]) if any(p[4] for p in parsed) else {}
    tiles = []
    for label, name, basis, tags, mid in parsed:
        m = media.get(mid, {})
        color = m.get("color") or "#8b96ff"
        src = poster(m.get("cover"))
        img = f'<img src="{src}" alt="">' if src else '<div class="ph"></div>'
        tiles.append(f'<div class="d" style="--c:{e(color)}">{img}<div><div><span class="L">{e(label)}</span> '
                     f'<span class="n">{e(name)}</span></div><div class="s">{e(basis)}</div>'
                     f'<div class="m" style="margin-top:6px">{"".join(f"<span>{e(t)}</span>" for t in tags)}</div></div></div>')
    return (steps(1) + "<h3>이런 방향으로 골라볼게요</h3>" f'<p class="sub">{e(reading)}</p>'
            f'<div class="dir">{"".join(tiles)}</div>'
            '<div class="foot">고르기 <code>A</code> · <code>B</code> · <code>C</code> · <code>전부</code></div>')


def picks(title, items, footer=True) -> str:
    parsed = []
    for it in items:
        label, mid, shown, why = [x.strip() for x in it.split("|", 3)]
        parsed.append((label, mid, shown, why))
    media = fetch([p[1] for p in parsed])
    cards = []
    for label, mid, shown, why in parsed:
        m = media.get(mid)
        if not m:
            print(f"warning: id {mid} not found, skipped", file=sys.stderr)
            continue
        color = m.get("color") or "#8b96ff"
        src = poster(m.get("cover"))
        fmt = m.get("format") or ""
        eps = f"{fmt} {m['episodes']}화" if m.get("episodes") and fmt != "영화" else fmt
        where = " · ".join(dict.fromkeys(m.get("where") or [])) or f"{m['source']} 참고"
        meta = [x for x in [m.get("year"), eps, *m.get("genres", [])] if x]
        img = f'<img src="{src}" alt="{e(shown)}">' if src else ""
        orig = m.get("orig") or ""
        score = f'<span class="sc">★{m["score"]}</span>' if m.get("score") else ""
        cards.append(f'<div class="card" style="--c:{e(color)}"><div class="pos"><span class="lab">{e(label)}</span>{score}{img}</div>'
                     f'<div class="bd"><div class="t">{e(shown)}</div><div class="o">{e(orig)}</div>'
                     f'<div class="m">{"".join(f"<span>{e(x)}</span>" for x in meta)}</div>'
                     f'<p class="w"><b>왜</b>{e(why)}</p><p class="v"><b>볼 곳</b>{e(where)}</p></div></div>')
    foot = '<div class="foot"><code>A1 봤음 · B2 별로 · A3 더</code> 처럼 답하면 다음 추천에 반영해요</div>' if footer else ""
    return steps(2) + f"<h3>{e(title)}</h3>" + f'<div class="grid">{"".join(cards)}</div>' + foot


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", action="store_true", help="wrap as a full HTML document")
    ap.add_argument("--out", help="write to this file instead of stdout")
    # Same options after the step name; SUPPRESS keeps a value given before it.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--page", action="store_true", default=argparse.SUPPRESS)
    common.add_argument("--out", default=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="step", required=True)
    sub.add_parser("probe", help="check which data source works here")
    sub.add_parser("taste", parents=[common])
    d = sub.add_parser("directions", parents=[common])
    d.add_argument("--reading", required=True, help="taste reading, one line")
    d.add_argument("--dir", action="append", required=True, help="LABEL|name|basis|tag1,tag2|id")
    p = sub.add_parser("picks", parents=[common])
    p.add_argument("--title", required=True)
    p.add_argument("--pick", action="append", required=True, help="LABEL|id|display title|why")
    p.add_argument("--no-footer", action="store_true")
    a = ap.parse_args()
    if a.step == "probe":
        sys.stdout.write(probe())
        return
    if a.step == "taste":
        body = taste()
    elif a.step == "directions":
        body = directions(a.reading, a.dir)
    else:
        body = picks(a.title, a.pick, footer=not a.no_footer)
    out = wrap(body, a.page)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(out)
        print(a.out)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
