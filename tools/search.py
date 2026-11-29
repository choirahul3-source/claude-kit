"""제미나이 검색 도구 (claude-kit, spec_v2 16장) — 구글 검색으로 넓게 찾아 출처와 함께 요약.

  py tools/search.py "질문" [--deep]

  --deep : 더 많이 찾고 길게 정리(시간 더 걸림)

역할(2026-11-30 결정): 찾기는 제미나이, 중요한 출처는 Claude가 직접 열어 확인·정리.
결과 맨 아래 '출처' 목록의 주소를 Claude가 열어 대조한다. 키는 yt.py와 같은 곳(.claude-kit-secrets.env).
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

import yt  # 같은 폴더 — 키·모델 고르기·붐빌 때 다시 하기 공용

PROMPT = """오늘은 {today}. 아래 질문을 구글 검색으로 조사해서 한국어로 답해 줘.
- 맨 위에 한두 줄 결론
- 그다음 핵심 내용 목록 (숫자·날짜·이름은 출처에 나온 그대로, 출처마다 다르면 다르다고 표시)
- 확실하지 않거나 출처가 약한 부분은 '확인 필요'라고 적기
- {depth}
질문: {q}"""


def search(q: str, deep: bool = False) -> dict:
    """{'ok', 'model', 'answer', 'sources': [{'title','url'}], 'queries': [...]} 또는 {'ok': False, 'error'}"""
    from google.genai import types
    key = yt.get_key()
    if not key:
        return {"ok": False, "error": "제미나이 키가 없어요 — kit 페이지 '키·연결'에서 키를 넣어 주세요"}
    q = (q or "").strip()
    if not q:
        return {"ok": False, "error": "찾을 내용을 적어 주세요"}
    depth = ("여러 관점·최신 자료를 충분히 찾아 자세히(표가 도움 되면 표로)" if deep
             else "짧고 핵심만")
    cfg = types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())])
    try:
        m, r = yt._generate(key, PROMPT.format(today=date.today().isoformat(), depth=depth, q=q), cfg, full=True)
    except Exception as e:
        return {"ok": False, "error": yt.friendly(e)}
    sources, queries = [], []
    for c in r.candidates or []:
        gm = getattr(c, "grounding_metadata", None)
        if not gm:
            continue
        queries += list(getattr(gm, "web_search_queries", None) or [])
        for ch in getattr(gm, "grounding_chunks", None) or []:
            w = getattr(ch, "web", None)
            if w and w.uri and all(s["url"] != w.uri for s in sources):
                sources.append({"title": w.title or w.uri, "url": w.uri})
    return {"ok": True, "model": m, "answer": (r.text or "").strip(), "sources": sources, "queries": queries}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="제미나이 검색 (claude-kit)")
    ap.add_argument("question")
    ap.add_argument("--deep", action="store_true", help="더 많이 찾고 길게")
    a = ap.parse_args()
    r = search(a.question, a.deep)
    if not r["ok"]:
        print("실패: " + r["error"])
        sys.exit(1)
    print(r["answer"])
    if r["queries"]:
        print("\n(검색어: " + " · ".join(r["queries"]) + ")")
    print(f"\n## 출처 ({len(r['sources'])}개, 제미나이 {r['model']})")
    for i, s in enumerate(r["sources"], 1):
        print(f"{i}. {s['title']} — {s['url']}")


if __name__ == "__main__":
    main()
