"""대화 길이 지킴이 (spec_v2 17장)

대화 기록(jsonl)의 마지막 답 usage로 '지금 대화가 몇 % 찼는지' 계산한다.
  py ctx.py hook     — UserPromptSubmit 훅. 60% 넘으면 Claude에게 한 줄 알림(10%p마다 한 번)
  py ctx.py status   — 상태줄. 'ctx 62% (12.4만)' 출력
  py ctx.py install  — 사용자 settings.json에 훅·상태줄 등록(기존 설정 보존, 백업 남김)
  py ctx.py <jsonl>  — 그 대화가 몇 % 찼는지 출력
창 크기·기준은 환경변수 CTX_WINDOW(기본 200000)·CTX_WARN(60)·CTX_MUST(80)로 바꿀 수 있다.
"""
import json, os, sys, shutil, time
from pathlib import Path

WINDOW = int(os.environ.get("CTX_WINDOW", 200000))
WARN = int(os.environ.get("CTX_WARN", 60))
MUST = int(os.environ.get("CTX_MUST", 80))
STATE = Path.home() / ".claude" / "ctx_state.json"

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def used_tokens(path):
    """jsonl 끝부분에서 마지막 메인 대화 답의 usage 합계(= 지금 대화 크기)."""
    p = Path(path)
    if not p.is_file():
        return None
    size = p.stat().st_size
    with open(p, "rb") as f:
        f.seek(max(0, size - 2_000_000))
        lines = f.read().decode("utf-8", "ignore").splitlines()
    for line in reversed(lines):
        if '"usage"' not in line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("isSidechain"):
            continue
        u = (d.get("message") or {}).get("usage") or {}
        n = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        if n:
            return n
    return None


def man(n):
    return f"{n / 10000:.1f}만"


def read_stdin():
    try:
        return json.loads(sys.stdin.buffer.read().decode("utf-8", "ignore") or "{}")
    except Exception:
        return {}


def hook():
    d = read_stdin()
    n = used_tokens(d.get("transcript_path", ""))
    if not n:
        return
    pct = n * 100 // WINDOW
    sid = d.get("session_id", "?")
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        st = {}
    bucket = pct // 10
    last = st.get(sid, {}).get("b", -1)
    if bucket < last:  # compact 뒤 줄어들면 다시 알릴 수 있게
        last = -1
    notify = pct >= WARN and bucket > last
    st[sid] = {"b": max(bucket, last) if notify or pct >= WARN else bucket, "t": int(time.time())}
    # 오래된 대화 기록은 30개만
    if len(st) > 30:
        st = dict(sorted(st.items(), key=lambda kv: kv[1].get("t", 0))[-30:])
    try:
        STATE.write_text(json.dumps(st), encoding="utf-8")
    except Exception:
        pass
    if not notify:
        return
    if pct >= MUST:
        print(f"🪙 [대화 길이 지킴이] 대화 {pct}% 찼음({man(n)}/{man(WINDOW)}) — 기준 {MUST}% 넘음. "
              "지금 요청은 끊기 좋은 곳까지만 하고, 답 끝에 반드시 정리 제안: 끝난 일이 많으면 #저장 후 "
              "'/clear → #불러오기', 진행 중이면 남길 것(일감·고친 파일·남은 단계)을 담은 '/compact ...' 문장을 만들어 줄 것.")
    else:
        print(f"🪙 [대화 길이 지킴이] 대화 {pct}% 찼음({man(n)}/{man(WINDOW)}). 지금 요청을 처리한 뒤 답 끝에 한 줄로 판단: "
              "끝난 일이 많으면 '#저장 후 /clear 권장', 진행 중이면 '/compact <남길 것>' 문장 제안, 아직 괜찮으면 언급 생략 가능.")


def status():
    d = read_stdin()
    n = used_tokens(d.get("transcript_path", ""))
    model = ((d.get("model") or {}).get("display_name")) or ""
    if not n:
        print(f"{model} ctx -")
        return
    pct = n * 100 // WINDOW
    mark = "🔴" if pct >= MUST else ("🟡" if pct >= WARN else "🟢")
    print(f"{model} {mark} ctx {pct}% ({man(n)})")


def install():
    me = Path(__file__).resolve().as_posix()
    cmd = lambda mode: f'py "{me}" {mode}'
    sp = Path.home() / ".claude" / "settings.json"
    cfg = json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else {}
    if sp.is_file():
        shutil.copy(sp, sp.with_suffix(".json.bak_ctx"))
    hooks = cfg.setdefault("hooks", {})
    ups = hooks.setdefault("UserPromptSubmit", [])
    # 같은 훅이 이미 있으면 지우고 새로
    ups[:] = [g for g in ups if not any("ctx.py" in h.get("command", "") for h in g.get("hooks", []))]
    ups.append({"hooks": [{"type": "command", "command": cmd("hook"), "timeout": 10}]})
    old = cfg.get("statusLine")
    if not old or "ctx.py" in old.get("command", ""):
        cfg["statusLine"] = {"type": "command", "command": cmd("status")}
    else:
        print("상태줄은 이미 다른 설정이 있어 그대로 둠:", old.get("command"))
    sp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    print("설치 완료:", sp)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "hook":
        hook()
    elif a == "status":
        status()
    elif a == "install":
        install()
    elif a:
        n = used_tokens(a)
        print("기록 없음" if not n else f"{n * 100 // WINDOW}% ({man(n)}/{man(WINDOW)})")
    else:
        print(__doc__)
