# SQLite 원본 기록 append-only 트리거 + ADD COLUMN 전용 안전 마이그레이션

태그: #sqlite #sqlalchemy #fastapi #migration #audit #성공
프로젝트: CUPPA 근태관리 (2026-10)

## 요약
출퇴근 원본·감사로그는 앱 버그로도 바뀌면 안 됨 → DB 트리거로 UPDATE/DELETE 자체를 차단. 정정은 "보정 이벤트(source=request/admin, ref_id)" 를 **추가**하는 방식. 스키마 변경은 PRAGMA로 컬럼 존재 확인 후 ADD COLUMN만 (Alembic 없이 소규모 앱용).

## 핵심
```python
CREATE TRIGGER IF NOT EXISTS clock_events_no_update BEFORE UPDATE ON clock_events
BEGIN SELECT RAISE(ABORT, 'clock_events is append-only'); END
-- DELETE 도 동일

ADD_COLUMNS = [("schedule_slots", "sub_minus_units", "INTEGER NOT NULL DEFAULT 0")]
cols = {r[1] for r in conn.execute(text(f"PRAGMA table_info({table})"))}
if col not in cols: conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))
```
- init_db() 에서 create_all → ADD_COLUMNS → 트리거 순서로 매번 실행 (멱등)

## 주의
- 테스트 픽스처에서 테이블 비울 때 DELETE 불가 → drop_all + init_db 로 재생성
- 모델에도 server_default 를 맞춰 둘 것 (create_all 신규 DB와 ALTER 기존 DB 동일 결과)
- 마이그레이션 전후 행 수 비교로 데이터 보존 확인
