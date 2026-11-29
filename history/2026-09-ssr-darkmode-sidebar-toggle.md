제목: 서버렌더링 앱의 다크모드·사이드바 상태 토글 (깜빡임 없음)
태그: #html #css #javascript #jinja2 #성공
프로젝트: 개인 전략 웹페이지 PJTv2 (2026-09)
요약: SPA 없이 Jinja2 서버렌더링 페이지에서 테마·사이드바 상태를 페이지 이동/새로고침 간 깜빡임 없이 유지
핵심:
  /* 토큰: 라이트 기본 + OS 다크(사용자가 light 고르지 않은 경우) + 명시적 다크 */
  :root { --bg:#fff; --text:#000; }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#000; --text:#fff; } }
  :root[data-theme="dark"] { --bg:#000; --text:#fff; }

  <!-- <head>, CSS 링크보다 먼저: 렌더 전에 상태 적용 -->
  <script>
    try {
      var t = localStorage.getItem("theme"); if (t) document.documentElement.dataset.theme = t;
      if (localStorage.getItem("sidebar") === "closed") document.documentElement.dataset.sidebar = "closed";
    } catch (e) {}
  </script>

  사이드바: >1024px → :root[data-sidebar="closed"] .sidebar { display:none } (상태 저장)
           ≤1024px → position:fixed + transform:translateX(-100%) 드로어, html.drawer-open 토글,
                     백드롭 클릭·Esc로 닫기, matchMedia("(max-width:1024px)").change 시 drawer-open 해제
  로그인처럼 레이아웃이 다른 화면은 base.html에 {% block public %}를 따로 두고 분기
주의:
  - localStorage는 반드시 try/catch (차단·시크릿 모드에서 예외 → 스크립트 전체 중단 방지)
  - 모바일 드로어 토글은 PC 접힘 상태(localStorage)를 건드리지 않게 분리
  - inline-flex 버튼 안의 span은 getComputedStyle display가 'block'으로 나옴 (테스트 시 'inline' 비교 금지, != 'none'으로 판정)
