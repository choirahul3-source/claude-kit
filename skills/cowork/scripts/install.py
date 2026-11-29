"""cowork 설치·업데이트 — 프로젝트 폴더에 공동 작업 규약을 깐다. 여러 번 실행해도 안전(덮어쓰지 않을 것은 안 덮어씀).

  py <스킬폴더>/scripts/install.py <프로젝트 폴더> [--overview CLAUDE.md]

하는 일:
  1. git 저장소가 없으면 git init (main)
  2. .cowork/board.py, .agents/sync_skills.py 복사 (항상 최신으로 교체 — 도구 파일)
  3. .agents/rules/cowork.md (Antigravity 항상 적용 규칙) 복사 (항상 교체)
  4. AGENTS.md: 없으면 새로 만들고, 있으면 <!-- cowork:start/end --> 블록만 교체(없으면 제목 아래에 끼움)
  5. .gitignore: cowork 기본 항목이 없으면 끝에 덧붙임 (기존 줄은 건드리지 않음)
  6. .gitattributes 없으면 '* -text'(줄바꿈 자동 변환 끔)
  7. 스킬 복사: 이 스킬 폴더 옆의 스킬들(claude-kit/skills/*)을 프로젝트 .claude/skills/에 최신으로 복사(같은 이름만 교체, 프로젝트 전용 스킬은 그대로)
  8. 게시판 비어 있으면 만들기, 스킬 껍데기 동기화(Antigravity용 .agents/)
  9. .claude/rules/ (프로젝트 규칙 칸, spec_v2 18장): README.md·knowhow_inbox.md 없으면 만들기(있으면 안 건드림)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
T = SKILL / "templates"
S = SKILL / "scripts"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def say(msg):
    print("  " + msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--overview", default="", help="프로젝트 개요 문서(예: CLAUDE.md) — AGENTS.md에서 가리킴")
    a = ap.parse_args()
    root = Path(a.project).resolve()
    if not root.is_dir():
        sys.exit(f"폴더가 없습니다: {root}")
    print(f"cowork 설치: {root}")

    # 1. git
    if not (root / ".git").exists():
        subprocess.run(["git", "-C", str(root), "init", "-q", "-b", "main"], check=True)
        subprocess.run(["git", "-C", str(root), "config", "core.quotepath", "false"])
        say("git 저장소 시작 (main)")

    # 2·3. 도구 파일
    (root / ".cowork").mkdir(exist_ok=True)
    (root / ".agents" / "rules").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(S / "board.py", root / ".cowork" / "board.py")
    shutil.copyfile(S / "watch.py", root / ".cowork" / "watch.py")
    bat = (T / "start.bat").read_text(encoding="ascii").replace("\r\n", "\n").replace("\n", "\r\n")
    (root / ".cowork" / "start.bat").write_bytes(bat.encode("ascii"))
    vs = root / ".vscode" / "tasks.json"
    if not vs.exists():
        vs.parent.mkdir(exist_ok=True)
        shutil.copyfile(T / "vscode_tasks.json", vs)
        say(".vscode/tasks.json — VS Code로 폴더를 열면 Claude | Antigravity | 지휘 창 자동 시작")
    elif "cowork 시작" not in vs.read_text(encoding="utf-8", errors="replace"):
        say(".vscode/tasks.json이 이미 있어 건드리지 않음 — templates/vscode_tasks.json의 작업 4개를 직접 합치세요")
    cfg = root / ".cowork" / "config.json"
    if not cfg.exists():
        cfg.write_text('{\n  "lead": "Claude",\n  "agents": ["Claude", "Antigravity"],\n  "review": "big"\n}\n', encoding="utf-8", newline="\n")
        say(".cowork/config.json (조율자 Claude, 리뷰 = 큰 일감만)")
    shutil.copyfile(S / "sync_skills.py", root / ".agents" / "sync_skills.py")
    shutil.copyfile(T / "protocol.md", root / ".agents" / "rules" / "cowork.md")
    say(".cowork/board.py·watch.py·start.bat · .agents/sync_skills.py · .agents/rules/cowork.md 최신으로")

    # 4. AGENTS.md
    block = (T / "cowork_block.md").read_text(encoding="utf-8").strip() + "\n"
    ag = root / "AGENTS.md"
    if not ag.exists():
        ov = f"\n프로젝트 개요·기능·마지막 작업: `{a.overview}` (모든 도구 공용 문서)\n" if a.overview else ""
        ag.write_text(f"# AGENTS.md — 여러 AI 도구 공동 작업 규약\n{ov}\n{block}\n## 프로젝트 규칙\n\n"
                      "- (이 프로젝트만의 규칙: 답변 언어, 공용 파일 목록, 건드리면 안 되는 폴더, 인코딩 예외, 실행·테스트 방법)\n",
                      encoding="utf-8", newline="\n")
        say("AGENTS.md 새로 만듦 — '프로젝트 규칙'을 채우세요")
    else:
        t = ag.read_text(encoding="utf-8")
        s, e = "<!-- cowork:start", "<!-- cowork:end -->"
        if s in t and e in t:
            i, j = t.index(s), t.index(e) + len(e)
            t = t[:i] + block.rstrip("\n") + t[j:]
            say("AGENTS.md cowork 블록 교체")
        else:
            lines = t.split("\n")
            k = 1 if lines and lines[0].startswith("#") else 0
            t = "\n".join(lines[:k]) + ("\n\n" if k else "") + block + "\n" + "\n".join(lines[k:])
            say("AGENTS.md 맨 위에 cowork 블록 끼움 — 겹치는 옛 규칙이 있으면 정리하세요")
        ag.write_text(t, encoding="utf-8", newline="\n")

    # 9. 프로젝트 규칙 칸 (spec_v2 18장) — kit 깃허브엔 안 올라감, 프로젝트 git에만
    rd = root / ".claude" / "rules"
    rd.mkdir(parents=True, exist_ok=True)
    if not (rd / "README.md").exists():
        (rd / "README.md").write_text(
            "# 프로젝트 규칙 (이 프로젝트에만)\n\n"
            "- 여기 = 이 프로젝트에만 맞는 규칙·노하우. claude-kit(깃허브)에 안 올라감. 배포 zip에 넣지 않음\n"
            "- 어느 프로젝트에나 쓸 경험은 `knowhow_inbox.md`에 한 줄 → #저장 때 일반화해 claude-kit/history로\n\n"
            "| 파일 | 내용 |\n|---|---|\n| knowhow_inbox.md | 노하우 후보함 |\n",
            encoding="utf-8", newline="\n")
        say(".claude/rules/README.md 만듦 — 프로젝트 전용 규칙은 여기에")
    if not (rd / "knowhow_inbox.md").exists():
        (rd / "knowhow_inbox.md").write_text(
            "# 노하우 후보함\n\n"
            "작업 중 '다른 프로젝트에서도 쓸 만한 경험'을 한 줄씩. 형식: `- [날짜] 한 줄 — 출처 파일 — #성공/#주의/#진행중`\n"
            "#저장 때 session이 골라 claude-kit/history로 옮기고 줄 끝에 `✅ 옮김(파일명)` 표시.\n\n",
            encoding="utf-8", newline="\n")
        say(".claude/rules/knowhow_inbox.md 만듦 — 노하우 후보함")

    # 5. .gitignore
    gi = root / ".gitignore"
    base = (T / "gitignore_base").read_text(encoding="utf-8")
    cur = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if ".cowork/board.json" not in cur:
        gi.write_text(cur.rstrip("\n") + ("\n\n" if cur else "") + base, encoding="utf-8", newline="\n")
        say(".gitignore에 cowork 기본 항목 추가 — 개인 자료 폴더는 직접 추가하세요")

    # 6. .gitattributes
    ga = root / ".gitattributes"
    if not ga.exists():
        ga.write_text("# 줄바꿈 자동 변환 끔 — 파일 바이트를 그대로 보존\n* -text\n", encoding="utf-8", newline="\n")
        say(".gitattributes 만듦")

    # 7. 스킬 복사 (claude-kit 원본 → 프로젝트 .claude/skills, Antigravity가 읽을 수 있게)
    kit_skills = S.parent.parent  # .../skills/cowork/scripts → .../skills
    dst = root / ".claude" / "skills"
    if kit_skills.resolve() != dst.resolve():
        dst.mkdir(parents=True, exist_ok=True)
        names = []
        for d in sorted(kit_skills.iterdir()):
            if d.is_dir() and (d / "SKILL.md").exists():
                shutil.copytree(d, dst / d.name, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns(".git", "__pycache__"))
                names.append(d.name)
        say(f"스킬 {len(names)}개 최신으로 복사: {', '.join(names)}")

    # 8. 게시판·껍데기
    subprocess.run([sys.executable, str(root / ".cowork" / "board.py"), "status"], stdout=subprocess.DEVNULL)
    if (root / ".claude" / "skills").exists():
        subprocess.run([sys.executable, str(root / ".agents" / "sync_skills.py")])
    print("끝. 다음: AGENTS.md '프로젝트 규칙' 확인 → 첫 커밋")


if __name__ == "__main__":
    main()
