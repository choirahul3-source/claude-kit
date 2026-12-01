---
name: cowork
description: 여러 AI 도구(Claude Code·Antigravity)가 한 프로젝트를 동시에 작업하는 규약. 사용자 지시를 조율자가 일감으로 나누고(분담표), 각자 찜한 범위에서 개발·커밋·교차 리뷰, 쪽지로 소통, 할 일이 없으면 대기 모드로 쉬다가 쪽지가 오면 깨어난다. 지휘 창(watch.py)·게시판(.cowork/board.py). "#설치", "#시작", "#지시", "#대기", "#상태", "#찜", "#쪽지", "#마무리", "안티그래비티랑 나눠서 해", "이거 건들지 마", "누가 뭐 하고 있어?", "안티그래비티한테 전해줘", "넘겨받아", "같이 작업", "다른 PC에 규약 깔아줘" 등 협업·분담·잠금·전달 요청이나 작업 시작·끝에 반드시 이 스킬을 사용한다.
model: claude-sonnet-5-5
antigravity_model: inherit
---

# Cowork v2 — 여러 AI 도구 동시 작업

규약 전문은 설치된 프로젝트 `AGENTS.md`의 cowork 블록(원본 `templates/cowork_block.md`). 이 파일은 명령별 진행 순서다.
`<나>` = `Claude` 또는 `Antigravity`. 게시판 명령은 `py .cowork/board.py …` (없으면 `python`).

```
사용자 지시 ─ order ─▶ 조율자(lead) ─ plan ─▶ 일감 T-n.k ─ take ─▶ 개발 ─ commit ─ finish ─▶ (큰 일감) review ─▶ 완료
                                                                     모든 일감 완료 ─▶ 조율자 report · close ─▶ 모두 wait(대기)
```

---

## `#설치` — 새 프로젝트·다른 PC / 규약 업데이트
1. `py <이 스킬 폴더>/scripts/install.py <프로젝트 폴더> [--overview CLAUDE.md]`
   — git 시작, `.cowork/`(board.py·watch.py·config.json·start.bat), `.agents/`(sync_skills.py·rules/cowork.md), AGENTS.md cowork 블록 넣기/교체, .gitignore·.gitattributes, 스킬 껍데기. 여러 번 실행해도 안전(규약 고친 뒤 퍼뜨릴 때도 같은 명령).
2. 사용자에게 묻고 채운다: `.gitignore`에 개인 자료·DB·비밀값·백업 폴더 / AGENTS.md '프로젝트 규칙'(답변 언어, 개요 문서, **공용 파일 목록**, **코드 규칙**, 건드리면 안 되는 폴더, 인코딩 예외, 실행·테스트).
3. (자동) install.py가 claude-kit 스킬 전부를 프로젝트 `.claude/skills/`에 복사하고 `.agents/`로 동기화한다(Antigravity가 쓰게). 원본은 `%USERPROFILE%\claude-kit`(깃허브 비공개 저장소, 사용자 폴더 `.claude\skills`는 연결) — 고친 뒤 kit에서 커밋·push, 다른 PC는 update.bat.
4. Antigravity 권한: VS Code 작업·start.bat이 `agy --dangerously-skip-permissions`로 켜서 묻지 않음(명령·파일 수정 바로 실행 — git 커밋으로 되돌림, git 밖 데이터는 백업 확인). 직접 켤 때도 같은 옵션. 지휘 창 알림이 뜨는지 한 번 확인.
5. 첫 커밋(설치 직후만 `git add -A` 허용, 전에 `git status`로 개인 자료가 빠졌는지 확인).

## `#시작` — 새 대화의 첫 일
`status` · `inbox --by <나>` · `git log --oneline -10` · `git status --short` → AGENTS.md·개요 문서 확인 → 브리핑은 AGENTS.md '사용자 보고 모양(두 겹)'으로(🙋 해 주실 것·❓ 정해 주실 것·⏳ 진행 중 중심, 이름표, 도구끼리 대화는 빼기) → 처리할 것이 없으면 `#대기`.

## `#지시` — 사용자가 일을 시켰을 때
- **기본 방식**: 사용자는 Claude 대화창에서만 지시한다. "안티그래비티한테 …"·"나눠서"면 Claude가 `order`→`plan`으로 넘기고, 끝나면 결과(양쪽 몫)를 **대화창 답으로** 정리한다. 지휘 창은 선택(구경·직접 지시용). 작은 일은 나누지 않는다.
- **나누기는 Claude 판단 + 사용자 승인**: 나누면 빨라지거나 다른 눈의 확인이 필요하면 먼저 대화창에 '🤝 나누기 제안'(번호·`[담당 · /스킬]`·할 일·순서·왜)을 보여 주고 승인받은 뒤 `order`→`plan`. 사용자가 담당·스킬을 이미 정해 줬으면 바로. 작은 일은 혼자 바로.
- 둘 이상이 관련되거나 사용자가 "나눠서", "안티그래비티는 …"이라고 하면 → `order "지시 그대로" --by <나>` (조율자 지정: `--lead Antigravity`).
- 일감 제목은 `/스킬 할 일`(기본: 기획 /cfo = Claude, 오류 체크 /qa = 만든 쪽의 반대편).
- 결과는 '사용자 보고 모양(두 겹)'으로: ✅ 된 것 · 🙋 해 주실 것 · ❓ 정해 주실 것 · ⏳ 아직 · 🔍 확인 → ── 자세히 ── (항목마다 `[이름]`).
- **내가 조율자**면 곧바로 분담표: `plan O-n --by <나> --task "담당|제목|범위,범위|의존" …`
  - `|`는 칸 나누기 전용 — 제목·범위 안에는 `/`를 쓴다(`|`가 3개 넘거나, 담당이 모르는 이름이거나, 의존 칸에 T-번호 아닌 게 있으면 plan이 통째로 거절).
  - 범위는 실제로 고칠 파일·폴더(폴더는 `/`), 두 일감이 같은 파일을 갖지 않게. 공용 파일(개요·스펙·버전)은 조율자 일감이나 마무리에 몰기.
  - 각 일감 제목만 보고도 할 수 있게 구체적으로(결과물·완료 기준). 필요하면 쪽지로 보충.
- 혼자 할 작은 일이면 `order` 없이 바로 해도 된다(찜·내 파일 커밋은 지킨다).

## 일감 진행
`take T` → (범위 밖은 `claim`) → 개발 → 테스트 → `commit -m "…" --by <나> <파일…>` → `finish T --by <나> --files … --summary "바뀐 점" [--new]`
- 리뷰 요청이 오면 `git show`/`git diff`로 그 파일만 보고 `review T --ok` / `--fix "…"`.
- 질문 `ask "…"`, 보고 `report "…"`, 사용자 손 필요 `user "…"`.
- 명령 출력에 `📬 안 읽은 쪽지` → `inbox --by <나>`.

## `#마무리` — 조율자가 '모든 일감 완료' 쪽지를 받았을 때
프로젝트 규칙의 기록(스펙 문서·개요 문서 마지막 작업) → 커밋 → `report "됐음 + 사용자가 할 일"` → `close O-n` → `#대기`.

## `#대기` — 할 일이 없을 때 (매번)
- **Claude Code**: Bash `run_in_background`로 `py .cowork/board.py wait --by Claude --max 3000`. 끝 알림이 오면 출력 확인 → 처리 → 다시 `#대기`. 사용자에게 할 말이 있으면 대기를 켠 뒤 답한다.
- **Antigravity**: 정확히 `py .cowork/board.py wait --by Antigravity --max 600` (글자 그대로). 종료코드 2면 다시.
- 사용자가 "그만", "대기 끝"이라 하면 대기를 켜지 않는다.

## `#스킬동기화` — 이 프로젝트 사본을 kit 원본과 같게
`py %USERPROFILE%\claude-kit\skills\cowork\scripts\install.py <프로젝트 폴더>` 를 다시 실행(여러 번 해도 안전: board.py·규약·스킬·`.agents/` 껍데기를 최신으로). 끝나면 `git status`로 바뀐 도구 파일만 `commit`. `#시작` 때 `diff -rq %USERPROFILE%\claude-kit\skills .claude\skills`가 다르면 이 명령을 제안한다.

## `#상태`
`status` 요약(도구 상태·진행 중 지시와 일감·찜·사용자에게 온 질문/보고·사용자 할 일). 사람에게는 지휘 창을 권한다: `py .cowork/watch.py` (또는 `.cowork\start.bat`).

## `#찜` / `#쪽지` / 넘겨받기
- `claim <경로…> --what "…"`, `check <경로…>`, `release <경로…|--all> --note "바뀐 점"`
- `note "…" --to <상대>`, `inbox --by <나>`
- 넘겨받기("그거 네가 마무리해"): `status`·`git diff`로 남은 변경 확인 → 사용자 허락 범위에서 `release <경로> --by <나> --force` → `take`/`claim` → 쪽지로 "넘겨받음".

---

## 사용자용 (안내할 때)
- 켜는 법: VS Code로 프로젝트 폴더를 열면 `.vscode/tasks.json`이 터미널 Claude | Antigravity | 지휘 창 세 칸을 자동으로 켠다(처음 한 번 '자동 작업 허용'). 수동은 Ctrl+Shift+P → Tasks: Run Task → cowork 시작. 윈도우 터미널이면 `.cowork\start.bat`.
- 지휘 창(선택 — 평소엔 Claude 대화창에서 지시): 그냥 글 = 지시 / `@이름 글` = 쪽지 / `/답 번호 글` / `/확인` / `/할일 번호` / `/조율 이름 글` / `/q`. 질문·보고·할 일이 오면 소리 + 윈도우 알림.
- 다른 도구 첫 안내 문장:
  > 이 프로젝트는 Claude와 동시에 작업해. 루트 `AGENTS.md`의 cowork 규약을 읽고 요약해 줘. 너의 이름은 Antigravity야. `py .cowork/board.py status`·`inbox --by Antigravity`로 시작하고, 할 일이 없으면 `py .cowork/board.py wait --by Antigravity --max 600`으로 대기해.

## 파일
```
cowork/  SKILL.md · docs/spec_v2.md
  scripts/ board.py(게시판) · watch.py(지휘 창) · install.py · sync_skills.py
  templates/ cowork_block.md(AGENTS 블록) · protocol.md(Antigravity 항상 규칙) · gitignore_base · start.bat · vscode_tasks.json(VS Code 폴더 열면 세 칸 자동)
```
