제목: 실DB 보호 E2E QA — 앱 복사본 + sqlite backup API + Selenium Edge headless
태그: #python #sqlite #fastapi #qa #성공
프로젝트: 개인 전략 웹페이지 PJTv2 (2026-09)
요약: 운영 중인 로컬 앱의 실제 DB를 오염시키지 않고 등록/삭제/업로드까지 실제 클릭으로 검증
핵심:
  # 1) 운영 서버가 DB를 잠가도 읽기전용 URI + backup API로 일관된 스냅샷
  src = sqlite3.connect(f"file:{SRC}?mode=ro", uri=True); dst = sqlite3.connect(DST); src.backup(dst)
  # 2) 앱 폴더 복사(robocopy /E /XD __pycache__) → 복사본에서 다른 포트로 uvicorn 기동 (DB_PATH가 상대경로일 때)
  # 3) Selenium 4 (selenium-manager가 msedgedriver 자동 준비)
  opts = webdriver.EdgeOptions(); opts.add_argument("--headless=new"); d = webdriver.Edge(options=opts)
  d.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {"width":390,"height":844,"deviceScaleFactor":1,"mobile":True})
  d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": "window.__errs=[];addEventListener('error',e=>__errs.push(e.message))"})
  # localStorage 차단 시뮬레이션
  ...{"source": "Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})"}
  # 4) 종료 후 원본 DB 테이블별 행수 = 시작 전 행수 확인
주의:
  - headless Edge CLI(--screenshot --window-size=390)는 최소 창폭 때문에 모바일 폭이 잘못 렌더됨 → iframe(width=390)로 감싸거나 CDP 에뮬레이션 사용
  - 1280 뷰포트에서 본문폭 비교 시 세로 스크롤바(15px) 감안: documentElement.clientWidth와 비교
  - Claude in Chrome 확장 미연결 시에도 이 방식으로 클릭 검증 가능
