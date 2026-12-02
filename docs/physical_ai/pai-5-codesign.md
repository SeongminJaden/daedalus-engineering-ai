# PAI-5 · 설계와 제어의 공동 최적화

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: PAI-3, PAI-4

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

로봇이 더 잘 다루는 부품과 도구를 설계하면서 공학적 제약을 유지한다.

## 재사용할 구현

- [`agent/execution/cad.py`](../../agent/execution/cad.py)
- [`optimization`](../../optimization)
- [`integration/checks.py`](../../integration/checks.py)
- [`brain/semantic/evidence.py`](../../brain/semantic/evidence.py)

## 개발 작업

- [ ] 첫 대상은 그리퍼 핑거·조립 지그·툴 플레이트로 제한한다. 공차·접촉면·강성·질량과 작업 성공률을 함께 평가한다.
- [ ] 문제 요건은 Engineering IR에 고정하고 변경 가능한 형상·표현 수준은 Design Genome에 둔다. 최적화가 허용 오차를 바꾸지 못하게 한다.
- [ ] 고정 정책으로 형상 후보를 선별한 뒤 상위 후보만 같은 예산으로 재학습한다. geometry-only, policy-only, joint 조건을 비교한다.
- [ ] SURROGATE는 스크리닝만 하고 최종 후보는 기존 물리 솔버와 작업 평가를 통과해야 한다. 실제 설계 변경과 시각 LOD 변경을 분리한다.
- [ ] 실패 경계·불확실성이 큰 샘플을 우선 생성하는 능동 샘플링을 추가하되 고정 holdout과 무작위 기준선을 유지한다.
- [ ] 압축을 설계 루프에 넣을 때는 원본 CAD 기능 제약을 보존하고 알고리즘별 의존성을 선택적 adapter로 둔다.

## 산출물

- 하나의 그리퍼 또는 지그에 대한 비용·강성·성공률 Pareto 보고서
- 제약 위반·미평가 모드를 숨기지 않는 후보 판정 기록

## 완료 판정과 반례

- [ ] 형상·제어 공동 최적화가 단독 기준선과 같은 총 연산 예산으로 비교된다.
- [ ] task 성공률이 좋아져도 구조·제조·구동기 제약을 위반한 후보는 통과하지 않는다.
- [ ] 동일 솔버·정책의 blind spot을 과적합하지 않았는지 holdout 조건에서 검사한다.

## 범위와 한계

새 물리 엔진이나 모든 로봇을 위한 범용 foundation model을 만드는 단계가 아니다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
