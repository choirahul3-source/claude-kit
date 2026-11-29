# HTMX 부분 갱신에서 오류 메시지 표시 — 4xx 대신 200 + 오류 조각

태그: #htmx #fastapi #jinja2 #html #주의
프로젝트: CUPPA 근태관리 (2026-10)

## 요약
HTMX는 기본 설정에서 4xx/5xx 응답을 화면에 swap 하지 않음 → "이미 출근 상태입니다" 같은 업무 오류가 사용자에게 안 보임. 업무 검증 오류는 **200 + 같은 조각(오류 문구 포함)** 으로 돌려준다.

## 핵심
```python
except ValidationError as e:
    db.rollback(); error = e.message
tpl = "partials/clock_card.html" if request.headers.get("hx-request") else "me/home.html"
return templates.TemplateResponse(request, tpl, ctx)   # status 200
```
```html
<button hx-post="/me/clock/in" hx-target="#clock-card" hx-swap="outerHTML" hx-disabled-elt="this">
```
- 로그인 만료 등 리다이렉트는 HTMX 요청이면 `HX-Redirect` 헤더로 응답

## 주의
- 진짜 서버 오류(500)까지 200으로 숨기지 말 것 — 사용자 입력 검증 오류만
- hx-disabled-elt 로 연타 중복 기록 방지
