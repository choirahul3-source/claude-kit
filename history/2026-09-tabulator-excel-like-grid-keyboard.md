# Tabulator 6 엑셀형 입력 그리드 — 편집 상태 판단·방향키·조회창 패턴

태그: #javascript #tabulator #grid #keyboard #excel-like #dialog #성공 #주의
프로젝트: 개인 전략 웹페이지 (전표입력, 2026-09)
결과: QA 통과 (그리드·방향키·조회창 테스트 100여 건)

## 요약
Tabulator 6(selectableRange + input 편집기)으로 엑셀처럼 입력하는 그리드를 만들 때 생긴 함정 3가지와 해결책.

## 함정 1 — 값이 그대로면 편집 종료 이벤트가 안 옴 (#주의)
- 셀 편집을 **값 변경 없이** Enter로 확정하면 `cellEdited`, `cellEditCancelled`가 **둘 다 발생하지 않음**
- `cellEditing`에서 `editingCell = cell`로 켜 두고 위 이벤트에서 끄는 방식은, 상태가 남아서 이후 Enter 이동·타이핑이 전부 막힘
- 해결: 편집 중인지는 DOM으로 판단
```js
function isEditing() { return !!gridEl.querySelector(".tabulator-cell.tabulator-editing"); }
// Enter 처리 후
setTimeout(function () { if (isEditing()) return; editingCell = null; moveNext(cell); }, 0);
```

## 함정 2 — list 편집기(드롭다운)는 방향키와 충돌 (#주의)
- `editor: "list"`는 편집 중 ↑↓를 목록 이동에 써서 셀 이동이 안 되고, 그 상태로 Enter를 누르면 **다른 값이 선택되는** 위험이 있음
- 해결: 일반 `input` 편집기로 두고,
  - 정확히 일치하는 이름이면 바로 확정
  - 일부만 입력했으면 `<dialog>` 조회창(검색 + 목록, ↑↓·Enter·Esc·더블클릭)
  - F2로 전체 조회
- 조회창에서 고른 뒤 `cell.setValue(name); row.reformat(); compute(); moveNext(cell)` 순서로 처리

## 방향키를 엑셀처럼
- 그리드 요소에 **capture 단계** keydown을 걸고 `preventDefault()` + `stopPropagation()`을 호출. 그러면 입력칸과 Tabulator의 bubble 핸들러까지 이벤트가 가지 않음
- 편집 중 방향키: `input.blur()`로 값 확정 → `setTimeout`에서 이웃 셀 `selectCell` → 표 영역(`.tabulator-tableholder`)에 `focus({preventScroll:true})`
- 표 밖에 포커스가 있을 때도 document keydown에서 방향키를 표로 넘김. 단 input·dialog·팝오버 안에서는 넘기지 않음
- 페이지 자체에 스크롤이 생기면 방향키가 페이지를 굴리므로, 표 높이를 `doc.scrollHeight - clientHeight`만큼 줄여 딱 맞춤(`table.setHeight`, resize 시 다시 계산)
- Shift+Space로 행 선택: `range.setBounds(첫 보이는 셀, 마지막 보이는 셀)`
- `selectableRangeClearCells`는 끄고 Delete를 직접 처리 → 입력 칸만 비움(식별자 열 보존)

## 테스트 팁
- Selenium Edge headless의 `ActionChains.send_keys`로 실제 키 순서를 재현하고, 각 단계에서 `{활성 셀, 편집 중인 필드, 포커스 요소}`를 출력하면 원인이 바로 보임
- 관련 기록: [실DB 보호 E2E QA](2026-09-safe-e2e-qa-sqlite-copy-selenium.md)

## 함정 3 — 한글 입력기(IME)의 'Process' 키 (#주의, 2026-09-26 추가)
- 한글 모드에서는 Windows 입력기가 방향키·한/영 키 등을 `key="Process"`(keyCode 229)로 보내는 경우가 있다
- "선택 상태에서 Process 키 = 한글 입력 시작 → 편집 열고 입력칸 비우기"로 처리하면, **방향키로 돌아다니기만 해도 셀 내용이 지워진다** (빈 값이 다음 이동이나 클릭 때 확정됨)
- 해결:
  - 실제 키는 `e.code`로 판단한다. `Process` + `Arrow*`는 이동으로 처리하고, 한/영(Lang1·AltRight)·기능키는 무시
  - 한글 입력 시작 시 기존 값을 비우지 말고 `input.select()`로 전체 선택 → 조합 글자가 선택 영역을 대체하고, 조합이 없으면 원래 값이 남음
  - 편집 중에는 `e.isComposing`인 동안 방향키를 가로채지 않음 (조합 확정 후 오는 진짜 방향키 keydown으로 처리)
- 테스트: CDP `Input.dispatchKeyEvent`(key=Process, windowsVirtualKeyCode=229, code=ArrowLeft), `Input.imeSetComposition`·`Input.insertText`로 한글 조합을 재현할 수 있음
