# PAI-1 · 시뮬레이션 자산 계약

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: PAI-0

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

설계 원본에서 시각 메시·충돌 형상·물성·기능 영역을 함께 추적하는 자산 번들을 만든다.

## 재사용할 구현

- [`core/part_dataset/schema.py`](../../core/part_dataset/schema.py)
- [`core/part_dataset/pointcloud.py`](../../core/part_dataset/pointcloud.py)
- [`geometry/cad_export/mesh_fallback.py`](../../geometry/cad_export/mesh_fallback.py)
- [`core/assembly/urdf.py`](../../core/assembly/urdf.py)

## 개발 작업

- [ ] PartRecord를 원본으로 참조하는 버전 있는 번들 스키마를 설계한다. 중복된 재료·evidence 체계를 새로 만들지 않는다.
- [ ] B-rep/STEP 원본, 단위, 축, 좌표계, tessellation tolerance, 시각 메시, 충돌 표현, 질량·관성, 출처를 분리 저장한다.
- [ ] grasp region, insertion axis, contact surface, protected feature, joint limit를 파라메트릭 생성기로부터 정의한다. 추정 라벨은 사실 라벨과 구분한다.
- [ ] 기존 URDF envelope box는 거친 외접형상이다. 실제 CAD에서 유도한 visual/collision을 연결하고 envelope와 정밀 충돌을 명시적으로 구분한다.
- [ ] URDF effort/velocity의 1e9 sentinel을 실제 구동기 한계로 사용하지 않는다. 토크·속도 제한은 출처 있는 값 또는 미확정으로 둔다.
- [ ] 색상·UV·PBR·표식 생성은 별도 모듈로 추가한다. STL만으로 텍스처를 전달할 수 있다고 가정하지 않는다. Greneta가 받는 포맷이 확인된 뒤 exporter를 선택한다.

## 산출물

- 원본 CAD와 파생 표현의 연결 manifest
- 단위·축·질량·관성·기능 영역을 포함한 버전 있는 자산 번들

## 완료 판정과 반례

- [ ] 비대칭 자산의 mm→m 변환과 y-up→simulator 축 변환이 왕복 검사된다.
- [ ] 외접박스가 구멍을 막는 반례를 이용해 정밀 충돌 경로와 구분한다.
- [ ] 미지 마찰계수는 추정/범위로 표시하고 충돌 메시 변경만으로 질량·관성이 조용히 바뀌지 않는다.

## 범위와 한계

처음부터 모든 시뮬레이터 포맷을 구현하지 않는다. 출력 하나를 완결한 뒤 두 번째 어댑터를 추가한다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
