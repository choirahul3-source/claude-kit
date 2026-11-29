# AI 대화 길이 지킴이 — jsonl usage 계산 + 훅 알림 + 상태줄 표시

태그: #ai-workflow #python #hooks #context-management #성공
작성: 2026-11

## 상황
AI 코딩 도구로 길게 작업할 때 컨텍스트 창이 얼마나 찼는지 AI 스스로는 알지 못했다. 컨텍스트가 가득 차서 예기치 않은 시점에 자동 압축(auto-compact)이 일어나면 진행 중이던 핵심 맥락이나 결정사항이 유실되기 쉬웠고, 그렇다고 매번 사람이 수동으로 확인하기도 번거로웠다. 일정 비율을 넘기 전에 미리 알려 주고 상황에 맞게 정리(`/clear` 또는 `/compact`)를 제안하는 장치가 필요했다.

## 시도
1. 대화 기록 파일(`~/.claude/projects/*/<대화>.jsonl`)을 조사해 각 어시스턴트 응답에 기록되는 `message.usage` 필드를 확인했다.
2. `UserPromptSubmit` 훅과 터미널 상태줄(`statusLine`) 두 군데에 파이썬 스크립트를 연결해, 매 턴 토큰 점유율을 계산하고 기준치 초과 시에만 안내를 출력하도록 설계했다.

## 막힌 곳
- **전체 파일 파싱 비용**: 대화가 길어지면 `jsonl` 파일 크기가 수 MB~수십 MB로 커져 처음부터 끝까지 읽으면 훅 실행이 느려졌다.
- **서브에이전트(sidechain) 혼입**: 메인 대화 기록 안에 `isSidechain: true` 항목이 섞여 있어, 단순 마지막 줄을 읽으면 실제 메인 컨텍스트 크기와 다른 값이 나왔다.
- **프롬프트 캐시 토큰 누락**: `input_tokens`만 더하면 캐시로 읽힌 양이 빠져 실제 점유율이 지나치게 작게 계산됐다.
- **매 턴 반복 알림(잔소리) 문제**: 60%를 넘긴 뒤 매 입력마다 경고가 뜨면 오히려 토큰을 낭비하고 작업 흐름을 방해했다. 반대로 `/compact` 후 사용량이 줄었을 때는 다시 경고가 작동해야 했다.

## 해결
1. **끝부분만 역순 탐색 + 캐시 포함 합산**:
   ```python
   # 파일 끝 최대 2MB만 읽어 마지막 메인 응답의 실제 입력 컨텍스트 계산
   with open(p, "rb") as f:
       f.seek(max(0, size - 2_000_000))
       lines = f.read().decode("utf-8", "ignore").splitlines()
   for line in reversed(lines):
       if '"usage"' not in line:
           continue
       d = json.loads(line)
       if d.get("isSidechain"):
           continue
       u = (d.get("message") or {}).get("usage") or {}
       n = (u.get("input_tokens", 0)
            + u.get("cache_creation_input_tokens", 0)
            + u.get("cache_read_input_tokens", 0))
       if n:
           return n
   ```
2. **10%p 버킷 단위 1회 알림 + 압축 후 자동 리셋**:
   - 60% 미만이면 아무 출력도 하지 않아 추가 토큰 소비가 0이다.
   - 세션별 마지막 알림 구간(`pct // 10`)을 작은 상태 JSON(최근 30개 세션만 유지)에 저장해 60%·70%·80%처럼 10%p 구간이 올라갈 때만 한 번 출력한다.
   - `/compact` 뒤 구간이 이전보다 낮아지면(`bucket < last`) 상태를 초기화해 나중에 다시 60%를 넘을 때 정상 알림이 뜬다.
3. **2단계 행동 가이드 + 상태줄 상시 표시**:
   - **60% 이상(주의)**: 현재 요청 처리 후 끝난 일이 많으면 `#저장 → /clear`, 진행 중이면 남길 핵심을 담은 `/compact ...` 문장을 스스로 판단해 제안.
   - **80% 이상(필수)**: 끊기 좋은 지점에서 멈추고 반드시 정리 제안.
   - **상태줄(`status`)**: `🟢/🟡/🔴 ctx 62% (12.4만)` 형태로 상시 노출해 사용자도 눈으로 확인 가능.
4. **안전한 자동 설치(`install`)**:
   - 기존 `settings.json`을 백업(`.bak_ctx`)하고 기존 다른 훅·상태줄 설정을 보존하면서 등록하도록 구성했다. 환경변수(`CTX_WINDOW`, `CTX_WARN`, `CTX_MUST`)로 모델 창 크기에 맞춰 조정 가능하다.

## 다음에 할 순서
- [ ] 공용 도구 폴더에 `ctx.py`를 두고 `hook`·`status`·`install` 3가지 모드로 구성한다.
- [ ] `used_tokens()`에서 파일 끝 2MB 역순 탐색, `isSidechain` 제외, `input + cache_creation + cache_read` 3개 합산을 확인한다.
- [ ] 60% 미만 무출력, 10%p 구간당 1회 알림, 압축 후 구간 하락 시 리셋 동작을 샘플 jsonl로 단위 시험한다.
- [ ] `py ctx.py install`로 기존 `settings.json` 백업 후 `UserPromptSubmit` 훅과 `statusLine`을 등록한다.
- [ ] 새 세션을 열어 상태줄에 `ctx %`가 정상 표시되는지 확인한다(jsonl이 없는 보조 AI 도구는 '일감 완료 후 요약 남기고 새 대화' 규약으로 보완).
