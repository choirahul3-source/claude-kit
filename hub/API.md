# kit 관리 페이지 — 서버·화면 약속 (spec_v2 16장 1단계)

서버 `hub/hub.py`(Claude) · 화면 `hub/index.html` 한 장(Antigravity, CSS·JS 안에 넣기, 외부 CDN·라이브러리 없음, 다크모드 = `prefers-color-scheme` + 토글, 전체 50KB 이하 목표).
실행: `py hub/hub.py` → http://127.0.0.1:8765 (이 PC에서만). 모든 응답 JSON, 오류는 `{"ok": false, "error": "쉬운 한국어"}` + 4xx.

| 주소 | 하는 일 | 응답 |
|---|---|---|
| `GET /` | index.html | HTML |
| `GET /api/info` | 기본 정보 | `{"kit": "C:\\...\\claude-kit", "version": "커밋 앞 7자리", "skills": 9}` |
| `GET /api/skills` | 스킬 목록 | `[{"name":"cfo","description":"…","model":"claude-…","agy_model":"inherit","linked":true}]` (linked = 사용자 폴더 .claude\skills에 연결돼 있나) |
| `GET /api/skills/{name}` | 스킬 본문 | `{"name":"cfo","text":"SKILL.md 전체(마크다운)"}` |
| `GET /api/rules` | 규약 | `{"cowork_block":"마크다운","readme":"마크다운"}` |
| `GET /api/capabilities` | 누가 잘하나 | capabilities.json 그대로: `{"updated":"YYYY-MM-DD","rows":[{"task":"일","lead":"Claude"|"Antigravity"|"둘 다"|"만든 쪽의 반대편","why":"이유","status":"확인됨"|"확인 필요"}], "rules":["규칙 문장"]}` |
| `GET /api/key` | 키 상태 | `{"set":true,"last4":"ab12"}` (키 자체는 절대 안 줌) |
| `POST /api/key` | 키 저장 `{"key":"…"}` | `{"ok":true,"last4":"ab12"}` |
| `DELETE /api/key` | 키 지우기 | `{"ok":true}` |
| `POST /api/key/test` | 저장된 키로 짧은 호출 | `{"ok":true,"message":"사용 가능 — 모델 gemini-…"}` / `{"ok":false,"error":"…"}` |
| `GET /api/connections` | MCP 연결 상태 | `{"claude":["이름",…],"antigravity":["이름",…]}` |
| `POST /api/yt` | 유튜브 요약 `{"url":"…","mode":"auto"|"subs"|"video"}` | `{"ok":true,"source":"자막"|"제미나이(영상)","title":"…","summary":"마크다운"}` (수십 초 걸릴 수 있음 — 화면은 '요약 중…' 표시) |

| `POST /api/search` | 제미나이 검색 `{"q":"질문","deep":false}` | `{"ok":true,"model":"gemini-…","answer":"마크다운","sources":[{"title":"…","url":"https://…"}],"queries":["검색어",…]}` (수십 초) |

화면 탭: 스킬 · 누가 잘하나 · 규약 · 키·연결(키 입력칸 type=password·[저장][시험][지우기]·연결 목록) · 유튜브(주소 칸·방식 선택·[요약]·결과). '지금' 탭은 2단계.
마크다운은 작은 자체 함수로(제목·목록·표·코드 블록·굵게·`코드`) — 라이브러리 금지. 글자는 쉬운 한국어.
