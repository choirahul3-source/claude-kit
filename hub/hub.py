"""kit 관리 페이지 서버 (claude-kit, spec_v2 16장) — 스킬·규약·능력표 보기, 제미나이 키, 유튜브 요약.

  py hub/hub.py [--port 8765] [--open]

이 PC(127.0.0.1)에서만 열린다. 약속(주소·응답 모양)은 hub/API.md.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, JSONResponse

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "tools"))
import yt  # noqa: E402  (tools/yt.py — 키 저장·유튜브 요약 공용)

HOME = Path.home()
PORT = 8765
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def err(msg: str, code: int = 400) -> JSONResponse:
    return JSONResponse({"ok": False, "error": msg}, status_code=code)


@app.middleware("http")
async def only_this_pc(request: Request, call_next):
    """다른 기기·다른 사이트에서 오는 요청 막기 (키를 다루므로)."""
    host = (request.headers.get("host") or "").split(":")[0]
    if request.client and request.client.host not in ("127.0.0.1", "::1") or host not in ("127.0.0.1", "localhost"):
        return err("이 PC에서만 열 수 있어요", 403)
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and origin.split("://")[-1].split(":")[0] not in ("127.0.0.1", "localhost"):
        return err("다른 사이트에서 보낸 요청은 받지 않아요", 403)
    return await call_next(request)


# ── 화면 ────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
def index():
    f = KIT / "hub" / "index.html"
    if f.exists():
        return HTMLResponse(f.read_text(encoding="utf-8"), headers={"Cache-Control": "no-cache"})
    return HTMLResponse("<meta charset=utf-8><p>화면(index.html)이 아직 없어요.</p>")


# ── 정보·스킬·규약·능력표 ────────────────────────────
def front(text: str) -> dict:
    meta = {}
    if text.startswith("---"):
        for line in text.split("---", 2)[1].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta


def skill_dirs() -> list[Path]:
    return sorted(d for d in (KIT / "skills").iterdir() if (d / "SKILL.md").exists())


@app.get("/api/info")
def info():
    try:
        ver = subprocess.run(["git", "-C", str(KIT), "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        ver = ""
    return {"kit": str(KIT), "version": ver, "skills": len(skill_dirs())}


@app.get("/api/skills")
def skills():
    out = []
    for d in skill_dirs():
        m = front((d / "SKILL.md").read_text(encoding="utf-8"))
        link = HOME / ".claude" / "skills" / d.name
        try:
            linked = link.exists() and os.path.realpath(link) == os.path.realpath(d)
        except OSError:
            linked = False
        out.append({"name": m.get("name", d.name), "description": m.get("description", ""),
                    "model": m.get("model", ""), "agy_model": m.get("antigravity_model", ""), "linked": linked})
    return out


@app.get("/api/skills/{name}")
def skill(name: str):
    d = KIT / "skills" / name
    if "/" in name or "\\" in name or ".." in name or not (d / "SKILL.md").exists():
        return err("그런 스킬이 없어요", 404)
    return {"name": name, "text": (d / "SKILL.md").read_text(encoding="utf-8")}


@app.get("/api/rules")
def rules():
    def rd(p: Path) -> str:
        return p.read_text(encoding="utf-8") if p.exists() else ""
    return {"cowork_block": rd(KIT / "skills" / "cowork" / "templates" / "cowork_block.md"),
            "readme": rd(KIT / "README.md")}


@app.get("/api/capabilities")
def capabilities():
    return json.loads((KIT / "capabilities.json").read_text(encoding="utf-8"))


# ── 키 ──────────────────────────────────────────────
@app.get("/api/key")
def key_state():
    k = yt.get_key()
    return {"set": bool(k), "last4": k[-4:] if k else ""}


@app.post("/api/key")
async def key_save(request: Request):
    try:
        k = str((await request.json()).get("key", "")).strip()
    except Exception:
        k = ""
    if len(k) < 20 or any(c.isspace() for c in k):
        return err("키 모양이 아니에요 — 복사한 키 전체를 붙여 넣어 주세요")
    yt.write_secret("GEMINI_API_KEY", k)
    return {"ok": True, "last4": k[-4:]}


@app.delete("/api/key")
def key_delete():
    yt.write_secret("GEMINI_API_KEY", None)
    return {"ok": True}


@app.post("/api/key/test")
async def key_test():
    ok, msg = await run_in_threadpool(yt.test_key, yt.get_key())
    return {"ok": True, "message": msg} if ok else err(msg)


# ── 연결(MCP) ───────────────────────────────────────
def mcp_names(p: Path) -> list[str]:
    try:
        return sorted((json.loads(p.read_text(encoding="utf-8")).get("mcpServers") or {}).keys())
    except Exception:
        return []


@app.get("/api/connections")
def connections():
    return {"claude": mcp_names(HOME / ".claude.json"),
            "antigravity": mcp_names(HOME / ".gemini" / "config" / "mcp_config.json")}


# ── 유튜브 ──────────────────────────────────────────
@app.post("/api/yt")
async def youtube(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    url = str(body.get("url", "")).strip()
    mode = body.get("mode", "auto")
    if not url.startswith(("https://www.youtube.com/", "https://youtube.com/", "https://youtu.be/", "https://m.youtube.com/")):
        return err("유튜브 주소(https://www.youtube.com/… 또는 https://youtu.be/…)를 넣어 주세요")
    if mode not in ("auto", "subs", "video"):
        mode = "auto"
    r = await run_in_threadpool(yt.summarize, url, mode)
    return r if r.get("ok") else err(r.get("error", "요약 실패"))


@app.post("/api/search")
async def gsearch(request: Request):
    import search  # tools/search.py
    try:
        body = await request.json()
    except Exception:
        body = {}
    r = await run_in_threadpool(search.search, str(body.get("q", "")), bool(body.get("deep")))
    return r if r.get("ok") else err(r.get("error", "검색 실패"))


def main() -> None:
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--open", action="store_true", help="브라우저(앱 창)로 열기")
    a = ap.parse_args()
    if a.open:
        import threading
        import webbrowser
        def _open():
            url = f"http://127.0.0.1:{a.port}"
            try:  # 주소창 없는 앱 창(Edge) — 없으면 기본 브라우저
                subprocess.Popen(["cmd", "/c", "start", "", "msedge", f"--app={url}"], shell=False)
            except Exception:
                webbrowser.open(url)
        threading.Timer(1.0, _open).start()
    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
