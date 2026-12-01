"""cowork 게시판 — 여러 AI 도구가 한 프로젝트를 동시에 작업할 때 찜(잠금)·쪽지·완료 기록.

데이터는 .cowork/board.json 하나. 사람이 읽는 .cowork/BOARD.md는 쓸 때마다 다시 만든다(직접 고치지 말 것).
파이썬 표준 라이브러리만 사용. 프로젝트 루트 = 이 파일이 있는 .cowork 폴더의 부모.

  py .cowork/board.py status                                   게시판 보기 (잠금·쪽지·할 일)
  py .cowork/board.py check  <경로...>  --by Claude             고치기 전 확인 (남이 잡았으면 종료코드 1)
  py .cowork/board.py claim  <경로...>  --by Claude --what "무엇"   찜 (남이 잡았으면 실패)
  py .cowork/board.py release <경로...|--all> --by Claude [--note "바뀐 점"]   풀기
  py .cowork/board.py note   "내용" --by Claude [--to Antigravity]  쪽지
  py .cowork/board.py done   "한 일" --by Claude [--files a b]      최근 완료에 기록
  py .cowork/board.py user   "사용자가 할 일" --by Claude           사용자 할 일 추가
  py .cowork/board.py user-done <번호...>                         사용자 할 일 지우기
  py .cowork/board.py inbox  --by Claude                         나에게 온 안 읽은 쪽지 (읽음 처리)
  py .cowork/board.py commit -m "요약" --by Claude <파일...>       그 파일만 git 커밋 (메시지 앞에 [Claude])

경로 규칙: '/'로 끝나거나 폴더면 그 아래 전부를 잡는다. 경로가 아닌 이름(예: "api_spec 53장", "MIGRATIONS 17")도 예약용으로 잡을 수 있다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "board.json"
VIEW = HERE / "BOARD.md"
LOCK = HERE / ".board.lock"
STALE_HOURS = 2
KEEP_NOTES = 40
KEEP_DONE = 15

try:  # 윈도우 콘솔(cp949)에서도 한글·기호가 깨지지 않게
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def age_hours(ts: str) -> float:
    try:
        return (datetime.now() - datetime.strptime(ts, "%Y-%m-%d %H:%M")).total_seconds() / 3600
    except ValueError:
        return 0.0


# ---------- 동시 쓰기 방지 (아주 짧은 파일 잠금) ----------
class FileLock:
    def __enter__(self):
        for _ in range(100):
            try:
                fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - LOCK.stat().st_mtime > 15:  # 죽은 잠금
                        LOCK.unlink()
                        continue
                except FileNotFoundError:
                    continue
                time.sleep(0.1)
        sys.exit("게시판이 다른 도구에 의해 쓰이는 중입니다. 잠시 뒤 다시 실행하세요.")

    def __exit__(self, *a):
        try:
            LOCK.unlink()
        except FileNotFoundError:
            pass


def load() -> dict:
    if DATA.exists():
        b = json.loads(DATA.read_text(encoding="utf-8"))
    else:
        b = {}
    for k in ("claims", "notes", "done", "user"):
        b.setdefault(k, [])
    b.setdefault("seq", 0)
    return b


def save(b: dict) -> None:
    b["notes"] = b["notes"][-KEEP_NOTES:]
    b["done"] = b["done"][-KEEP_DONE:]
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    os.replace(tmp, DATA)
    VIEW.write_text(render(b), encoding="utf-8", newline="\n")


# ---------- 경로 ----------
def norm(p: str) -> str:
    """프로젝트 기준 상대 경로(슬래시). 경로가 아닌 이름은 그대로."""
    s = p.strip().replace("\\", "/")
    exists = (ROOT / s).exists()
    looks_path = exists or (" " not in s and ("/" in s or "." in Path(s).name))
    if not looks_path:
        return s  # "api_spec 53장" 같은 예약 이름
    try:
        full = (ROOT / s).resolve() if not Path(s).is_absolute() else Path(s).resolve()
        rel = full.relative_to(ROOT).as_posix()
    except ValueError:
        rel = s
    if (ROOT / rel).is_dir() and not rel.endswith("/"):
        rel += "/"
    return rel


def overlaps(a: str, b: str) -> bool:
    if a == b:
        return True
    if a.endswith("/") and b.startswith(a):
        return True
    if b.endswith("/") and a.startswith(b):
        return True
    return False


def conflicts(b: dict, paths: list[str], me: str) -> list[dict]:
    out = []
    for c in b["claims"]:
        if c["by"].lower() == me.lower():
            continue
        if any(overlaps(p, c["path"]) for p in paths):
            out.append(c)
    return out


# ---------- 보기 ----------
def render(b: dict) -> str:
    L = ["# BOARD — cowork 게시판 (자동 생성, 직접 고치지 말 것 — `py .cowork/board.py`로만)", "",
         f"마지막 갱신: {now()}", ""]
    if b.get("agents"):
        L.append("## 도구 상태")
        for name, s in b["agents"].items():
            L.append(f"- {name}: {s.get('state', '')} (마지막 신호 {s.get('last_seen', '')})")
        L.append("")
    live = [o for o in b.get("orders", []) if o["status"] not in ("완료", "취소")]
    if live:
        L.append("## 진행 중인 지시")
        for o in live:
            L.append(f"- **{o['id']}** [{o['status']}] {o['text']} (조율 {o['lead']}, {o['at']})")
            for t in [t for t in b.get("tasks", []) if t["order"] == o["id"]]:
                dep = f" ← {', '.join(t['depends'])}" if t["depends"] else ""
                L.append(f"  - {t['id']} [{t['status']}] {t['owner']}: {t['title']}{dep}")
        L.append("")
    L += ["## 작업 중 (잠금)"]
    if b["claims"]:
        L += ["| 경로 | 누가 | 무엇 | 시작 | |", "|---|---|---|---|---|"]
        for c in b["claims"]:
            stale = "⚠ 오래됨 — 사용자에게 확인" if age_hours(c["at"]) > STALE_HOURS else ""
            L.append(f"| `{c['path']}` | {c['by']} | {c.get('what', '')} | {c['at']} | {stale} |")
    else:
        L.append("- (없음)")
    L += ["", "## 쪽지 (최근 순)"]
    if b["notes"]:
        for n in reversed(b["notes"]):
            to = f" → {n['to']}" if n.get("to") else ""
            unread = " (안 읽음)" if n.get("to") and not n.get("read") else ""
            kind = f"[{n['kind']}] " if n.get("kind") and n["kind"] != "쪽지" else ""
            L.append(f"- #{n.get('id', '')} [{n['at']} {n['by']}{to}]{unread} {kind}{n['text']}")
    else:
        L.append("- (없음)")
    L += ["", "## 사용자가 할 일"]
    if b["user"]:
        for i, u in enumerate(b["user"], 1):
            L.append(f"{i}. {u['text']} — {u['by']}, {u['at']}")
    else:
        L.append("- (없음)")
    L += ["", "## 최근 완료"]
    if b["done"]:
        for d in reversed(b["done"]):
            files = f" — {', '.join(d['files'])}" if d.get("files") else ""
            L.append(f"- [{d['at']} {d['by']}] {d['text']}{files}")
    else:
        L.append("- (없음)")
    return "\n".join(L) + "\n"


# ---------- 명령 ----------

INC = ROOT / ".cowork" / "incidents.jsonl"


def _inc_events():
    out = []
    if INC.exists():
        for line in INC.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def _inc_fold():
    """덧붙이기만 한 기록을 처음부터 재생 → 실수별 현재 상태 (중간에 죽어도 안전)"""
    st = {}
    for e in _inc_events():
        i = e.get("id")
        if e["ev"] == "add":
            st[i] = dict(e, count=1, status="열림", recur_at=[])
        elif i in st:
            if e["ev"] == "recur":
                st[i]["count"] += 1
                st[i]["recur_at"].append(e["at"])
            elif e["ev"] == "done":
                st[i].update(status="규칙화", rule=e.get("rule", st[i].get("rule")), landing=e.get("landing", st[i].get("landing")), ref=e.get("ref"))
    return st


def _inc_append(ev):
    INC.parent.mkdir(parents=True, exist_ok=True)
    with INC.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(ev, at=now()), ensure_ascii=False) + "\n")


def inc_candidates():
    """장치로 올릴 후보: 문서에만 적었는데 2번 이상 반복, 또는 아직 규칙 없음"""
    return [v for v in _inc_fold().values()
            if v["status"] == "열림" or (v.get("landing") == "문서" and v["count"] >= 2)]


def cmd_incident(a):
    """실수 기록장: add(새 실수) · recur(또 났다) · done(규칙·장치로 넣음) · list"""
    st = _inc_fold()
    if a.act == "add":
        if not a.id or not a.what:
            sys.exit("incident add <id> --what \"무슨 실수\" [--damage \"손해\"] [--rule \"막는 규칙\"] [--landing 문서|장치]")
        if a.id in st:
            sys.exit(f"{a.id} 이미 있어요 — 또 났으면 `incident recur {a.id}`")
        _inc_append({"ev": "add", "id": a.id, "what": a.what, "damage": a.damage, "rule": a.rule, "landing": a.landing, "by": a.by})
        print(f"✔ 실수 기록: {a.id}")
    elif a.act in ("recur", "done"):
        if a.id not in st:
            sys.exit(f"{a.id} 없음 (`incident list`)")
        ev = {"ev": a.act, "id": a.id, "by": a.by}
        if a.act == "done":
            ev.update(rule=a.rule, landing=a.landing, ref=a.ref)
        _inc_append(ev)
        print(f"✔ {a.id}: {'또 났음 ' + str(st[a.id]['count'] + 1) + '번째' if a.act == 'recur' else '규칙·장치로 넣음'}")
    else:
        rows = list(st.values())
        if not rows:
            print("(실수 기록 없음)")
        for v in rows:
            mark = "⚠ 장치 후보" if v in inc_candidates() else v["status"]
            print(f"- {v['id']} [{mark}] {v['count']}번 · {v['what']} → {v.get('rule') or '(규칙 아직 없음)'} ({v.get('landing') or '-'})")


def cmd_status(a):
    b = load()
    if not DATA.exists() or not VIEW.exists():
        with FileLock():
            save(b)
    print(render(b))
    cand = inc_candidates()
    if cand:
        print("\n⚠ 실수 기록장 — 규칙·장치로 올릴 후보: " + ", ".join(f"{v['id']}({v['count']}번)" for v in cand) + "  → `incident list`")


def cmd_check(a):
    b = load()
    paths = [norm(p) for p in a.paths]
    cs = conflicts(b, paths, a.by)
    if cs:
        for c in cs:
            print(f"✖ 잠김: {c['path']} — {c['by']} ({c.get('what', '')}, {c['at']} 부터). 고치지 말고 쪽지로 요청하세요.")
        sys.exit(1)
    print("✔ 고쳐도 됨: " + ", ".join(paths))


def cmd_claim(a):
    with FileLock():
        b = load()
        paths = [norm(p) for p in a.paths]
        cs = conflicts(b, paths, a.by)
        if cs:
            for c in cs:
                print(f"✖ 이미 잡힘: {c['path']} — {c['by']} ({c.get('what', '')}, {c['at']} 부터)")
            print("찜하지 않았습니다. 쪽지로 요청하거나 다른 일을 먼저 하세요.")
            sys.exit(1)
        for p in paths:
            mine = [c for c in b["claims"] if c["path"] == p and c["by"].lower() == a.by.lower()]
            if mine:
                mine[0]["what"] = a.what or mine[0].get("what", "")
            else:
                b["claims"].append({"path": p, "by": a.by, "what": a.what or "", "at": now()})
        save(b)
    print("✔ 찜: " + ", ".join(paths))


def cmd_release(a):
    with FileLock():
        b = load()
        if a.all:
            gone = [c for c in b["claims"] if c["by"].lower() == a.by.lower()]
        else:
            paths = [norm(p) for p in a.paths]
            gone = [c for c in b["claims"] if c["by"].lower() == a.by.lower() and c["path"] in paths]
            others = [p for p in paths if p not in {c["path"] for c in gone}]
            if others and a.force:
                gone += [c for c in b["claims"] if c["path"] in others]
            elif others:
                print("내 찜이 아니라서 건너뜀(다른 도구 것은 --force, 사용자 확인 뒤에만): " + ", ".join(others))
        b["claims"] = [c for c in b["claims"] if c not in gone]
        if gone:
            text = "풀었음: " + ", ".join(c["path"] for c in gone)
            if a.note:
                text += f" — {a.note}"
            b["notes"].append({"at": now(), "by": a.by, "to": "", "text": text})
        save(b)
    print("✔ 풀기: " + (", ".join(c["path"] for c in gone) or "(없음)"))


def cmd_note(a):
    with FileLock():
        b = load()
        b["seq"] += 1
        b["notes"].append({"id": b["seq"], "at": now(), "by": a.by, "to": a.to or "", "text": a.text, "read": False})
        save(b)
    print("✔ 쪽지 남김")


def cmd_inbox(a):
    with FileLock():
        b = load()
        mine = [n for n in b["notes"] if n.get("to", "").lower() in (a.by.lower(), "all", "모두") and not n.get("read")]
        for n in mine:
            print(f"[{n['at']} {n['by']}] {n['text']}")
            n["read"] = True
        if mine:
            save(b)
    if not mine:
        print("(새 쪽지 없음)")


def cmd_done(a):
    with FileLock():
        b = load()
        b["done"].append({"at": now(), "by": a.by, "text": a.text, "files": a.files or []})
        save(b)
    print("✔ 완료 기록")


def cmd_user(a):
    with FileLock():
        b = load()
        b["user"].append({"at": now(), "by": a.by, "text": a.text})
        save(b)
    print("✔ 사용자 할 일 추가")


def cmd_user_done(a):
    with FileLock():
        b = load()
        idx = sorted({int(i) - 1 for i in a.nums}, reverse=True)
        for i in idx:
            if 0 <= i < len(b["user"]):
                b["user"].pop(i)
        save(b)
    print("✔ 지움")


def cmd_commit(a):
    files = a.files
    if not files:
        sys.exit("커밋할 파일을 적으세요 (git add -A 금지 — 다른 도구의 작업 중 파일이 섞임).")
    b = load()
    held = conflicts(b, [norm(f) for f in files], a.by)
    if held:
        sys.exit("다른 도구가 잡은 파일이 섞여 있습니다: " + ", ".join(c["path"] for c in held))
    msg = a.m if a.m.startswith("[") else f"[{a.by}] {a.m}"
    git = ["git", "-C", str(ROOT)]
    subprocess.run(git + ["add", "--", *files], check=True)
    r = subprocess.run(git + ["commit", "-m", msg, "--", *files])
    sys.exit(r.returncode)


# ---------- v2: 지시·일감·사용자 질문 ----------
CONFIG = HERE / "config.json"
USER = "사용자"


def config() -> dict:
    c = {"lead": "Claude", "agents": ["Claude", "Antigravity"], "review": "big"}
    if CONFIG.exists():
        try:
            c.update(json.loads(CONFIG.read_text(encoding="utf-8")))
        except ValueError:
            pass
    return c


def _note(b: dict, by: str, to: str, text: str, kind: str = "쪽지", ref: str = "") -> dict:
    b["seq"] += 1
    n = {"id": b["seq"], "at": now(), "by": by, "to": to, "text": text, "read": False, "kind": kind}
    if ref:
        n["ref"] = ref
    b["notes"].append(n)
    return n


def _find(items: list, key: str) -> dict | None:
    key = key.upper()
    return next((x for x in items if x["id"].upper() == key), None)


def cmd_order(a):
    """사용자 지시 접수 → 조율자에게 '지시' 쪽지 (조율자가 깨어나 분담표 작성)"""
    cfg = config()
    lead = a.lead or cfg["lead"]
    with FileLock():
        b = load()
        b.setdefault("orders", [])
        oid = f"O-{len(b['orders']) + 1}"
        b["orders"].append({"id": oid, "text": a.text, "at": now(), "by": a.by or USER, "lead": lead, "status": "접수"})
        _note(b, a.by or USER, lead,
              f"[{oid}] 새 지시: {a.text}  → 조율자인 네가 분담표를 만들어 `plan {oid} --task \"담당|제목|범위,범위|먼저 끝날 일감\"` 로 올려",
              kind="지시", ref=oid)
        save(b)
    print(f"✔ 지시 {oid} 접수 → 조율자 {lead}")


def _check_task_spec(spec, agents):
    """분담표 한 줄 검사 — 틀리면 이유(글), 맞으면 None. '|'는 칸 나누기 전용이라 제목·범위에 못 씀"""
    parts = [p.strip() for p in spec.split("|")]
    if len(parts) > 4:
        return f"'|'가 {len(parts) - 1}개예요(최대 3개: 담당|제목|범위|의존). 제목·범위 안의 '|'는 '/'로 바꿔 주세요"
    if len(parts) < 2 or not parts[1]:
        return "제목이 비었어요 (담당|제목|범위|의존)"
    if parts[0].lower() not in {x.lower() for x in agents}:
        return f"담당 '{parts[0]}'을(를) 몰라요 (가능: {', '.join(agents)})"
    if len(parts) == 4:
        bad = [d.strip() for d in parts[3].split(",") if d.strip() and not re.fullmatch(r"T-\d+\.\d+", d.strip(), re.I)]
        if bad:
            return f"의존 칸에는 일감 번호(T-1.1)만 써요: {', '.join(bad)[:80]}"
    return None


def cmd_plan(a):
    """조율자가 일감 등록: --task "담당|제목|범위1,범위2|의존(T-1.1,…)" 여러 번"""
    errs = [f"  {n}번째 --task: {e}" for n, sp in enumerate(a.task, 1) if (e := _check_task_spec(sp, config()["agents"]))]
    if errs:
        sys.exit("✘ 분담표를 받지 않았어요(아무것도 안 바뀜)\n" + "\n".join(errs))
    with FileLock():
        b = load()
        o = _find(b.get("orders", []), a.order)
        if not o:
            sys.exit(f"지시 {a.order} 없음")
        b.setdefault("tasks", [])
        known = {x.lower(): x for x in config()["agents"]}
        new = []
        for i, spec in enumerate(a.task, 1 + sum(1 for t in b["tasks"] if t["order"] == o["id"])):
            parts = [p.strip() for p in spec.split("|")] + ["", "", ""]
            owner = known.get(parts[0].lower(), parts[0])
            t = {"id": f"T-{o['id'][2:]}.{i}", "order": o["id"], "owner": owner, "title": parts[1],
                 "scope": [norm(s) for s in parts[2].split(",") if s.strip()],
                 "depends": [d.strip().upper() for d in parts[3].split(",") if d.strip()],
                 "status": "대기", "at": now()}
            b["tasks"].append(t)
            new.append(t)
        o["status"] = "분담"
        for t in new:
            dep = f" (먼저: {', '.join(t['depends'])})" if t["depends"] else ""
            _note(b, a.by, t["owner"],
                  f"[{t['id']}] 일감: {t['title']} — 범위 {', '.join(t['scope']) or '(정하기)'}{dep}  → `take {t['id']}` 로 맡고 시작",
                  kind="일감", ref=t["id"])
        save(b)
    for t in new:
        print(f"✔ {t['id']} → {t['owner']}: {t['title']}")


def cmd_take(a):
    with FileLock():
        b = load()
        t = _find(b.get("tasks", []), a.task)
        if not t:
            sys.exit(f"일감 {a.task} 없음")
        waiting = [d for d in t["depends"] if (_find(b["tasks"], d) or {}).get("status") != "완료"]
        if waiting and not a.force:
            sys.exit(f"먼저 끝나야 할 일감이 남음: {', '.join(waiting)} (그동안 다른 일감·준비 작업을 하거나 --force)")
        cs = conflicts(b, t["scope"], a.by)
        if cs:
            sys.exit("범위가 다른 도구에 잡혀 있음: " + ", ".join(f"{c['path']}({c['by']})" for c in cs) + " — 쪽지로 조율")
        for p in t["scope"]:
            if not any(c["path"] == p and c["by"].lower() == a.by.lower() for c in b["claims"]):
                b["claims"].append({"path": p, "by": a.by, "what": f"{t['id']} {t['title']}", "at": now()})
        t["owner"], t["status"], t["started"] = a.by, "진행", now()
        o = _find(b["orders"], t["order"])
        if o and o["status"] in ("접수", "분담"):
            o["status"] = "진행"
        save(b)
    print(f"✔ {t['id']} 맡음 — 범위 찜: {', '.join(t['scope']) or '(없음: 고칠 파일은 claim 하세요)'}")


def _order_check_done(b: dict, oid: str, by: str) -> None:
    ts = [t for t in b["tasks"] if t["order"] == oid]
    o = _find(b["orders"], oid)
    if o and ts and all(t["status"] == "완료" for t in ts) and o["status"] != "완료":
        o["status"] = "마무리"
        _note(b, "cowork", o["lead"], f"[{oid}] 모든 일감 완료 → 조율자는 기록·사용자 보고(`report`) 후 `close {oid}`", kind="지시", ref=oid)


def _precheck_files(files):
    """토큰 0 자동 검사 — (거절 목록, 경고 목록). 문법·JSON·충돌 표시·인코딩·.bat ASCII·줄바꿈 통째 바뀜"""
    import shutil
    bad, warn = [], []
    for f in files or []:
        p = (ROOT / f)
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        raw = p.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            bad.append(f"{f}: UTF-8로 안 읽혀요(한글 깨짐·cp949 저장 의심)")
            continue
        if "�" in text:
            bad.append(f"{f}: 깨진 글자(�)가 들어 있어요 — 한글이 cp949로 읽혔을 수 있어요")
        if re.search(r"^(<{7}( |$)|>{7}( |$)|={7}$)", text, re.M):
            bad.append(f"{f}: 충돌 표시(<<<<<<<·=======·>>>>>>>)가 남아 있어요")
        if ext == ".bat" and any(c > "\x7f" for c in text):
            bad.append(f"{f}: .bat에는 영문(ASCII)만 쓸 수 있어요")
        if ext == ".json":
            try:
                json.loads(text)
            except ValueError as e:
                bad.append(f"{f}: JSON 문법 오류 — {e}")
        elif ext == ".py":
            try:
                compile(text, f, "exec")
            except SyntaxError as e:
                bad.append(f"{f}: 파이썬 문법 오류 — {e.lineno}번째 줄 {e.msg}")
        elif ext in (".js", ".mjs", ".cjs") and shutil.which("node"):
            r = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                bad.append(f"{f}: 자바스크립트 문법 오류 — {(r.stderr or '').strip().splitlines()[-1:] or ''}")
        crlf, lf = raw.count(b"\r\n"), raw.count(b"\n") - raw.count(b"\r\n")
        if crlf and lf:
            warn.append(f"{f}: 줄바꿈이 섞여 있어요(CRLF {crlf} · LF {lf})")
        g = subprocess.run(["git", "-C", str(ROOT), "diff", "--numstat", "HEAD", "--", f], capture_output=True, text=True, encoding="utf-8", errors="replace")
        g2 = subprocess.run(["git", "-C", str(ROOT), "diff", "--numstat", "--ignore-cr-at-eol", "HEAD", "--", f], capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            n1 = sum(int(x.split()[0]) for x in g.stdout.splitlines() if x.split()[0].isdigit())
            n2 = sum(int(x.split()[0]) for x in g2.stdout.splitlines() if x.split()[0].isdigit())
            if n1 >= 20 and n1 > 4 * max(n2, 1):
                warn.append(f"{f}: 바뀐 줄 {n1}개 중 줄바꿈만 바뀐 것이 많아요(실제 {n2}개) — CRLF/LF가 통째로 바뀐 듯해요")
        except (ValueError, IndexError):
            pass
        if ROOT.joinpath(".git").exists() and re.search(r"(^|/)(tests?|qa)/|\.(test|spec)\.", f.replace("\\", "/")):
            d = subprocess.run(["git", "-C", str(ROOT), "diff", "HEAD", "--", f], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
            lost = len(re.findall(r"^-\s*(assert|expect\(|it\(|test\()", d, re.M))
            skip = len(re.findall(r"^\+.*\b(it|test|describe)\.(skip|only)\(", d, re.M))
            if lost > 3 or skip:
                warn.append(f"{f}: 시험 줄이 {lost}개 줄었거나 skip/only가 {skip}개 추가됐어요 — 검증을 낮춘 건 아닌지 확인")
    return bad, warn


def cmd_finish(a):
    """일감 끝: 커밋한 파일 목록과 함께. 큰 일감(파일 3개+ 또는 --new)은 상대에게 리뷰 요청"""
    bad, warn = _precheck_files(a.files)
    for w in warn:
        print(f"⚠ {w}")
    if bad and not getattr(a, "skip_check", False):
        sys.exit("✘ 끝내기 전 자동 검사에 걸렸어요(일감 상태는 그대로):\n" + "\n".join(f"  - {x}" for x in bad)
                 + "\n고친 뒤 다시 `finish` — 정말 괜찮으면 `--skip-check`")
    cfg = config()
    with FileLock():
        b = load()
        t = _find(b.get("tasks", []), a.task)
        if not t:
            sys.exit(f"일감 {a.task} 없음")
        t["files"] = a.files or []
        t["summary"] = a.summary
        big = len(t["files"]) >= 3 or a.new
        need = cfg.get("review") == "always" or (cfg.get("review") == "big" and big)
        others = [x for x in cfg["agents"] if x.lower() != a.by.lower()]
        if need and others:
            t["status"], t["review_by"] = "리뷰", others[0]
            _note(b, a.by, others[0],
                  f"[{t['id']}] 리뷰 요청: {t['title']} — {a.summary}. 파일 {', '.join(t['files'])}. "
                  f"규칙 위반·겹침만 짧게 보고 `review {t['id']} --ok` 또는 `--fix \"내용\"`",
                  kind="리뷰", ref=t["id"])
        else:
            t["status"] = "완료"
        b["claims"] = [c for c in b["claims"] if not (c["by"].lower() == a.by.lower() and c["path"] in t["scope"])]
        b["done"].append({"at": now(), "by": a.by, "text": f"{t['id']} {t['title']} — {a.summary}", "files": t["files"]})
        for x in b["tasks"]:  # 이 일감을 기다리던 일감 담당에게 알림
            if t["status"] == "완료" and t["id"] in x["depends"] and x["status"] == "대기":
                _note(b, "cowork", x["owner"], f"[{x['id']}] 먼저 끝나야 할 {t['id']} 완료 — 시작해도 됨. 바뀐 점: {a.summary}", kind="일감", ref=x["id"])
        _order_check_done(b, t["order"], a.by)
        save(b)
    print(f"✔ {t['id']} → {t['status']}" + (f" (리뷰: {t.get('review_by')})" if t["status"] == "리뷰" else ""))


def cmd_review(a):
    with FileLock():
        b = load()
        t = _find(b.get("tasks", []), a.task)
        if not t:
            sys.exit(f"일감 {a.task} 없음")
        if a.ok:
            t["status"] = "완료"
            _note(b, a.by, t["owner"], f"[{t['id']}] 리뷰 통과 ✔", kind="리뷰", ref=t["id"])
            for x in b["tasks"]:
                if t["id"] in x["depends"] and x["status"] == "대기":
                    _note(b, "cowork", x["owner"], f"[{x['id']}] 먼저 끝나야 할 {t['id']} 완료 — 시작해도 됨", kind="일감", ref=x["id"])
            _order_check_done(b, t["order"], a.by)
        else:
            t["status"] = "진행"
            _note(b, a.by, t["owner"], f"[{t['id']}] 리뷰 수정 요청: {a.fix}  → 고친 뒤 다시 `finish`", kind="리뷰", ref=t["id"])
        save(b)
    print(f"✔ {t['id']} 리뷰 → {t['status']}")


def cmd_close(a):
    with FileLock():
        b = load()
        o = _find(b.get("orders", []), a.order)
        if not o:
            sys.exit(f"지시 {a.order} 없음")
        o["status"] = "취소" if a.cancel else "완료"
        save(b)
    print(f"✔ {o['id']} {o['status']}")


def cmd_ask(a):
    with FileLock():
        b = load()
        n = _note(b, a.by, USER, a.text, kind=a.kind)
        save(b)
    print(f"✔ 사용자에게 {a.kind} #{n['id']}")


def cmd_answer(a):
    """사용자가 질문 #번호에 답 → 질문한 도구에게 쪽지"""
    with FileLock():
        b = load()
        q = next((n for n in b["notes"] if n.get("id") == a.id), None)
        if not q:
            sys.exit(f"#{a.id} 없음")
        q["read"] = True
        _note(b, USER, q["by"], f"(#{a.id} 답) {a.text}", kind="답", ref=str(a.id))
        save(b)
    print(f"✔ {q['by']}에게 답 보냄")


def _mine_unread(b: dict, me: str) -> list[dict]:
    me = me.lower()
    return [n for n in b["notes"]
            if n.get("to", "").lower() in (me, "all", "모두") and not n.get("read") and n.get("by", "").lower() != me]


def touch(me: str, state: str) -> None:
    """상태 신호: 마지막으로 살아 있던 시각·상태"""
    with FileLock():
        b = load()
        b.setdefault("agents", {})[me] = {"state": state, "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        save(b)


def read_quiet() -> dict:
    """잠금 없이 읽기 (쓰는 순간 겹치면 잠깐 뒤 다시)"""
    for _ in range(20):
        try:
            return load()
        except (ValueError, PermissionError, OSError):
            time.sleep(0.1)
    return load()


def cmd_wait(a):
    """나에게 온 안 읽은 쪽지가 생길 때까지 기다린다(대기 모드). 오면 출력·읽음 처리하고 끝(종료코드 0).
    --max 초가 지나면 종료코드 2. 기다리는 동안 30초마다 상태 신호(대기)."""
    start = time.time()
    beat = 0.0
    while True:
        if time.time() - beat > 30:
            touch(a.by, "대기")
            beat = time.time()
        b = read_quiet()
        if _mine_unread(b, a.by):
            with FileLock():
                b = load()
                mine = _mine_unread(b, a.by)
                for n in mine:
                    n["read"] = True
                b.setdefault("agents", {})[a.by] = {"state": "작업", "last_seen": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
                save(b)
            print(f"📬 {a.by}에게 온 쪽지 {len(mine)}개 — 처리한 뒤 다시 wait 하세요")
            for n in mine:
                print(f"[{n['at']} {n['by']}] {n['text']}")
            sys.exit(0)
        if a.max and time.time() - start > a.max:
            print("(기다리는 시간 끝 — 새 쪽지 없음. 다시 wait 하세요)")
            sys.exit(2)
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser(description="cowork 게시판")
    sp = ap.add_subparsers(dest="cmd", required=True)

    def by(p, required=True):
        p.add_argument("--by", required=required, help="도구 이름 (Claude / Antigravity …)")

    p = sp.add_parser("status"); p.set_defaults(f=cmd_status)
    p = sp.add_parser("check"); p.add_argument("paths", nargs="+"); by(p); p.set_defaults(f=cmd_check)
    p = sp.add_parser("claim"); p.add_argument("paths", nargs="+"); by(p); p.add_argument("--what", default=""); p.set_defaults(f=cmd_claim)
    p = sp.add_parser("release"); p.add_argument("paths", nargs="*"); by(p); p.add_argument("--all", action="store_true")
    p.add_argument("--note", default=""); p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_release)
    p = sp.add_parser("note"); p.add_argument("text"); by(p); p.add_argument("--to", default=""); p.set_defaults(f=cmd_note)
    p = sp.add_parser("inbox"); by(p); p.set_defaults(f=cmd_inbox)
    p = sp.add_parser("done"); p.add_argument("text"); by(p); p.add_argument("--files", nargs="*"); p.set_defaults(f=cmd_done)
    p = sp.add_parser("user"); p.add_argument("text"); by(p); p.set_defaults(f=cmd_user)
    p = sp.add_parser("user-done"); p.add_argument("nums", nargs="+"); p.set_defaults(f=cmd_user_done)
    p = sp.add_parser("commit"); p.add_argument("files", nargs="*"); by(p); p.add_argument("-m", required=True); p.set_defaults(f=cmd_commit)

    p = sp.add_parser("order"); p.add_argument("text"); by(p, False); p.add_argument("--lead", default=""); p.set_defaults(f=cmd_order)
    p = sp.add_parser("plan"); p.add_argument("order"); by(p); p.add_argument("--task", action="append", required=True); p.set_defaults(f=cmd_plan)
    p = sp.add_parser("take"); p.add_argument("task"); by(p); p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_take)
    p = sp.add_parser("finish"); p.add_argument("task"); by(p); p.add_argument("--files", nargs="*"); p.add_argument("--summary", default=""); p.add_argument("--skip-check", action="store_true", dest="skip_check")
    p.add_argument("--new", action="store_true", help="새 파일을 만든 일감(리뷰 대상)"); p.set_defaults(f=cmd_finish)
    p = sp.add_parser("review"); p.add_argument("task"); by(p); p.add_argument("--ok", action="store_true"); p.add_argument("--fix", default=""); p.set_defaults(f=cmd_review)
    p = sp.add_parser("incident"); p.add_argument("act", choices=["add", "recur", "done", "list"]); p.add_argument("id", nargs="?", default=""); by(p)
    p.add_argument("--what", default=""); p.add_argument("--damage", default=""); p.add_argument("--rule", default=""); p.add_argument("--landing", choices=["문서", "장치"], default="문서"); p.add_argument("--ref", default=""); p.set_defaults(f=cmd_incident)
    p = sp.add_parser("close"); p.add_argument("order"); by(p); p.add_argument("--cancel", action="store_true"); p.set_defaults(f=cmd_close)
    p = sp.add_parser("ask"); p.add_argument("text"); by(p); p.add_argument("--kind", default="질문", choices=["질문", "보고"]); p.set_defaults(f=cmd_ask)
    p = sp.add_parser("report"); p.add_argument("text"); by(p); p.set_defaults(f=cmd_ask, kind="보고")
    p = sp.add_parser("answer"); p.add_argument("id", type=int); p.add_argument("text"); p.set_defaults(f=cmd_answer)
    p = sp.add_parser("wait"); by(p); p.add_argument("--max", type=int, default=0, help="최대 기다릴 초(0 = 끝없이)"); p.set_defaults(f=cmd_wait)

    a = ap.parse_args()
    me = getattr(a, "by", None)
    if me and a.cmd not in ("wait", "inbox"):
        touch(me, "작업")
        import atexit

        def _notice():  # 어떤 명령을 쓰든 나에게 온 안 읽은 쪽지를 알려 줌
            try:
                n = len(_mine_unread(read_quiet(), me))
                if n:
                    print(f"📬 안 읽은 쪽지 {n}개 — `py .cowork/board.py inbox --by {me}`")
            except Exception:
                pass
        atexit.register(_notice)
    a.f(a)


if __name__ == "__main__":
    main()
