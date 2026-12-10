# 공통 실행 도구 및 검수 기록 규격

2026-12-10 저자의 수정 지시에 따른 실행 규격 확정안. 개별 Guide의 버전 및 승인 상태는 원문 관리 표가 기준이다. 도구의 검사 결과, 원고 품질 판정, 출판 승인은 별개다. Python 3.10 이상 표준 라이브러리를 사용한다.

## 정적 검사 (확정)

    python guide-candidate/tools/check_all.py --guide-root guide-candidate
    python guide-candidate/tools/check_all.py --html-dir /path/to/html --svg-dir /path/to/svg
    python -m unittest discover -s guide-candidate/tools -p 'test_*.py' -v

| 검사 | 규칙 | 판정 범위 |
|---|---|---|
| 가이드 메타데이터 및 참조 | Q-017, Q-001 | 버전, 상태, 정의·중복·소유 문서·연속 ID·범위·상대 경로 |
| HTML 구조 및 링크 | Q-013 | 중복 ID, 로컬 파일, HTML 앵커 |
| 캡션 번호 | S-017, F-020 | 인식 가능한 명시 번호 중복 |
| 문체 후보 | W-009, W-016, Q-004 | 문맥 및 예외 확인용 후보 |
| 독립 SVG | F-022, C01, C02 | XML, ID, 속성 내부 참조 |

가이드 정보는 details.guides.metadata에 파일별 version, status로 출력한다. 번호 범위는 기본 페이지 단위이며 도서가 단일 번호 체계이면 --number-scope book을 지정한다. 자동 검사 범위를 넘어서는 문맥과 렌더 품질은 별도 확인한다.

## 그림 기록 검사 (확정)

    python guide-candidate/tools/check_figure_evidence.py --root . --inventory figure-inventory.json --review figure-review.json

다음은 입력 형식 예시다. 파일명은 예시이며 실제 기록 경로를 사용한다.

목록:
~~~json
{
  "revision": "book-revision-1",
  "media": ["pdf"],
  "outputs": {"pdf": {"path": "proof/interior.pdf"}},
  "figures": [{"id": "fig-1", "source": {"path": "src/ch01.html"}}]
}
~~~

검수 기록:
~~~json
{
  "revision": "book-revision-1",
  "figures": [{
    "id": "fig-1",
    "source": {"path": "src/ch01.html"},
    "gates": {"A": "PASS", "B": "PASS", "C": "PASS", "D": "PASS"},
    "failures": [],
    "outputs": {"pdf": {"path": "proof/interior.pdf", "location": "p. 10", "comparison_status": "PASS"}}
  }]
}
~~~

PASS의 상세 근거는 별도 반복 기록하지 않는다. FAIL은 failures 배열에 rule, reason 및 필요 시 gate를 남긴다. N/A는 {"status":"N/A","reason":"승인된 예외 사유"}로 기록한다. UNVERIFIED는 필수 검수 미확인 상태이며 최종 합격이 아니다. 요청 매체는 로컬 path 또는 HTTP(S) url과 location을 사용한다. 로컬 파일의 존재와 목록 일치만 검사하며 원격 URL의 접근 및 시각 반영은 검수자가 확인한다. 그림이 없는 원고는 빈 목록이 가능하다.

## 최종 합격 기록 검사 (확정)

    python guide-candidate/tools/check_release_evidence.py --root . --guide-root guide-candidate/common --source src/revision --output pdf=proof/interior.pdf --revision <source-commit>
    python guide-candidate/tools/check_release_evidence.py --root . --guide-root guide-candidate/common --source src/revision --output pdf=proof/interior.pdf --revision <source-commit> --review release-review.json

첫 명령은 실제 파일과 HTML의 그림 목록을 출력한다. 두 번째 명령은 동일 입력 범위의 요약 검수 기록을 확인한다. 회귀 목록, 파일별 해시 및 BOOK_SPEC은 필수 입력이 아니다. 명세 파일을 별도 검수하거나 참조 대상으로 명시할 때만 --spec docs/BOOK_SPEC.md를 선택적으로 추가한다. 지정하지 않으면 spec_files는 빈 목록이다. 명시한 경로의 존재 확인은 명세 내용의 정합성 판정과 구분한다.

~~~json
{
  "revision": "book-revision-1",
  "gates": {
    "PLAN": "PASS", "STRUCTURE": "PASS", "WRITING": "PASS",
    "FIGURE": "PASS", "REVIEW": "PASS", "OPS": "PASS"
  },
  "failures": [],
  "figures": {
    "src/ch01.html#fig-1": {
      "gates": {"A": "PASS", "B": "PASS", "C": "PASS", "D": "PASS"},
      "failures": [],
      "outputs": {"pdf": {"path": "proof/interior.pdf", "location": "p. 10", "comparison_status": "PASS"}}
    }
  }
}
~~~

6개 Guide의 요약은 적용 필수 기준 전체를 실제로 검수한 결과를 나타낸다. 그림별 기록은 Gate A~D로 요약한다. 개별 규칙을 검수하지 않아도 된다는 뜻이 아니다. 필수 판정의 미확인, 미해결 FAIL, 누락, 잘못된 매체 위치는 오류로 기록한다. 다른 출력 버전이 있는 경우 선택적 --version output=proof-2 등을 추가하고 검수 기록의 versions에 동일한 값을 기록한다. 단독 그림 검사에서는 목록과 검수 기록에 같은 versions를 제공할 수 있다. 버전 문자열의 진실성, Git Commit의 실체, URL 접근, 렌더 및 의미 품질은 자동 확인하지 않는다. 변경 원고나 기준의 영향 범위는 REVIEW_GUIDE Q-014에 따라 재검수한다.

## SVG 및 참고 사례

    python guide-candidate/tools/check_svg_regressions.py --source <HTML 원고 경로> --spec <노드 명세 JSON> --guide guide-candidate/common/FIGURE_GUIDE.md

SVG 원본의 색상, 글자 크기, 연결선 및 노드 속성을 확인한다. 자동 검토 후보와 원고의 품질 판정을 구분한다. regression_catalog.json은 참고 자료이며 최종 합격의 필수 입력이 아니다.

## 결과 해석

각 도구의 automatic_status, evidence_status 또는 source_check_status는 해당 검사 범위의 PASS, FAIL, UNVERIFIED를 나타낸다. 종료 코드 0/1/2는 각각 해당 상태다. quality_status는 자동으로 확정하지 않는다. JSON 파일과 특정 프로그램의 사용 자체를 Guide의 필수 합격 조건으로 강제하지 않는다. 과거 검증 및 이관 이력은 [검증 기록](../VALIDATION.md)과 Git 이력에서 확인할 수 있다.
