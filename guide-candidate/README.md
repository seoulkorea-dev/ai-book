# AI-Book 공통 Guide 확정 기준 및 실행 검증

이 디렉터리는 저자가 확정한 공통 Guide와 AI-Book에서 적용 검증 중인 실행 자산이다. Book-kit 전달 및 도서 최종 승인과 구분한다. Book-kit의 기존 restructure-20261210 및 AI-Book work-20261209에는 병합하지 않는다. 기준 원본은 Book-kit 68dcd99799a1f038ff7e9651678fedae2418e15f이다.

- common: 2026-12-10 확정된 공통 Guide 6개 및 별도 검토 대상인 BOOK_SPEC 양식. 규칙 소유와 ID를 유지한다.
- chat/agent: 동일 공통 기준을 적용하는 실행 지침.
- tools/regression_catalog.json: 기존 규칙에 연결한 회귀 검수 사례. 신규 Guide 규칙이 아니며 적용 대상이 없으면 구체적 N/A 사유를 기록한다.
- tools/check_release_evidence.py: 실제 입력에서 추출한 규칙/그림/요청 매체 목록과 검수 기록을 대조하는 읽기 전용 검사기. HTML 어댑터는 figure 안의 그래픽 및 표를 구분한다. 다른 제작 형식, figure 밖의 그래픽, 원자료 및 의미·디자인 판단은 별도 검증한다.

## 시험 및 실행

Python 3.10 이상, 표준 라이브러리. GitHub Actions에서 단위 시험 70개, 공통 규칙 132개·그림 Gate 36개 정적 검사, AI-Book 실제 SVG 회귀 검사를 실행했다. 상세 범위와 인계 조건은 [검증 기록](VALIDATION.md)을 참조한다. 아래 명령은 실제 파일 경로와 고정 기준을 사용해야 한다.

    python -m unittest discover -s guide-candidate/tools -p 'test_*.py' -v
    python guide-candidate/tools/check_release_evidence.py --root . --guide-root guide-candidate/common --source src/revision --source assets --output pdf=proof/interior.pdf --registry guide-candidate/tools/regression_catalog.json --spec docs/BOOK_SPEC.md --revision <source-commit>

검수 기록을 작성한 뒤 같은 실제 입력과 --review <review.json>으로 확인한다. 웹을 요청한 경우 --output web=<output-dir>을 추가한다. inventory 출력은 검수 기록의 inventory 필드에 보존하고 실제 대상 목록은 검수자가 임의로 줄이지 않는다. 검수 기록에는 reviewer, method, date, rules, figures, regressions를 작성한다. 판정은 status, evidence, N/A의 reason으로 기록하고 각 그림에는 checks, comparison, 매체별 locations(path, location)을 기록한다. 검사기는 새로 추출한 실제 inventory와 기록을 비교한다. 잘못된 N/A 또는 근거의 진실성까지 자동 판정할 수 없으므로 REVIEW_GUIDE의 의미 검수 및 저자 승인과 별개다. 증적 검사 종료 0은 evidence_status PASS일 뿐 quality_status는 UNVERIFIED이다. 실패/미확인은 각각 1/2로 반환한다. 검토본 생성, 작업 Commit, 중간 결과 제공을 차단하는 데 이 검사를 사용하지 않는다. 최종 품질 합격 및 출판 확정에서만 필수 기록의 완전성 확인을 적용한다.

검수자는 BOOK_SPEC에서 전체 대상 파일/매체, 승인된 예외, 사용한 규칙의 버전을 먼저 확정한다. 이 도구는 제공된 경로를 검증하며 호출자가 전체 도서 경로를 지정했는지, Git commit의 실체, 출력에 표현된 의미, 별도 권리/기술 검증의 진실성은 확인하지 못한다. AI-Book 검증 전용 CI 연계는 실행 확인했다. 다른 제작 형식, 다른 도서 및 최종 출판 파이프라인의 연계는 별도 시험 대상이다.
