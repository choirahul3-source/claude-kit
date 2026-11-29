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