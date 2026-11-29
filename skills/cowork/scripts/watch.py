"""cowork 지휘 창 — 터미널 한 칸에서 게시판을 실시간으로 보고, 지시·답을 입력한다. 새 질문·보고가 오면 소리 + 윈도우 알림.

  py .cowork/watch.py

입력 (아래 줄에 치고 Enter):
  그냥 글            → 지시 (조율자에게, 기본 Claude)
  /조율 이름 글      → 그 도구를 조율자로 지시     예) /조율 Antigravity AI 비서 기획
  @이름 글           → 그 도구에게 쪽지           예) @Antigravity 잠깐 멈춰
  /답 번호 글        → 질문 #번호에 답
  /확인 번호         → 보고 #번호 읽음 처리 (번호 없이 → 전부)
  /할일 번호         → 사용자 할 일 끝냄
  /풀기 경로         → 오래된 찜 강제로 풀기
  /q                 → 끝
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "board.json"
BOARD = [sys.executable, str(HERE / "board.py")]
USER = "사용자"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
os.system("")  # 윈도우 콘솔 색·화면 지우기(VT) 켜기

try:
    import msvcrt  # 윈도우: 화면을 새로 그리면서도 입력 받기
except ImportError:
    msvcrt = None

C = {"dim": "\x1b[90m", "b": "\x1b[1m", "r": "\x1b[0m", "y": "\x1b[33m", "g": "\x1b[32m", "red": "\x1b[31m", "c": "\x1b[36m"}


def load() -> dict:
    for _ in range(20):
        try:
            return json.loads(DATA.read_text(encoding="utf-8"))
        except (FileNotFoundError,):
            return {}
        except (ValueError, OSError):
            time.sleep(0.05)
    return {}


def ago(ts: str) -> float:
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return (datetime.now() - datetime.strptime(ts, fmt)).total_seconds()
        except (ValueError, TypeError):
            pass
    return 1e9


def notify(title: str, body: str) -> None:
    """소리 + 윈도우 알림 (실패해도 조용히)"""
    sys.stdout.write("\a")
    if os.name != "nt":
        return
    t = title.replace("'", "''")[:60]
    m = body.replace("'", "''")[:200]
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        f"$t = $x.GetElementsByTagName('text'); $t.Item(0).AppendChild($x.CreateTextNode('{t}')) > $null; $t.Item(1).AppendChild($x.CreateTextNode('{m}')) > $null;"
        "$n = [Windows.UI.Notifications.ToastNotification]::new($x);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe').Show($n)"
    )
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        pass


def agent_line(name: str, s: dict) -> str:
    sec = ago(s.get("last_seen", ""))
    st = s.get("state", "")
    if st == "대기" and sec > 120:
        label, col = "꺼짐? (대기 신호 끊김)", C["red"]
    elif st == "대기":
        label, col = "대기 중 — 지시 오면 깨어남", C["g"]
    elif sec > 1800:
        label, col = f"조용함 {int(sec // 60)}분 — 쉬는 중이면 말 걸어 주세요", C["y"]
    else:
        label, col = "작업 중", C["c"]
    return f"  {col}●{C['r']} {name:<12} {label}  {C['dim']}({s.get('last_seen', '')[11:16]}){C['r']}"


def render(b: dict, buf: str, msg: str) -> str:
    W = 100
    L = [f"{C['b']}cowork 지휘 창{C['r']}  {C['dim']}{datetime.now():%H:%M:%S}  · 그냥 글=지시  @이름 글=쪽지  /답 번호 글  /확인  /할일 번호  /q{C['r']}", "─" * W]
    agents = b.get("agents", {})
    L.append(f"{C['b']}도구{C['r']}")
    for name in sorted(agents):
        if name in ("Tester",):
            continue
        L.append(agent_line(name, agents[name]))
    # 사용자에게 온 것
    mine = [n for n in b.get("notes", []) if n.get("to") == USER and not n.get("read")]
    L.append(f"{C['b']}나에게 온 질문·보고 {C['y']}{len(mine) or ''}{C['r']}")
    for n in mine[-8:]:
        tag = C["y"] + "질문" if n.get("kind") == "질문" else C["g"] + "보고"
        L.append(f"  #{n['id']} {tag}{C['r']} {n['by']}: {n['text']}")
    if not mine:
        L.append(f"  {C['dim']}(없음){C['r']}")
    # 지시
    live = [o for o in b.get("orders", []) if o["status"] not in ("완료", "취소")]
    L.append(f"{C['b']}진행 중인 지시{C['r']}")
    for o in live[-5:]:
        L.append(f"  {o['id']} [{o['status']}] {o['text'][:70]}  {C['dim']}조율 {o['lead']}{C['r']}")
        for t in [t for t in b.get("tasks", []) if t["order"] == o["id"]]:
            col = {"완료": C["g"], "리뷰": C["y"], "진행": C["c"]}.get(t["status"], C["dim"])
            L.append(f"     {col}{t['status']:<3}{C['r']} {t['id']} {t['owner']}: {t['title'][:60]}")
    if not live:
        L.append(f"  {C['dim']}(없음){C['r']}")
    # 잠금
    cl = b.get("claims", [])
    L.append(f"{C['b']}찜{C['r']} {C['dim']}{len(cl)}개{C['r']}")
    for c in cl[-6:]:
        warn = f" {C['red']}⚠ 오래됨{C['r']}" if ago(c["at"]) > 7200 else ""
        L.append(f"  {c['by']:<12} {c['path']}  {C['dim']}{c.get('what', '')[:40]}{C['r']}{warn}")
    # 사용자 할 일
    todo = b.get("user", [])
    if todo:
        L.append(f"{C['b']}내가 할 일{C['r']}")
        for i, u in enumerate(todo, 1):
            L.append(f"  {i}. {u['text']}  {C['dim']}{u['by']}{C['r']}")
    # 최근 쪽지
    L.append(f"{C['b']}최근 쪽지{C['r']}")
    for n in [n for n in b.get("notes", []) if n.get("to") != USER][-5:]:
        to = f"→{n['to']}" if n.get("to") else ""
        L.append(f"  {C['dim']}{n['at'][11:]}{C['r']} {n['by']}{to}: {n['text'][:80]}")
    L.append("─" * W)
    if msg:
        L.append(msg)
    L.append(f"{C['b']}>{C['r']} {buf}")
    return "\x1b[H\x1b[2J" + "\n".join(L)


def run(args: list[str]) -> str:
    r = subprocess.run(BOARD + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (r.stdout + r.stderr).strip().splitlines()[0] if (r.stdout + r.stderr).strip() else ""


def handle(line: str, b: dict) -> str:
    line = line.strip()
    if not line:
        return ""
    if line.startswith("@"):
        name, _, text = line[1:].partition(" ")
        return run(["note", text, "--by", USER, "--to", name]) if text else "쓰는 법: @이름 내용"
    if line.startswith("/"):
        cmd, _, rest = line[1:].partition(" ")
        if cmd in ("q", "끝"):
            raise SystemExit
        if cmd == "답":
            num, _, text = rest.partition(" ")
            return run(["answer", num, text]) if num.isdigit() and text else "쓰는 법: /답 번호 내용"
        if cmd == "조율":
            name, _, text = rest.partition(" ")
            return run(["order", text, "--lead", name]) if text else "쓰는 법: /조율 이름 지시"
        if cmd == "할일":
            return run(["user-done", *rest.split()]) if rest else "쓰는 법: /할일 번호"
        if cmd == "풀기":
            return run(["release", rest, "--by", USER, "--force"]) if rest else "쓰는 법: /풀기 경로"
        if cmd == "확인":
            ids = {int(x) for x in rest.split() if x.isdigit()}
            return mark_read(ids)
        return f"모르는 명령: /{cmd}"
    return run(["order", line, "--by", USER])


def mark_read(ids: set[int]) -> str:
    sys.path.insert(0, str(HERE))
    import board  # 같은 폴더의 board.py (파일 잠금 공유)
    with board.FileLock():
        b = board.load()
        k = 0
        for n in b["notes"]:
            if n.get("to") == USER and not n.get("read") and (not ids or n.get("id") in ids):
                n["read"] = True
                k += 1
        board.save(b)
    return f"✔ {k}개 읽음"


def main():
    buf, msg = "", ""
    seen = {n.get("id") for n in load().get("notes", []) if n.get("to") == USER}
    seen_users = len(load().get("user", []))
    last_mtime, last_draw = 0.0, 0.0
    dirty = True
    while True:
        try:
            mt = DATA.stat().st_mtime if DATA.exists() else 0
        except OSError:
            mt = last_mtime
        b = load() if (mt != last_mtime or dirty or time.time() - last_draw > 5) else None
        if b is not None:
            # 새로 온 질문·보고·할 일 → 알림
            for n in b.get("notes", []):
                if n.get("to") == USER and n.get("id") not in seen:
                    seen.add(n.get("id"))
                    notify(f"cowork {n.get('kind', '쪽지')} — {n.get('by')}", n.get("text", ""))
            if len(b.get("user", [])) > seen_users:
                notify("cowork 내가 할 일", b["user"][-1]["text"])
            seen_users = len(b.get("user", []))
            sys.stdout.write(render(b, buf, msg))
            sys.stdout.flush()
            last_mtime, last_draw, dirty = mt, time.time(), False
        if msvcrt is None:  # 윈도우가 아니면 보기 전용
            time.sleep(2)
            continue
        t_end = time.time() + 0.5
        while time.time() < t_end:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch in ("\r", "\n"):
                    try:
                        msg = handle(buf, load())
                    except SystemExit:
                        print()
                        return
                    buf, dirty = "", True
                elif ch == "\x08":
                    buf, dirty = buf[:-1], True
                elif ch == "\x1b":
                    buf, dirty = "", True
                elif ch in ("\x00", "\xe0"):
                    msvcrt.getwch()  # 방향키 등 무시
                elif ch == "\x03":
                    return
                else:
                    buf += ch
                    sys.stdout.write(ch)
                    sys.stdout.flush()
            else:
                time.sleep(0.05)


if __name__ == "__main__":
    main()
