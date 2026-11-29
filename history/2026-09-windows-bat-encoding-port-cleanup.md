제목: Windows .bat 한글 주석 깨짐 + uvicorn 포트 잔여 프로세스 정리
태그: #python #fastapi #windows #주의
프로젝트: 개인 전략 웹페이지 PJTv2 (2026-09)
요약: 실행 .bat이 "닫았다 다시 켜면 안 켜지는" 문제의 두 원인과 해결
함정:
  1) UTF-8로 저장한 .bat의 한글 rem 주석 → cmd가 CP949로 읽어 깨진 바이트를 명령으로 실행
     증상: "'줈洹몄씤'은(는) 내부 또는 외부 명령... 아닙니다" → .bat은 ASCII만 사용
  2) 괄호 블록( for/if ) 안 echo에 ')' 포함 시 블록이 조기 종료
     증상: "...은(는) 예상되지 않았습니다" → 괄호 빼거나 ^) 이스케이프
  3) 이전 서버가 포트를 쥐고 남아 있으면 새 uvicorn 기동 실패
핵심:
  for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":8000 .*LISTENING"') do (
      taskkill /f /t /pid %%p >nul 2>&1
  )
  rem LAN 주소 표시
  for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4" ^| findstr "192.168."') do (
      for /f "tokens=*" %%i in ("%%a") do echo   Same Wi-Fi : http://%%i:8000
  )
  py -m uvicorn main:app --host 0.0.0.0 --port 8000
주의: 짝으로 stop_web.bat(같은 netstat/taskkill 루프) 두면 창 없이 남은 서버도 정리 가능
