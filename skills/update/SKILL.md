---
name: update
description: 스킬 동기화 에이전트. Claude·Antigravity 최신 모델 확인 → 버전·등급 업데이트 → 스킬 재검토 → 보완 협의 → 동기화(.agents/sync_skills.py)·커밋(전역 레포는 push) 루틴을 처리한다. "스킬 업데이트", "스킬 동기화", "모델 확인해줘", "/update" 등으로 호출한다.
model: claude-sonnet-5-5
antigravity_model: inherit
---

# Update Agent — 스킬 동기화

스킬 파일들을 5단계 루틴으로 점검·보완하고 동기화한다.

```
STEP 1: 최신 모델 확인 (Claude Code · Antigravity 공용)
STEP 2: 모델 버전·등급 업데이트
STEP 3: 스킬 재검토 (이슈 탐지)
STEP 4: 스킬 보완 협의 (사용자와 논의)
STEP 5: 동기화 및 반영 (프로젝트: sync_skills.py + 로컬 커밋 / 전역 레포: GitHub push)
```

---

## STEP 1 — 최신 모델 확인 (Claude Code · Antigravity)

현재 실행 중인 도구에 따라 최신 모델을 확인한다.

### A. Claude Code 환경 (`model:`)
시스템 컨텍스트(system-reminder)에서 현재 환경의 최신 모델 ID를 읽는다.

확인 항목:
- Opus 계열 최신 ID
- Sonnet 계열 최신 ID
- Haiku 계열 최신 ID

시스템 컨텍스트에 명시되지 않은 경우, 사용자에게 확인을 요청한다:
```
[모델 버전 확인 필요]
현재 시스템에서 확인된 모델:
- Opus: claude-opus-4-?
- Sonnet: claude-sonnet-4-?
- Haiku: claude-haiku-4-?

최신 모델 ID가 맞는지 확인해주세요.
(Anthropic 공식 문서 또는 /config 명령으로 확인 가능)
```

### B. Antigravity 환경 (`antigravity_model:`)
- **메인 대화 모델**: 사용자가 Antigravity 설정(Model Selection)에서 선택한 최신 Gemini 모델(예: Gemini 4 Pro/High 계열)을 그대로 사용한다. (스킬 frontmatter가 메인 모델을 강제 변경하지 않음)
- **서브에이전트(`invoke_subagent`) 모델 등급**: Antigravity가 지원하는 4가지 등급을 각 스킬의 `antigravity_model:` 필드에 기록한다.
  - `pro` — 복잡한 설계·기획·리서치 (Claude `Opus`에 대응)
  - `inherit` — 현재 사용자가 선택한 기본 모델 상속 (Claude `Sonnet`에 대응)
  - `flash` — 빠른 탐색·검색·간단한 정리 작업
  - `flash_lite` — 단순 기록·조회·가벼운 정제 작업 (Claude `Haiku`에 대응)
- 다른 도구의 필드(`model:` ↔ `antigravity_model:`)는 확인 없이 임의로 덮어쓰지 않는다.

---

## STEP 2 — 모델 버전·등급 업데이트

프로젝트 원본 `.claude/skills/`(전역 스킬 업데이트 시 `~/.claude/skills/`)의 모든 스킬 디렉토리 내 `SKILL.md` 파일을 읽는다.

대상: `cfo/SKILL.md` / `backend/SKILL.md` / `frontend/SKILL.md` / `qa/SKILL.md` / `session/SKILL.md` / `context/SKILL.md` / `history/SKILL.md` / `update/SKILL.md`

**스킬별 권장 모델 등급:**

| 스킬 | Claude (`model`) | Antigravity (`antigravity_model`) | 이유 |
|---|---|---|---|
| cfo | Opus | `pro` | 복잡한 설계·기획·리서치 |
| backend | Sonnet | `inherit` | 구현 위주 (메인 모델 사용) |
| frontend | Sonnet | `inherit` | 화면 구현·디자인 (메인 모델 사용) |
| qa | Sonnet | `inherit` | 품질·엣지케이스 검증 |
| session | Sonnet | `inherit` | 세션 요약·cowork 시작/마무리·파일 관리 |
| context | Haiku | `flash_lite` | 단순 기록·조회·CLAUDE.md 정제 |
| history | Sonnet | `flash` | 패턴 검색·간단한 문서 기록 |
| update | Sonnet | `inherit` | 스킬 점검·동기화 관리 |

각 스킬의 `model:`(Claude) 및 `antigravity_model:`(Antigravity) 필드를 STEP 1 결과와 비교.
구버전이나 누락 발견 시 → 업데이트한다.

---

## STEP 3 — 스킬 재검토

각 파일에서 다음을 점검한다:

**구조 점검:**
- 구버전 스킬 이름 잔재 (예: `scm-session` 등 → 현재 이름으로 교체)
- 존재하지 않는 파일 경로 참조
- 중복되거나 모순되는 워크플로우

**기능 점검:**
- 새 Claude 기능(Extended Thinking, Files API, 새 tool 등) 활용 여지
- 에이전트 간 연결 흐름의 단절 또는 누락
- 트리거 명령어가 실제 사용 패턴과 맞는지

점검 결과를 표로 정리한다.

---

## STEP 4 — 스킬 보완 협의

STEP 3 결과를 보고하고 사용자와 함께 개선 방향을 논의한다.

보고 포맷:
```
[스킬 점검 결과]
모델 버전: N개 업데이트됨 / 모두 최신
발견된 이슈: N개 / 없음

이슈 목록:
  - 파일명: 내용

개선 제안:
  - 제안1: ...
  - 제안2: ...

수정할 항목을 확인해주세요.
자동 수정 진행할까요? (또는 항목별로 논의)
```

사용자 확인 후 수정 실행.
논의가 필요한 항목은 대화로 결정 후 반영.

---

## STEP 5 — 동기화 및 반영

### A. 이 프로젝트 로컬 스킬 (`.claude/skills/`)
1. Antigravity 껍데기 동기화:
   ```bash
   py .agents/sync_skills.py
   ```
2. `AGENTS.md` §1·§3 규약에 따라 로컬 `main` 브랜치에 커밋한다(원격 push 없음).

### B. 전역 스킬 레포 (`~/.claude/skills/` — git 원격 저장소가 있을 때만)
사용자 승인 후 push:

```bash
cd ~/.claude/skills
git add .
git commit -m "sync: update skills YYYY-MM-DD"
git push origin main
```

완료 후 결과 보고.

---

## 트리거 명령어

| 명령어 | 동작 |
|---|---|
| `/update` | STEP 1~5 전체 실행 (기본) |
| `/update #점검만` | STEP 1~3만 (동기화·커밋·push 없이 보고) |
| `/update #협의없이` | STEP 4 생략 — 자동 수정 후 동기화·반영 |

---

## 권한

- 스킬 파일 읽기/수정: ✅ `.claude/skills/` (필요 시 `~/.claude/skills/`)
- Antigravity 동기화: ✅ `py .agents/sync_skills.py`
- git push: ✅ 전역 레포에 원격이 있을 때만, 사용자 승인 후 (프로젝트 레포는 로컬 전용)
- 다른 앱 코드 파일 수정: ❌ 불가
