# PAI-4 · 작업 시연과 학습 데이터

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: PAI-3

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

자산 목록을 관측·행동·성공 판정이 있는 학습 가능한 에피소드로 확장한다.

## 재사용할 구현

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`brain/episodic`](../../brain/episodic)
- [`interfaces`](../../interfaces)

## 개발 작업

- [ ] task-frame 기반 기준 시연을 기록하고 형상별 접촉점·삽입축·접근 경로에 맞춰 재타기팅한다. 성공 여부를 실행으로 확인한다.
- [ ] RGB/depth, q/qd, action, timestamp, instruction, success, asset/task/environment hash를 동기화한다. LeRobot 등 실제 사용할 학습 포맷은 버전을 고정한다.
- [ ] 원본 CAD identity와 파라미터 계열을 먼저 train/validation/test로 나눈 뒤 모든 압축·재료·시점 변형을 같은 split에 둔다.
- [ ] 상태 기반 고정 제어기, 단순 행동복제, 선택한 사전학습 VLA adapter를 단계적으로 비교한다. VLA 자체를 새로 사전학습하지 않는다.
- [ ] 재료·마찰·조명·카메라·배경·포즈는 정당화한 범위에서 랜덤화하며 seed·상관관계·분포를 기록한다. 실패·거부도 보존한다.
- [ ] 소규모 3개 작업, 각 20개 자산, 자산당 10개 초기 조건을 첫 예산안으로 둔다. 600개 시도이며 성공 시연 수와는 다르다. 측정 후만 확장한다.

## 산출물

- 버전 있는 episode dataset과 split manifest
- 원본/압축 학습 × 원본/압축 평가의 2×2 결과

## 완료 판정과 반례

- [ ] 압축 파생형이나 소재 스케일링 행이 train/test 사이로 새지 않는다.
- [ ] 새 형상·새 파라미터 범위의 평가 성능과 학습 비용을 별도로 보고한다.
- [ ] 동일 자산 반복 프레임 증가를 형상 다양성 향상으로 계산하지 않는다.

## 범위와 한계

SimScale의 성능은 해당 논문의 조건에 한정된다. 그 수치가 Daedalus에서 재현된 것으로 표시하지 않는다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
