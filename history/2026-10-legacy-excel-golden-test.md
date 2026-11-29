# 레거시 엑셀을 정답 데이터로 급여 계산 전수 검증 + 정수 연산 재현

태그: #python #openpyxl #testing #단가계산 #성공
프로젝트: CUPPA 근태관리 (2026-10)

## 요약
기존 엑셀 급여대장의 **수식 결과(캐시값)** 를 테스트 정답으로 읽어, 새 계산 모듈이 전 기간·전 직원 1원 단위까지 일치하는지 검증. 엑셀 ROUNDUP/TRUNC를 float 없이 정수 연산으로 재현.

## 핵심
```python
wb = openpyxl.load_workbook(XLSX, data_only=True)   # 수식 대신 마지막 저장된 계산값
# 행마다 (시간 U, 시급 V, 노무비 W, 세액 X, 차감 Y) 읽어 compute_pay 결과와 비교

# 시간은 30분 단위 정수(units, 1unit=0.5h)로 저장
labor      = (wage * units + 1) // 2          # ROUNDUP(wage*hours, 0)
income_tax = gross * 3 // 1000 * 10           # TRUNC(gross*3%, -1)
local_tax  = income_tax // 100 * 10           # TRUNC(income_tax*10%, -1)
```

## 주의
- data_only=True 는 **엑셀에서 마지막으로 저장된 값**만 있음 (openpyxl로 만든 파일은 None) → 없으면 skip
- 합계 행(U 비어 있음)·빈 행 필터링 필수
- 일별 셀 합 = 총 시간인지도 같이 검사하면 입력 오류(예: 하루 40h) 발견 가능
