# AI-Book 재작성 7 후속 검수 기록 (2026-12-10)

- 기준 원고 및 Guide commit: 1f04b55be9eb72547ab7c9ca1c87bebb19f3e555
- 작업 범위: 저자 최종 승인 직전까지. Harness-book 제외. Book-kit 이관, main 병합, 저자 승인 및 공개 배포 보류.
- 자체 검수이며 독립 검수 및 실제 독자 시험 아님.

## 현행 기록과 자동 검사 확인

- 기준 브랜치 최신 Actions 48495362937: success. 공통 검사기 시험, 정의·참조, 그림 회귀 시험 및 근거 업로드의 성공을 확인했다. 이 워크플로는 원고 전체 합격 또는 웹 배포를 보장하지 않는다.
- 원격 원본 시작하며, 12장, 마치며, 부록 1·2의 16개 파일 조회 및 구조·대표 단정 표현 후보 확인. 전수 문장 의미 판정은 미완료다.
- 7장의 기본 정제, 충돌 격리 및 복구 코드가 이미 반영되어 있음을 확인했다(기준 코드 blob abc908d53da8f4a90ef566e380738973c699e539). 이전 기록의 미완료 항목을 무조건 재수정하지 않는다.

## 지적과 수정 (Q-006, Q-007, Q-014, Q-015)

| ID | 위치 | 문제 및 근거 | 조치와 상태 |
|---|---|---|---|
| R7-001 | ch07.html, 표 7-5 및 뒤의 4번째 확인 항목 | 4월 디지털가전 +69.2%뿐 아니라 4월 오픈마켓 0.0%도 불완전한 3월 행을 기준으로 계산된다. 후자는 임시 집계이기도 하다. 표와 설명에 후속 계산의 영향이 빠졌다. | 두 전월비를 추세 판단에서 제외하고 4월 오픈마켓 매출의 임시 집계 상태를 표시하도록 수정. 데이터 및 프롬프트 원문 유지. 정적 검산 PASS, 최종 출력 재검수 대기. |
| R7-002 | examples/ai_book_checks.py 및 guide-validation.yml | 기존 검산 코드는 복리·정제·가중치만 다루고 매출 사례는 미포함. 검증 브랜치 CI에서 실행도 하지 않았다. | 실제 원고 CSV를 읽는 매출 검산 추가 및 CI 연결. 복사한 동일 CSV 데이터의 독립 로컬 검산 Python 3.13.5에서 PASS, 신규 원격 실행 확인 대기. |
| R7-003 | revision-preview.yml | 검증 브랜치 push에서 시험 출력이 자동 생성되지 않는다. | 검증 브랜치에 시험 빌드 연결. 기존 Pages 조건 유지(검증 브랜치 배포 안 함). 원격 실행 확인 대기. |

독립 재계산: 월별 1200/1080/1350/1320, 전체 4950, 채널별 3430/1520, 카테고리별 4600/350(백만 원). 월별 증감률 -10.0%/+25.0%/-2.2%. 의도적 계산 불일치 2칸, 품질 표시 3행, 이전 불완전 행에 의존하는 전월비 2건. 원자료는 가상 자료다. AI 제품의 실행과 해석 성능은 확인하지 않았다.

## 승인 전 남은 확인

- 전체 문장·표·그림·프롬프트·부록 의미 전수 검수 및 판정 근거.
- 승인 그림 0-1의 예외 후보 3건 저자 판단, 전체 20개 그림의 F 25개 및 A~D 36개별 근거, 13개 노드 명세 미확인.
- 공식 기술 원문, 인용, 권리, 제품별 실습 실행 전수 검증.
- 전체 원격 출력, B5 합본, 글꼴·출판 규격 확인. 시험 출력과 최종 제출 파일 분리.
- 공통 Guide 132개 규칙의 독립 의미 교차 검수 및 최종 종료 조건 충족.

현재 판정: UNVERIFIED. 자동 검사나 작업 진행 상태를 최종 품질 승인으로 확대하지 않는다.


## 실행 결과 및 승인 전 미해결 항목 (후속 확인)

검증 대상 원고·도구: 3733bc06c4d48c6d73b546da05738266de9a85f5. 아래 기록 추가는 원고 변경이 아니다.

- [공통 Guide 검증 Actions 48499123527](https://github.com/seoulkorea-dev/ai-book/actions/runs/48499123527): success. 단위시험 70개 OK; 복리, 정제(충돌 포함), 가중치, 원고 CSV 매출 계산 확인 성공. Guide 규칙 132개와 그림 게이트 36개 정의·참조 검사 성공. SVG 검사 512 PASS, 0 FAIL, 3 CANDIDATE, 13 UNVERIFIED(검사 항목 수이며 전체 그림 품질 판정이 아님).
- [웹·B5 시험 출력 Actions 48499123384](https://github.com/seoulkorea-dev/ai-book/actions/runs/48499123384): success. 12장 시험 출력 합계 201쪽, 본문 표 86개, 웹 레이아웃 경고 0건. B5 규격 자동 검사 성공. 출판용 부크크 고딕 미포함으로 대체 글꼴 시험 출력이며 기존 242쪽 합본과 별개다. Pages 공개 배포는 SKIPPED.
- [시험 출력 및 검수 근거](https://github.com/seoulkorea-dev/ai-book/actions/runs/48499123384/artifacts/16380625917).
- 그림 0-1: shape-12/13/14의 연결 간격 32px, 마커 보수적 점유폭 17.5px, 유효 직선 14.5px로 F-013 기준 22px 미달 후보. 승인된 원본 유지. 예외 승인 또는 수정 후 재검증 필요. BOOK_SPEC에 신규 예외를 승인한 것으로 기록하지 않는다.
- 인용: 본문에서 72개 고유 키 확인. 빌드 기준 CITATIONS 및 appendix/references.html로 누락 검사 성공. 별도 research/bibliography.json의 66개 기록은 현행 빌드의 출처 목록과 동일하지 않으므로 해당 파일만으로 누락 판정하지 않는다. 실제 원문 적합성 및 인용 권리 전수 검증은 미완료.
- 2장 기술 사실 일부 대조: GPT-4 기술보고서 https://arxiv.org/html/2303.08774, Constitutional AI https://arxiv.org/abs/2212.08073, nucleus sampling https://arxiv.org/abs/1904.09751, Lost in the Middle https://arxiv.org/abs/2307.03172 및 토큰화 언어별 차이 연구 확인. Anthropic 2026-10-21 API 이전 문서와 thinking 문서의 샘플링 파라미터 제한 대조. 실제 API 호출 시험 및 전체 출처·세부 주장 확인은 미완료.
- 6개 Guide의 규칙 소유·개수 확인: P16/S27/W24/F25/Q17/O23. 모든 규칙 의미 충돌 및 중복의 독립 전수 검수 완료를 뜻하지 않는다. BOOK_SPEC 도서 명세 버전 0.2와 후보 양식 1.7은 구분하며 승인된 기존 기준을 변경하지 않았다.

최종 상태: 저자 승인 준비 미완료(UNVERIFIED). 전 문장·표·예제의 의미 판정, 20개 그림의 규칙 25개 및 게이트 36개 적용·예외 근거, 전체 기술 주장과 인용 권리, 출판용 글꼴 적용 합본 출력의 육안 검수 및 Guide 의미 교차 검수가 남아 있다. main 병합, Book-kit 이관, Harness-book 변경, 공개 배포 및 저자 최종 승인은 수행하지 않았다.

## 공통 Guide 확정 및 후속 검수 (2026-12-10)

- 저자 지시로 현재 6개 Guide를 최종 기준으로 확정. 규칙 본문과 132개 ID를 유지하고 버전 및 상태 표기만 변경. AI-Book 629bd488f5de4e1b3106efb45683f1e48a0dd8d9, Harness-book 72c0bb1278db36c7809b3f41c51b9a8ae023bf66. 개별 도서의 최종 출판 승인, BOOK_SPEC 양식 승인 및 도구 연계 검증과 구분한다.
- [그림 원본 20개 목록과 1차 의미 확인](FIGURE_SOURCE_REVIEW_20261210.md) 추가(ff2f420daa6526ca295d35999c83bd8ec4acac39). 규칙별 1,220개 판정 및 실제 출력 확인은 미완료.
- 2장 기술 출처 직접 재확인: [Petrov 외, NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/hash/74bb24dca8334adce292883b4b651eda-Abstract-Conference.html)의 언어별 토큰화 차이, [Holtzman 외](https://arxiv.org/abs/1904.09751)의 nucleus sampling 2019년 공개, [Liu 외](https://aclanthology.org/2024.tacl-1.9/)의 정보 위치별 성능 차이(2023 사전 공개, 2024 정식 게재), [Anthropic API 이전 문서](https://platform.claude.com/docs/en/api/migration-2026-10-21) 및 [지원 중단 문서](https://platform.claude.com/docs/en/about-claude/model-deprecations)의 샘플링 매개변수 제한. 해당 범위에서 원고와 부합. 논문 전체 세부 대조, 72개 인용 전수 및 실제 API 실행 검증은 미완료.
- Harness-book 기존 standards/BOOK_SPEC.md는 변경하지 않았으며, PLAN의 BOOK_SPEC_TEMPLATE.md 참조 및 REVIEW의 도구 참조는 Harness 저장소에 해당 자산을 별도 배치해야 하는 연계 사항으로 남아 있다. 6개 Guide 외 파일은 이번 Harness 변경 범위에 포함하지 않는다.
- 원고 출판 검수 상태 UNVERIFIED. main 병합, Book-kit 이관, 공개 배포 보류.
