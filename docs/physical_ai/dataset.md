# Dataset design: geometry, interaction, episodes

Status: **PROPOSED** · 2026-12-02 · [로드맵](README.md)

## 만들 수 있는 것과 새로 필요한 것

현재 `generate_dataset`는 파라미터 → B-rep → STEP 왕복 검사 → 선택적 solver label → PartRecord/JSONL을 제공한다. `labelled=False`면 물리 라벨 없이 기하 자산을 만들 수 있다. 이것은 CAD 데이터셋 생성 기반이지 카메라·행동·보상이 들어 있는 로봇 학습 데이터셋은 아니다.

현재 13개 패밀리: box, hollow_rect, l_bracket, plate_with_holes, stepped_shaft, bracket, flange, housing, keyed_shaft, gear_blank, link, mount, ribbed_plate. `gear_blank`를 실제 치형 기어로 홍보하지 않는다. STL와 tessellation 경로는 존재하지만 UV/PBR·지원 포맷 packaging·작업 시연은 별도 구현해야 한다.

| 묶음 | 내용 | 출발점 | 필요한 추가 개발 |
|---|---|---|---|
| Geometry | 기준 CAD, 피처, 원본 메시와 파생 LOD | 현재 13개 패밀리 | 변환 adapter, 국소 피처 보존 검사 |
| Appearance | UV, 색·표식, PBR, 기준 렌더 | 새 작업 | texture 생성·베이킹·렌더링·sensor annotation |
| Interaction | 질량·관성, collision, grasp region, 삽입 축, 조립 공차 | 일부 재료/URDF/접촉 기반 | 작업 의미 스키마, 짝을 이루는 부품, 정밀 collider |
| Episode | 관측, 상태, 행동, 시간, 성공/실패 | 새 작업 | 제어기/정책, 시연 재타기팅, 평가·학습 exporter |
| Measurement | 실측 치수·마찰·힘·궤적·불확실성 | 기존 측정 가이드 | 실제 제작·기기·실험과 evidence ingestion |

## 첫 데이터셋의 규모: 내부 예산안

- 13개 패밀리 × 5개 파라미터 세트 = **65개 고유 CAD**.
- 원본과 3개의 최적화 설정 = 최대 **260개 표현**. Greneta가 노출하는 설정에 맞춰 조정한다.
- 신규 joint-fit 생성기는 shaft/socket의 clearance를 함께 통제한다. 기존 독립 부품 두 개가 자동으로 조립쌍이 되지는 않는다.
- 첫 작업 실험은 집기, 삽입, 배치의 3개 과제 × 20개 자산 × 10개 초기 조건 = **600개 시도**. 공통 자산이 있으면 고유 자산 수는 더 작다. 성공 시연 수·실패·시간초과를 각각 센다.
- 이는 제출 건수·순위·품질을 보장하는 수치가 아니다. 기준선 실행 시간과 효과 크기를 측정한 뒤 규모를 확장한다.

작은 CAD로만 대용량 3D 고객 사용을 대표하지 않는다. 2차에는 권리와 출처가 명확한 작업대/조립체, 서로 다른 자산을 포함한 장면, 텍스처가 있는 자산을 추가한다. 단순 삼각형 세분화 또는 동일 자산 복제는 별도 stress workload로 표시한다. 인스턴싱으로 공유되는 자산 메모리와 고유 자산 증가를 분리한다.

## 번들 계약

아래는 목표 파일 구성이다. 아직 구현된 CLI나 공개 데이터 다운로드가 아니다.

```text
asset_id/
  manifest.json          # schema, seed, generator commit, parent ID, hashes
  source/part.step       # 보존된 설계 기준 원본
  visual/                # 지원 포맷과 파생 LOD, UV/material references
  collision/             # 표현 방식·변환 설정·적용 한계
  metadata.json          # SI units, frame transforms, material provenance
  features.json          # holes, walls, contact regions, insertion frames
  evaluations/           # geometry, appearance, interaction; run IDs
```

필수 의미: `asset_id`, `parent_asset_id`, `generator/version/seed`, `license/source`, `unit_scale`, `up_axis`, 좌표 변환, tessellation 오차, material 및 값별 출처/불확실성, 질량·관성의 계산 방법, collision 방법, 변환 도구·버전·설정, 입력·출력 해시. 근거 등급은 기존 `PartRecord`와 Brain 규칙을 재사용한다. 마찰/감쇠의 unknown과 assumed를 수치 0으로 대체하지 않는다.

Episode에는 asset/task/policy/simulator ID, 초기 상태, timestamp, RGB/depth/segmentation 경로(존재하는 경우), q/qd/action, termination reason, success, contact metrics, seed를 둔다. 누락 센서나 측정되지 않은 힘은 없는 것으로 남긴다.

## 데이터 분할과 통계

CAD identity·생성 파라미터 계열을 먼저 분할하고 모든 소재·압축·시점 파생형을 같은 split에 둔다. 난수 seed만 다르다는 이유로 독립적인 형상이라고 가정하지 않는다. interpolation holdout과 범위를 벗어나는 geometry holdout을 별도 보고한다. 비슷한 형상을 군집화해 누출 여부를 확인한다.

수정/튜닝에 사용한 사례와 최종 holdout을 분리한다. paired seed 비교, 자산 단위 bootstrap/적절한 paired 통계, effect size·신뢰구간·시행 수를 보고한다. 같은 자산의 수천 프레임을 독립 시험 수로 계산하지 않는다. solver refusal·invalid mesh·timeout·불가능한 과제 비율을 전체 요청 분모와 함께 공개한다.

## 비교 설계

1. **CAD → 원본 tessellation 오차**와 **원본 → 압축 추가 오차**를 분리한다.
2. 같은 카메라·조명·재질·collision·관성으로 visual-only 변경을 측정한다.
3. visual 고정 후 collision-only, 마지막에 둘 다 변경한다. 원본 collision 제작 방식 자체도 기록한다.
4. 학습은 원본/압축 훈련 × 원본/압축 평가를 구분한다. 고정 정책 평가와 재학습 비교를 섞지 않는다.
5. 원본, 표준 QEM, Greneta를 비교한다. 비교 예산은 bytes와 triangles를 별도 기록한다. texture bit depth·해상도·format을 함께 남긴다.
6. cold load·warm load·최적화·decode·render·physics·policy inference 시간을 분리한다. camera-free 결과를 vision policy 속도로 표시하지 않는다.

## 실패를 찾는 기준

- Hausdorff 또는 표면 거리의 단위·샘플링 방식을 명시하고, 평균만으로 작은 구멍 소실을 숨기지 않는다.
- clearance가 c인 조립은 shaft/socket 양쪽 표면 오차가 합쳐진다. 단일 물체 오차 < c만으로 조립을 보장하지 않는다.
- 비다양체·자기 교차·단절·뒤집힌 normal·닫히지 않은 표면·UV seam·표식 가독성을 따로 검사한다.
- ground-truth geometry는 생성 파라미터 기준이다. 질량은 주어진 밀도 가정하의 값이며, 접촉/실물 성능은 실험 없이 ground truth가 아니다.
- 원본↔원본 비교, 알려진 스케일/축 오류, 삭제한 작은 구멍, 누출된 split 같은 반례가 평가를 실제로 실패시키는지 검사한다.

## Greneta 및 공개 기여

실행 로그 자동 수집과 원본 파일 직접 제공은 구분한다. 지원 포맷·업로드 범위·자동화 정책을 확인하고 공개 가능한 합성 데이터만 제출한다. 앱/웹 동일 입력은 cross-platform 비교로 묶되 기여도 인정은 운영진 판단을 따른다. 수정된 버전은 같은 재현 자산으로 검증하며 실패와 성공 결과 모두 보고한다. 3DGS 사례가 있다는 이유로 Mesh/Texture 베타의 3DGS 지원을 전제하지 않는다.
