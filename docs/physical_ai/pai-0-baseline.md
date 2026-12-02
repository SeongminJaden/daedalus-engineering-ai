# PAI-0 · 환경과 근거 기준선

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: 없음

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

기존 구현을 재현하고 기능·장비·데이터의 실제 상태를 고정한다. 코드가 있다는 사실과 이 환경에서 실행됐다는 사실을 분리한다.

## 재사용할 구현

- [`core/part_dataset/engine.py`](../../core/part_dataset/engine.py)
- [`core/part_dataset/batch.py`](../../core/part_dataset/batch.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)
- [`docs/dataset_spec.md`](../../docs/dataset_spec.md)

## 개발 작업

- [ ] 13개 패밀리별 최소 1개를 labelled=False로 생성하고 STEP·JSONL·seed·commit을 보존한다. step_dir를 명시하지 않으면 임시 STEP이 삭제되는 현재 동작을 주의한다.
- [ ] labelled=True는 Gmsh·CalculiX 가용성을 확인한 뒤 소규모로 실행한다. 실패·거부·재시도도 manifest에 남긴다.
- [ ] OS, CPU, RAM, GPU, VRAM, driver, CAD/solver 버전과 실행 시간을 기록한다. 현재 사용자 지정 목표는 Ubuntu 24.04이며 26.04는 별도 검증 대상으로 둔다.
- [ ] Greneta 지원 포맷·배치 허용 범위·유효 기여 기준·앱/웹 중복 산정·최종 일정을 확인한다. 공식 승인을 받기 전 자동 업로드를 구현하지 않는다.
- [ ] 기존 시험 결과와 새 실행 결과를 별도 기록한다. 오래된 test-count 배지를 신규 검증 결과로 인용하지 않는다.

## 산출물

- 버전 고정 manifest, 가용성 표, 작은 원본 자산 묶음
- 입력 해시·seed를 고정한 재생성 비교 결과와 실패 목록

## 완료 판정과 반례

- [ ] 같은 seed/commit으로 형상 파라미터와 안정적인 자산 ID가 재현된다. CAD 파일의 비결정적 메타데이터는 별도 설명한다.
- [ ] 13개 패밀리의 성공 또는 명시적 거부 사유가 모두 남는다.
- [ ] 없는 솔버, 알 수 없는 물성, 지원하지 않는 플랫폼을 정상 결과로 처리하지 않는다.

## 범위와 한계

GPU를 새로 구매하거나 전체 데이터셋을 다시 계산하는 단계가 아니다. 기존 113,152행을 113,152개의 고유 메시로 세지 않는다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
