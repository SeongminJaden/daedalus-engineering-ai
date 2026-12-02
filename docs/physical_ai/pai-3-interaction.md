# PAI-3 · 접촉과 로봇 작업 평가

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: PAI-1, PAI-2

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

기하학적으로 비슷한 결과가 실제 시뮬레이션 작업에서도 같은 의미인지 평가한다.

## 재사용할 구현

- [`nodes/mujoco_node.py`](../../nodes/mujoco_node.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)
- [`physics/dynamics`](../../physics/dynamics)
- [`docs/measurement_guideline.md`](../../docs/measurement_guideline.md)

## 개발 작업

- [ ] 낙하·정지 접촉·경사면 미끄럼을 먼저 고정하고, 그 다음 pin-in-hole 삽입과 pick-and-place를 추가한다.
- [ ] 단일 객체의 생성 파라미터만으로 조립 공차를 만들 수 없으므로 shaft/socket의 짝을 이루는 생성기를 추가한다.
- [ ] 먼저 MuJoCo로 최소 물리 과제를 구현한다. 카메라·렌더링·대규모 평가가 필요한 경로는 검증된 Isaac Sim/Isaac Lab-Arena 조합을 별도 환경에 고정한다.
- [ ] 원본 visual+collision, 압축 visual만 교체, collision만 교체, 둘 다 교체의 2×2 비교를 한다. 원본 질량·관성은 고정하고 재계산 조건은 별도 실험으로 둔다.
- [ ] 같은 초기 상태와 정책을 쌍으로 실행한다. timestep·solver tolerance·마찰·접촉 파라미터를 고정하고 수치 민감도를 측정한다.
- [ ] 초기 smoke test는 10 seeds로 실행한다. 최종 시행 수는 최소 검출 효과와 신뢰구간 폭을 보고 정하며 10회 성공만으로 보존을 선언하지 않는다.
- [ ] 시각 조건을 평가할 때는 RGB/RGB-D 기반 정책을 사용한다. 상태 입력 정책의 결과로 텍스처의 영향 없음을 주장하지 않는다.

## 산출물

- 고정 제어기, task spec, 실패 원인, paired episode 결과
- 카메라 유무와 물리/렌더링 비용을 구분한 보고서

## 완료 판정과 반례

- [ ] 구멍 축소·뒤집힌 축·충돌 표현 오류가 실제 실패로 검출된다.
- [ ] 성공률 차이를 %p와 신뢰구간으로 보고하며 허용 열화폭은 결과를 보기 전에 정한다.
- [ ] 복수 엔진은 각 엔진의 원본 대비 변화량을 비교한다. 엔진 간 일치만으로 물리적 진실을 선언하지 않는다.

## 범위와 한계

범용 휴머노이드나 유체·천·연성체는 초기 범위에서 제외한다. 먼저 강체 산업 조작의 기준선을 완결한다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
