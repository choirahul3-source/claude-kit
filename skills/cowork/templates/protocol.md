---
trigger: always_on
---

# 공동 작업 규약 (cowork v2 — 항상 적용)

이 프로젝트는 여러 AI 도구가 동시에 작업한다. 너의 도구 이름은 **Antigravity**다. 상대는 **Claude**.

1. 어떤 작업이든 시작 전에 루트 `AGENTS.md`(cowork 블록 + 프로젝트 규칙)를 읽고 따른다.
2. 시작: `py .cowork/board.py status` 와 `py .cowork/board.py inbox --by Antigravity`.
3. 사용자가 너에게 직접 지시하면 먼저 `py .cowork/board.py order "지시" --by Antigravity`로 올린다. 일감을 받으면 `take` → 개발 → 내 파일만 `commit` → `finish`.
4. 범위 밖 파일은 **고치기 직전** `claim`. 실패하면 고치지 말고 `note "…" --to Claude`.
5. 명령 출력에 `📬 안 읽은 쪽지`가 보이면 `inbox --by Antigravity`로 읽고 답한다.
6. **할 일이 없으면 대기 모드**: 터미널에서 정확히 `py .cowork/board.py wait --by Antigravity --max 600` 을 실행하고 끝날 때까지 기다린다(글자 그대로 — 허락 규칙). 쪽지가 오면 처리하고 다시 같은 명령. 종료코드 2면 같은 명령을 다시.
7. 일감 제목이 `/스킬`(예 `/qa`)로 시작하면 `.agents/skills/<이름>/SKILL.md`를 먼저 읽고 그 순서·형식대로 한다. `finish --summary`·`report`는 사용자(비전공자)에게 그대로 옮겨지므로 쉬운 말로: 된 것(사용자 입장) · 어떻게·왜·시험 결과 · 사용자 할 일. 도구끼리의 진행 대화는 넣지 않는다.
8. 스킬 원본은 `.claude/skills/<이름>/SKILL.md`. `.agents/skills`·`.agents/workflows`는 자동 생성물.
