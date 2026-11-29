"""유튜브 요약 도구 (claude-kit, spec_v2 16장) — 기본은 제미나이가 영상을 직접 봄, 안 되면 자막.

  py tools/yt.py <유튜브 주소> [--mode auto|subs|video] [--raw]

  auto  : 제미나이가 영상을 직접 봄(기본, 자막 유무 상관없이) — 키가 없거나 실패하면 자막으로 대신
  subs  : 자막만 (키 없으면 자막 글을 그대로 출력 → 부른 AI가 요약)
  video : 제미나이가 영상(화면·소리)을 직접 봄 — 키 필요
  --raw : 요약하지 않고 자막 글만 출력

키는 사용자 폴더 .claude-kit-secrets.env 의 GEMINI_API_KEY (kit 페이지 '키·연결'에서 저장, git에 안 올라감).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

SECRETS = Path.home() / ".claude-kit-secrets.env"
MODELS = [os.environ.get("GEMINI_MODEL", ""), "gemini-flash-latest", "gemini-2.5-flash"]
PROMPT = ("이 유튜브 영상을 한국어로 요약해 줘. 맨 위에 한 줄 요약, 그다음 핵심 내용 3~7개 목록, "
          "중요한 숫자·이름·단계가 있으면 그대로 적고, 마지막에 '볼 만한 부분'(시간이 있으면 mm:ss). 마크다운으로.")


# ── 키 ──────────────────────────────────────────────
def read_secrets() -> dict:
    out = {}
    if SECRETS.exists():
        for line in SECRETS.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def write_secret(name: str, value: str | None) -> None:
    data = read_secrets()
    if value:
        data[name] = value
    else:
        data.pop(name, None)
    text = "# claude-kit 비밀값 — git에 올리지 않음\n" + "".join(f"{k}={v}\n" for k, v in data.items())
    SECRETS.write_text(text, encoding="utf-8", newline="\n")


def get_key() -> str:
    return os.environ.get("GEMINI_API_KEY") or read_secrets().get("GEMINI_API_KEY", "")


# ── 제미나이 ────────────────────────────────────────
def _client(key: str):
    from google import genai
    return genai.Client(api_key=key)


_best: list[str] = []


def _latest_flash(client) -> list[str]:
    """이 키로 쓸 수 있는 가장 새 'gemini-<번호>-flash' 모델 (모델이 바뀌어도 코드 안 고치게)."""
    if _best:
        return _best
    found = []
    try:
        for m in client.models.list():
            name = (m.name or "").split("/")[-1]
            g = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-flash", name)
            if g and "generateContent" in (getattr(m, "supported_actions", None) or ["generateContent"]):
                found.append((float(g.group(1)), name))
    except Exception:
        pass
    _best.extend(n for _, n in sorted(found, reverse=True)[:2])
    return _best


def _generate(key: str, contents, config=None, full: bool = False):
    """모델 후보를 차례로 시도. (모델 이름, 답 글)"""
    import time
    client = _client(key)
    names = list(dict.fromkeys(x for x in [MODELS[0]] + _latest_flash(client) + MODELS[1:] if x))
    busy = last = None
    for attempt in range(3):  # 붐비면(503) 잠깐 쉬고 다시
        for m in names:
            try:
                r = client.models.generate_content(model=m, contents=contents, config=config)
                return (m, r) if full else (m, (r.text or "").strip())
            except Exception as e:  # 모델이 없거나 붐비면 다음 후보
                s = str(e)
                if "503" in s or "UNAVAILABLE" in s:
                    busy = e
                    continue
                if any(w in s for w in ("404", "NOT_FOUND", "no longer available")):
                    last = e
                    continue
                raise
        if not busy:
            break
        time.sleep(5 * (attempt + 1))
    raise busy or last or RuntimeError("쓸 수 있는 모델이 없어요")


def test_key(key: str) -> tuple[bool, str]:
    if not key:
        return False, "저장된 키가 없어요"
    try:
        m, t = _generate(key, "'좋아요' 한 단어로만 답해 줘.")
        return True, f"사용 가능 — 모델 {m}"
    except Exception as e:
        return False, friendly(e)


def friendly(e: Exception) -> str:
    s = str(e)
    if "API_KEY_INVALID" in s or "API key not valid" in s or "401" in s or "UNAUTHENTICATED" in s:
        return "키가 맞지 않아요 — Google AI Studio(aistudio.google.com)에서 만든 Gemini API 키인지 확인해 주세요"
    if "PERMISSION_DENIED" in s or "403" in s:
        return "이 키로는 Gemini API를 쓸 권한이 없어요 (프로젝트에서 Gemini API 사용 설정 필요)"
    if "503" in s or "UNAVAILABLE" in s:
        return "제미나이가 지금 붐벼요 — 잠시 뒤 다시 해 주세요"
    if "RESOURCE_EXHAUSTED" in s or "429" in s:
        return "무료 사용 한도를 넘었어요 — 잠시 뒤 다시 하거나 결제 설정 필요"
    return "제미나이 호출 실패: " + s[:200]


def gemini_video(url: str, key: str) -> tuple[str, str]:
    from google.genai import types
    contents = types.Content(parts=[types.Part(file_data=types.FileData(file_uri=url)), types.Part(text=PROMPT)])
    return _generate(key, contents)


# ── 자막 ────────────────────────────────────────────
def get_subs(url: str) -> tuple[str, str]:
    """(제목, 자막 글). 자막이 없으면 글은 ''."""
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as y:
        info = y.extract_info(url, download=False)
    title = info.get("title", "")
    for pool in (info.get("subtitles") or {}, info.get("automatic_captions") or {}):
        for lang in ("ko", "ko-KR", "en", "en-US", "en-orig"):
            tracks = pool.get(lang)
            if not tracks:
                continue
            tr = next((t for t in tracks if t.get("ext") == "json3"), None)
            if tr:
                data = json.loads(_fetch(tr["url"]))
                lines = ["".join(s.get("utf8", "") for s in ev.get("segs") or []).strip() for ev in data.get("events", [])]
            else:
                tr = next((t for t in tracks if t.get("ext") == "vtt"), tracks[0])
                lines = [l for l in _fetch(tr["url"]).splitlines()
                         if l and "-->" not in l and not l.startswith(("WEBVTT", "Kind:", "Language:"))]
            text = _dedupe([re.sub(r"<[^>]+>", "", l) for l in lines if l])
            if text:
                return title, text
    return title, ""


def _fetch(u: str) -> str:
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def _dedupe(lines: list[str]) -> str:
    out = []
    for l in lines:
        l = l.strip()
        if l and (not out or out[-1] != l):
            out.append(l)
    return " ".join(out)


# ── 합치기 ──────────────────────────────────────────
def summarize(url: str, mode: str = "auto", raw: bool = False) -> dict:
    """{'ok', 'source', 'title', 'summary' | 'error'}"""
    key = get_key()
    title, subs = ("", "")
    # 기본(auto) = 제미나이가 영상을 직접 봄(자막 유무 상관없이, 2026-11-30 사용자 결정). 키가 없거나 실패하면 자막으로 대신
    if mode == "auto" and key and not raw:
        try:
            m, t = gemini_video(url, key)
            return {"ok": True, "source": f"제미나이({m}, 영상)", "title": title, "summary": t}
        except Exception as e:
            note = friendly(e)
            r = summarize(url, "subs", raw)
            if r.get("ok"):
                r["source"] += f" — 영상 보기 실패({note})로 자막 사용"
                return r
            return {"ok": False, "error": note}
    if mode in ("auto", "subs"):
        try:
            title, subs = get_subs(url)
        except Exception as e:
            if mode == "subs":
                return {"ok": False, "error": "자막을 못 가져왔어요: " + str(e)[:200]}
    if subs and (raw or mode == "subs" and not key):
        return {"ok": True, "source": "자막(요약 전)", "title": title, "summary": subs}
    if subs and key:
        try:
            m, t = _generate(key, PROMPT + "\n\n제목: " + title + "\n자막:\n" + subs[:200000])
            return {"ok": True, "source": f"자막 → 제미나이({m})", "title": title, "summary": t}
        except Exception as e:
            return {"ok": True, "source": "자막(요약 실패: " + friendly(e) + ")", "title": title, "summary": subs}
    if subs:
        return {"ok": True, "source": "자막(요약 전 — 키 없음)", "title": title, "summary": subs}
    if mode == "subs":
        return {"ok": False, "error": "이 영상은 자막이 없어요 — '영상까지' 방식은 제미나이 키가 필요해요"}
    if not key:
        return {"ok": False, "error": "자막이 없고 제미나이 키도 없어요 — kit 페이지 '키·연결'에서 키를 넣어 주세요"}
    try:
        m, t = gemini_video(url, key)
        return {"ok": True, "source": f"제미나이({m}, 영상)", "title": title, "summary": t}
    except Exception as e:
        return {"ok": False, "error": friendly(e)}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="유튜브 요약 (claude-kit)")
    ap.add_argument("url")
    ap.add_argument("--mode", default="auto", choices=["auto", "subs", "video"])
    ap.add_argument("--raw", action="store_true", help="요약 없이 자막 글만")
    a = ap.parse_args()
    r = summarize(a.url, a.mode, a.raw)
    if not r["ok"]:
        print("실패: " + r["error"])
        sys.exit(1)
    print(f"# {r['title']}\n(출처: {r['source']})\n\n{r['summary']}")


if __name__ == "__main__":
    main()
