# PAI-2 · 압축과 기능 보존 벤치마크

Status: **PLANNED** · 기준일: 2026-12-02 · 의존: PAI-1

[전체 로드맵](README.md) · [연구 근거](research.md) · [데이터셋 계약](dataset.md)

## 목적

압축률·처리 비용·기하 오차·기능 손실을 연결해 어떤 자산에서 어떤 최적화가 유효한지 밝힌다.

## 재사용할 구현

- [`core/part_dataset/families.py`](../../core/part_dataset/families.py)
- [`core/part_dataset/pointcloud.py`](../../core/part_dataset/pointcloud.py)
- [`geometry/cad_export/mesh_fallback.py`](../../geometry/cad_export/mesh_fallback.py)

## 개발 작업

- [ ] 처음에는 13개 패밀리 × 5개 고정 파라미터 세트 = 65개 고유 형상을 사용한다. 원본 + 3개 최적화 설정의 260개 표현은 서로 다른 260개 자산이 아니다.
- [ ] 그리네타, 원본, 표준 QEM 단순화 기준선을 비교한다. 가능할 때만 FA-QEM/DiffSimp를 추가하고 코드 가용성·라이선스·예산을 먼저 확인한다.
- [ ] mesh-only, texture-only, combined 조건을 나누고 출력 바이트 수와 삼각형 수의 각각 맞춘 비교를 제공한다. 동일 예산이 불가능하면 Pareto 곡선으로 보고한다.
- [ ] 전체 표면 오차 외에 구멍 직경·최소벽·홈·접촉면·노멀·UV seam의 국소 오차를 측정한다. watertight/non-manifold/연결성 실패는 별도 레이블이다.
- [ ] 냉시작 로딩, 최적화 시간, 디코딩, 런타임 RAM/VRAM, 렌더링, 물리 step을 분리한다. 전송 바이트 감소가 런타임 VRAM 감소를 뜻하지 않는다.
- [ ] 원본↔원본 null test, 단위 오류 positive control, tessellation-only control을 둔다. 파일명·소재 라벨만 바꾼 중복은 별도 기여로 제출하지 않는다.

## 산출물

- 65개 원본과 파생 표현 manifest, 로컬 비교 보고서
- 실패 원인별 최소 재현 패키지와 정상 개선 사례

## 완료 판정과 반례

- [ ] 파일 크기 감소와 기능 보존을 동시에 보여주는 Pareto 보고서가 생성된다.
- [ ] 원본 입력부터 이미 손상된 사례와 Greneta 변환 중 생긴 문제를 분리한다.
- [ ] 최적화 전후 비교가 같은 자산·카메라·재질·환경에서 재현된다.

## 범위와 한계

그리네타의 원래 지원 범위를 벗어난 입력 거부는 결함으로 단정하지 않는다. 작은 CAD를 불필요하게 세분화한 사례만으로 대용량 성능을 주장하지 않는다.

## 검증 기록

아직 이 페이즈의 구현·실행 결과가 없다. 완료할 때 commit, 환경, 명령, 입력 해시, 결과·실패, artifact 위치를 기록한다. 체크리스트는 실행 근거 없이 체크하지 않는다.
