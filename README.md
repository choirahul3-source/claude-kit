# claude-kit — 내 AI 도구 세트 (비공개)

Claude Code·Antigravity가 같이 쓰는 스킬 9개 + 개인 개발 위키(history).

| 폴더·파일 | 내용 |
|---|---|
| `skills/` | cfo(기획)·backend·frontend·qa(오류 체크)·context(기록)·session(#저장·#불러오기)·history·update·**cowork(Claude·Antigravity 동시 작업)** |
| `history/` | 프로젝트를 넘어 쓰는 구현 노하우 |
| `setup.bat` | 이 PC에 연결 (사용자 폴더 `.claude\skills`·`.claude\history` → 이 폴더) |
| `update.bat` | 깃허브에서 최신 받기 + 새 스킬 연결 |
| `push.bat` | 이 PC에서 고친 것 깃허브에 올리기 (Claude에게 "스킬 깃허브에 올려줘"라고 해도 됨) |

## 새 PC에서 (한 번)
1. Git·Python 설치 → `git clone https://github.com/choirahul3-source/claude-kit.git %USERPROFILE%\claude-kit`
2. `claude-kit\setup.bat` 더블클릭 → Claude Code 다시 시작
3. 프로젝트 폴더에서 Claude에게 `#설치` → cowork 규약·스킬이 그 프로젝트에 깔림(Antigravity용 `.agents/` 포함)
4. 프로젝트마다 한 번: Antigravity 대기 명령 '항상 허용', VS Code '자동 작업 허용'(보안 설정이라 직접)

## 고칠 때
- 스킬은 이 폴더가 원본(사용자 폴더 `.claude\skills\…`는 이 폴더로 가는 연결). 고친 뒤 `push.bat`, 다른 PC는 `update.bat`
- 프로젝트에 이미 깔린 사본을 최신으로: 그 프로젝트에서 `#설치` 다시
- 스킬 파일에는 **프로젝트 전용 내용을 적지 않는다**(QA 통과 목록은 각 프로젝트 `.claude/context/qa_passed.md`)
## bat이 막힌 PC — Claude(또는 Antigravity)에게 맡기기
사용자는 "https://github.com/choirahul3-source/claude-kit 받아서 적용해줘"라고만 한다. 받은 AI는 아래를 순서대로:
1. `git clone https://github.com/choirahul3-source/claude-kit.git "$HOME\claude-kit"` (이미 있으면 `git -C "$HOME\claude-kit" pull`)
2. `$HOME\.claude\skills`가 없으면 만든다. `skills\` 안 폴더마다, 그리고 `history`를:
   - 사용자 폴더 쪽에 같은 이름의 진짜 폴더가 있으면 `<이름>.old_날짜`로 **`.claude` 밖**(`$HOME\claude_backup_old_날짜\`)에 옮겨 보관(스킬 폴더 안에 두면 같은 스킬이 두 번 읽힘)
   - PowerShell `New-Item -ItemType Junction -Path "$HOME\.claude\skills\<이름>" -Target "$HOME\claude-kit\skills\<이름>"` (history는 `$HOME\.claude\history` → `claude-kit\history`). 관리자 권한 필요 없음
   - 연결도 막힌 PC면 **복사**로 대신하고, 고친 뒤엔 kit 폴더에도 같이 반영해 push한다고 사용자에게 알린다
3. 사용자에게 "Claude Code 다시 시작 → 프로젝트에서 #설치"를 안내. 결과는 cowork 보고 모양(✅🙋⏳🔍)으로
## kit 관리 페이지 (spec_v2 16장)
- 열기: `py hub/hub.py --open` (주소창 없는 창으로 http://127.0.0.1:8765) — bat이 막혀도 됨, 또는 Claude에게 "kit 페이지 열어줘"
- 탭: 스킬 · 누가 잘하나(`capabilities.json`) · 규약 · 키·연결(제미나이 키 저장·시험, MCP 연결 보기) · 유튜브 요약
- 키는 `%USERPROFILE%\.claude-kit-secrets.env`에만(깃허브에 안 올라감), 페이지는 이 PC에서만 열림
- 필요한 패키지: `py -m pip install fastapi uvicorn yt-dlp google-genai`

## 유튜브 요약 (Claude·Antigravity 공용)
`py tools/yt.py <주소>` — 자막이 있으면 자막으로, 없으면 제미나이가 영상을 직접 봄(키 필요). `--mode subs|video`, `--raw`(자막 글만 — 부른 AI가 요약)

## 대화 길이 지킴이
`py tools/ctx.py install` — 대화가 60% 넘으면 Claude가 정리(/compact 또는 #저장 후 /clear)를 제안, 상태줄에 `ctx N%`. setup.bat이 자동 실행.
