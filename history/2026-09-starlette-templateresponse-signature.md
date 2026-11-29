[기록 형식]
제목: Starlette 신버전 Jinja2Templates.TemplateResponse 구식 시그니처 → 500 에러
태그: #fastapi #jinja2 #starlette #auth #migration #주의
프로젝트: 개인 전략 웹페이지 — PJTv2 FastAPI 마이그레이션 (2026-09)

요약:
Starlette 1.x대에서 TemplateResponse의 인자 순서가 바뀌어, 구식 2-인자 호출
TemplateResponse("template.html", {"key": val}) 을 쓰면 context dict가
name 인자 자리에 잘못 들어가면서 Jinja2 템플릿 캐시 키 충돌이 발생한다.
에러 메시지가 "TypeError: cannot use 'tuple' as a dict key (unhashable type: 'dict')"
로 나와서 원인 추적이 매우 어렵다 (템플릿 이름/컨텍스트 문제라고 바로 짐작하기 힘듦).

핵심:
  # 구식 (500 에러 발생)
  templates.TemplateResponse("login.html", {"request": request, "error": None})

  # 신버전 시그니처 (정상)
  templates.TemplateResponse(request, "login.html", {"error": None})
  # request가 첫 번째 위치 인자로 이동, context에 "request" 키 중복 불필요

주의:
- 새 FastAPI + Jinja2 SSR 프로젝트 시작 시 설치된 starlette 버전을 먼저 확인할 것
  (pip show starlette) — 오래된 튜토리얼/예제 코드는 구식 시그니처를 쓰는 경우가 많음
- 이 문제는 서버 기동 시점이 아니라 실제 요청이 들어와서 템플릿을 렌더링할 때만
  발생하므로, 서버가 정상 기동됐다고 안심하지 말고 반드시 요청까지 테스트할 것
