# 공통 실행 도구 및 이관 상태

신규 공통 검사기는 원고를 수정하거나 Git 병합·배포하지 않는다. 기존 실행 자산은 원본 그대로 archive에 보존한다. 자동 검사 결과와 의미·렌더링·출판 합격은 분리한다(O-007, Q-017). 후보 기준의 승인 전에는 출판 합격 Gate로 사용하지 않는다.

## 신규 공통 검사기 (후보)

이 도구를 선택하면 Python 3.10 이상과 표준 라이브러리를 사용한다. 아래 명령 및 JSON 형식은 해당 도구의 인터페이스이며 공통 Guide의 필수 검수 방법이나 별도 파일 생성 요구가 아니다. Chat과 Agent에서 사용 가능한 수단으로 REVIEW_GUIDE 5절의 동일한 검수 범위를 확인한다.

```sh
python tools/check_all.py --guide-root .
python tools/check_all.py --html-dir /path/to/html --svg-dir /path/to/svg
python tools/check_all.py --guide-root . --expected-guide-digest <recorded_digest>
python -m unittest discover -s tools -p 'test_*.py' -v
```

검사 대상은 호출자가 승인한 경로를 명시한다. HTML의 번호 범위는 기본적으로 페이지 단위이며 도서 전체가 단일 번호 체계인 경우에만 `--number-scope book`을 지정한다. 기준 digest는 이전에 기록한 승인 기준과 비교할 때 사용하며 SHA-256 값이다. Git commit SHA와는 구분한다.

| 검사 | 현행 규칙 | 판정 범위 |
|---|---|---|
| 가이드 메타데이터 및 참조 | Q-017, Q-001 | 정의·중복·소유 문서·연속 ID·범위·상대 경로·기준 digest |
| HTML 구조 및 링크 | Q-013 | 중복 ID, 로컬 파일, 파싱된 HTML 앵커 |
| 캡션 번호 | S-017, F-020 | 인식 가능한 명시 번호의 중복, 지정 범위만 |
| 문체 후보 | W-009, W-016, Q-004 | 문맥 및 예외를 확인할 후보만 출력, 자동 실패 금지 |
| 독립 SVG | F-022, C01, C02 | XML·ID·속성 내부 참조; 텍스트 속성과 외부 참조는 후보 |

JSON의 automatic_status는 실행한 자동 검사의 PASS, FAIL, UNVERIFIED를 나타낸다. 종료 코드는 각각 0, 1, 2이다. 검사 대상이 없거나 읽을 수 없으면 미확인으로 기록하며, 확인된 오류가 있으면 FAIL을 우선한다. quality_status는 별도 판단 전까지 UNVERIFIED이다. candidates는 실패 건수가 아니다. 자동 PASS는 검사하지 않은 기준에 대한 합격을 의미하지 않는다.

번호 형식이 인식되지 않는 캡션, HTML 의미 구조, 조사와 문체, 표 구성·줄바꿈, 외부 링크·배포 기준 URL, CSS·인라인 SVG·실제 그림 배치 및 조판, 원자료 검증, 도서별 예외는 별도로 확인한다. 필수 검사 실행 여부 및 범위는 BOOK_SPEC과 REVIEW_GUIDE에 따라 판단한다. 도서별 검사 설정을 임의로 고정하지 않는다.

## 기존 도구 이관 목록

| 기능 | 기존 원본 (../archive/pre-restructure-20261210/book/ 기준) | 이관 상태 |
|---|---|---|
| 번호 및 조사 | lint/check_numbers.py | 번호 중복 부분 대체; 조사·번호 순서·특수 번호는 별도 검수 |
| 구조 | lint/check_structure.py | HTML ID·로컬 링크 부분 대체; 전체 장 의미 구조는 별도 |
| 문체 후보 | lint/check_style.py, lint/banned.txt | 핵심 표현 후보만 신규 검사; 기존 일괄 금칙어 차단은 비활성 |
| 규칙 검사 | lint/check_rules.py | 신규 가이드 ID·참조·상태 검사로 부분 대체; 도서별 규칙 실행은 미검증 |
| 통합 검사 | tools/check_all.py | 신규 읽기 전용 검사 및 실행 상태 분리; 기존 빌드 연쇄 실행은 비활성 |
| 빌드 | tools/build.py | 도서별 경로·의존성·출력 시험 전, 원본 보존 |
| 변경 비교 | tools/change_summary.py | 원본 보존; Q-015 적용 및 실행 시험 전 |
| 링크 검사 | tools/link_report.py | 로컬 링크·HTML 앵커 부분 대체; 외부 링크와 사이트 기준 경로 미검증 |
| 재번호 | tools/renumber.py | 원본 보존; 수정 도구이므로 별도 승인·회귀 시험 필요 |
| 독창성 후보 | tools/similarity_check.py | 원본 보존; 비교 자료·권리·의미 판정 및 실행 시험 필요 |
| 배포 검증 | tools/verify_site.py | 원본 보존; 실제 배포 환경과 승인된 URL 필요 |
| Agent 전용 동기화 | tools/sync_kit.py | 원본 보존; 대상 Agent 제품의 경로·버전 시험 필요 |

도서별 실습 검사 원본: ../archive/harness-book/tools/check_tasks.py. 실습 환경과 기대 결과의 별도 실행 시험 전까지 비활성한다.

## 시험 이력

2026-12-10: Python 표준 라이브러리 unittest 21개 실행, 실패 0건, 건너뜀 0건. 로컬에서 검증한 두 Python 파일의 Git blob SHA가 저장소 반영본과 일치한다. 현행 가이드 전문 10개는 원격 GitHub 원문을 별도 정적 검사로 확인했다. 실제 도서 및 Agent 제품별 실행 시험은 아직 하지 않았다. 자세한 근거는 [이관 검수 기록](https://github.com/seoulkorea-dev/book-kit/blob/68dcd99799a1f038ff7e9651678fedae2418e15f/archive/restructure-20261210-review.md)을 참조한다.

## 그림 검수 기록 및 반영 확인 검사 (후보)

`python tools/check_figure_evidence.py --root <자료 루트> --inventory <독립 목록 JSON> --review <검수 기록 JSON>`

Q-011/Q-015의 기록 완전성과 SHA-256 파일 동일성만 점검한다. 호출자는 현재 원고에서 추출한 그림 목록과 의도된 최신 매체별 출력 파일을 검수 기록과 독립적으로 지정한다. 원고 및 렌더 파일 경로는 루트에 상대적으로 기록한다. 원고 파일 단위 해시는 같은 파일 내 여러 그림에 공유할 수 있다. 그림 ID별 검수 위치와 실제 의미·형상 확인은 사람이 또는 해당 검수 역할이 수행한다. 이 도구는 원고의 그림을 자동 추출하거나 Git Commit의 실체를 검증하거나 PDF의 그림을 인식하거나 근거 문장의 진실성을 검증하지 않는다. 출력 파일의 해시는 렌더 결과의 품질을 보장하지 않는다. 단일 파일 매체별 시험용 인터페이스이며 다중 HTML/EPUB 파일은 파일별 범위를 명시하여 검사하거나 향후 목록 형식을 확장한다. 전체 품질 상태는 항상 UNVERIFIED로 유지한다. 기존 check_all.py와 별도이며 후보의 승인 전 자동 차단 조건으로 연결하지 않는다.

입력 필드: 공통으로 source_commit, guide_commit, book_spec_digest, environment. inventory는 media(매체 ID 목록), outputs(매체별 path, sha256), figures(id, source:{path, sha256})를 포함한다. review는 figures(id, source, reviewer, method, date, checks: 25개 F ID와 36개 Gate ID별 status/evidence, outputs: 매체별 path/sha256/location/comparison_evidence/comparison_status/source_sha256)를 포함한다. N/A는 evidence에 사유를 기재한다. 출력은 automatic_status, quality_status, errors이며 종료 코드 0/1/2는 PASS/FAIL/UNVERIFIED이다. 실제 시험의 전체 결과는 별도 검수 기록에서 확인한다.


## 통합 근거 완전성 검사와 회귀 검수 목록 (AI-Book 검증 후보)

check_release_evidence.py와 regression_catalog.json은 Q-015/O-012/O-020의 확인을 보조하는 선택적 실행 자산이다. 기존 check_all.py는 정적 자동 검사, check_figure_evidence.py는 그림별 단독 검수 기록 확인, check_release_evidence.py는 최종 통합 검수 기록의 독립 목록·동일성 확인에 사용한다. 새 도구는 기존 자동 검사와 의미 판단을 대체하지 않는다. 형식에 관계없이 REVIEW_GUIDE 5절에 따른 수동 대조 또는 동등한 방법을 사용할 수 있다. 검토용 빌드에는 최종 합격 게이트를 강제하지 않는다. [실행 방법](../README.md)을 참조한다.

## SVG 회귀 검사 (후보)

`python tools/check_svg_regressions.py --source <HTML 원고 경로> --spec <노드 명세 JSON> --guide common/FIGURE_GUIDE.md`

도서별 의미 노드 명세는 원고를 읽고 독립적으로 결정한다. 기본 색상과 글자 크기, 연결선 기준은 지정한 Guide에서 읽는다. 상속된 SVG 속성, 마지막 직선 구간 및 화살촉 길이, 글자 크기, 명세된 F3/F5 노드의 원본 속성을 검사한다. 연결선 기하 계산은 보수적인 검토 후보이며, 렌더링, 접점, 실제 의미 및 전체 품질 판정은 별도이다. 노드 명세가 없는 그림은 미확인으로 기록한다. AI-Book의 실제 회귀 시험은 [검증 기록](../VALIDATION.md)에 있다.
