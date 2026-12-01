"""긴 명령 출력을 파일로 — 대화에는 종료코드·줄 수·끝 N줄만 (claude-kit/tools, spec_v2 19장)

사용: py run.py [--tail 15] [--log 경로] -- <명령 …>
- 출력 전체는 %TEMP%\\claude_run\\run-<시각>-<pid>.log 에 UTF-8 그대로 저장 (cp949 콘솔 영향 없음)
- 화면에는 로그 경로·종료코드·바이트·줄 수·끝 N줄(기본 15, 최대 60)만 보여 줌
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tail", type=int, default=15)
    ap.add_argument("--log", default="")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        sys.exit("사용: run.py [--tail N] [--log 경로] -- <명령 …>")
    tail = max(0, min(a.tail, 60))
    if a.log:
        log = Path(a.log).resolve()
    else:
        d = Path(tempfile.gettempdir()) / "claude_run"
        d.mkdir(exist_ok=True)
        log = d / f"run-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    with open(log, "wb") as f:
        try:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
        except FileNotFoundError:
            code = subprocess.run(" ".join(cmd), shell=True, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
    raw = log.read_bytes()
    lines = raw.decode("utf-8", errors="replace").splitlines()
    out = sys.stdout
    try:
        out.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    print(f"종료코드 {code} · {len(raw)}바이트 · {len(lines)}줄 · 로그 {log}")
    if tail and lines:
        print("--- 끝 %d줄 ---" % min(tail, len(lines)))
        print("\n".join(lines[-tail:]))
    sys.exit(code)


if __name__ == "__main__":
    main()
