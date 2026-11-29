# QA: 독립 코드리뷰 에이전트 + 임시 DB 블랙박스 프로브 병행

태그: #qa #fastapi #testing #python #성공 #주의
프로젝트: CUPPA 근태관리 (2026-10)

## 요약
코드를 짠 쪽의 테스트는 같은 맹점을 공유함 → ① 업무 규칙만 넘겨준 독립 리뷰 에이전트(읽기 전용)가 코드 검토 ② 동시에 임시 데이터 폴더(CUPPA_DATA_DIR=tempdir)로 앱을 띄운 TestClient 프로브로 권한 매트릭스·잘못된 입력·마스킹을 일괄 점검 (개발 DB 보호). 두 결과를 합쳐 심각도 분류.

## 핵심
```python
os.environ["CUPPA_DATA_DIR"] = tempfile.mkdtemp()      # app import 전에
c = TestClient(app, raise_server_exceptions=False)    # 500을 예외 대신 상태코드로
check("직원 POST /admin/... 차단", r.status_code == 403)
check("잘못된 입력 → 500 아님", r.status_code < 500)
```
- 이번에 잡은 것: 하루 상한이 일부 입력 경로에만 적용됨, 약속한 관리자 기능 누락, 잘못된 쿼리 파라미터 500

## 주의 (실패 경험)
- TestClient 는 기본으로 **리다이렉트를 따라감** → POST 결과 500이 실제로는 리다이렉트된 다음 페이지(잘못된 period 파라미터)의 오류였음. 원인 추적 시 follow_redirects=False 로 분리할 것
- "상한 검사"처럼 여러 경로에 걸친 규칙은 공통 함수 하나로 모으고 모든 경로가 호출하는지 테스트
