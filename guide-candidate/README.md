# AI-Book 공통 Guide 및 실행 검증

이 디렉터리의 common/은 AI-Book 집필 및 검수를 통해 개선하는 공통 Guide의 현행 작업 기준이다. 개정된 검사 인터페이스는 2026-12-10 저자 수정 지시를 반영한 확정안이다. 개별 Guide의 실제 버전과 승인 상태는 각 파일 상단 관리 표를 따르며, 도서의 최종 품질 판정 및 출판 승인은 별도다. Book-kit 및 다른 작업 브랜치에는 임의 병합하지 않는다.

- common/: 공통 Guide 6종 및 BOOK_SPEC_TEMPLATE 보조 양식.
- tools/check_all.py: Guide 버전·상태·규칙·참조, HTML/SVG 정적 검사.
- tools/check_figure_evidence.py: 그림별 Gate A~D와 요청 매체의 반영 기록 확인.
- tools/check_release_evidence.py: 6개 Guide의 요약 판정과 그림·출력 기록의 누락 및 미해결 FAIL 확인.
- tools/check_svg_regressions.py: SVG 원본의 기술적 검사 및 검토 후보 탐지.
- tools/regression_catalog.json: 과거 사례 참고 자료. 별도 목록 또는 재현 시험은 최종 합격의 필수 조건이 아니다.
- chat/, agent/: 실행 방식별 안내.

## 실행 규격 (확정)

Python 3.10 이상, 표준 라이브러리. 아래 CLI와 JSON은 선택적 검사 도구의 인터페이스이며 Guide가 요구하는 유일한 검수 방법이 아니다. 수동 대조 또는 동등한 검수 방법을 사용할 수 있다.

    python guide-candidate/tools/check_all.py --guide-root guide-candidate
    python -m unittest discover -s guide-candidate/tools -p 'test_*.py' -v
    python guide-candidate/tools/check_release_evidence.py --root . --guide-root guide-candidate/common --source src/revision --source assets --output pdf=proof/interior.pdf --revision <source-commit>

실제 경로와 현재 버전 또는 Git Commit ID를 사용한다. 웹을 요청한 경우 --output web=<output-dir-or-URL>을 추가한다. 첫 실행은 실제 대상 목록을 출력하며, 검수 기록을 검사할 때 같은 입력에 --review <review.json>을 추가한다. 이전 회귀 카탈로그는 필요하지 않다.

검수 기록은 revision, gates(6개 Guide별 요약), failures(미해결 오류의 규칙 ID와 사유), figures(그림별 Gate A~D, failures, 매체별 outputs)를 사용한다. 그림 수는 원고에서 확인하며 특정 수량으로 고정하지 않는다. 공통 revision은 원고, 명세, Guide 및 출력물의 동일 검수 기준 버전을 나타낸다. 다른 버전을 함께 적용하는 경우 선택적 --version ARTIFACT=VERSION을 지정하고 검수 기록의 versions 필드에 동일하게 명시한다. 상세 형식은 [실행 도구 안내](tools/README.md)를 참조한다.

검사 결과 PASS는 기록 또는 자동 검사 범위의 통과를 뜻한다. 전체 품질의 자동 확정을 의미하지 않는다. 명시적인 FAIL, 미확인 필수 판정, 누락 판정은 해소해야 한다. 검토용 빌드나 작업 Commit, 중간 결과 제공은 이 선택적 검사 도구의 미실행으로 차단하지 않는다. 과거 검증 기록은 [검증 이력](VALIDATION.md)에 보존한다.

공통 Guide 6종 품질 검수에는 BOOK_SPEC을 필수 입력으로 요구하지 않는다. 도서 명세 자체의 작성 및 정합성 검수는 별도 요청 범위로 구분한다. 적용 범위와 승인 기준은 OPS_GUIDE(O-001)를 따른다.
