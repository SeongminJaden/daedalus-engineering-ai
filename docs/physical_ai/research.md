# Research basis · 2026-12-02

검색·검토 마감은 **2026년 12월 2일**이다. 12월 전체를 예측하거나 모든 최신 연구를 망라한 목록이 아니다. 아래는 Daedalus의 자산 생성·압축·작업 평가와 직접 연결되는 논문 및 공식 도구의 선별 조사다. 논문 저자의 결과와 우리의 구현·재현 결과를 구분한다. arXiv 공개만으로 동료심사 완료를 의미하지 않는다.

## 연구에서 구현으로

| 자료 · 확인한 버전/날짜 | 관련 기여 | Daedalus에서 채택할 것 | 일반화하면 안 되는 것 |
|---|---|---|---|
| [SimScale](https://arxiv.org/abs/2611.41502v1), 2026-11-30 | 절차적 자산 생성기와 형상별 시연 확장을 결합 | PAI-1의 생성기 검증, PAI-4의 task-frame 기반 시연 확장 | 논문은 3개 양손 작업·2개 정책 구조를 평가했다. 보고된 성능을 모든 로봇/형상에 적용할 수 없다. 자산 수와 trajectory 수가 함께 증가하므로 자산 수 단독 효과로 해석하지 않는다. |
| [Lab2Sim](https://arxiv.org/abs/2611.33705v1), 2026-11-25 | 조작 영상에서 편집 가능한 실험실 장비, 구조·관절·내부 통로 검증 | 생성과 독립 검사 분리, 구멍·공동·밸브의 기능 검증 | 영상에서 유도한 재료·물성이 측정값이 되는 것은 아니다. 실험실 사례가 범용 산업 설계 정확성을 보장하지 않는다. |
| [DiffSimp](https://arxiv.org/abs/2611.31018v1), 2026-11-23 | QEM edge collapse를 통한 국소 미분 가능 단순화 | PAI-5에서 최종 단순화 표현까지 평가하는 설계 목적의 참고 | 로봇 접촉 성공률 연구가 아니다. UV 처리는 별도이며 upstream 손상·강한 단순화의 artifact 한계가 있다. 라이브러리 도입은 코드/라이선스 확인 후 결정한다. |
| [3D Generation for Embodied AI and Robotic Simulation: A Survey](https://arxiv.org/abs/2604.26509v5), 개정 2026-11-19 | 자산 생성·상호작용 환경·sim-to-real 연결로 문헌 분류 | PAI-1의 interaction-ready 자산 계약, PAI-3/6의 평가 분리 | 시각적 사실성과 물리적 유효성의 간극 자체가 미해결 과제다. |
| [Interactive World Simulation with Cosmos for Physical AI](https://arxiv.org/abs/2611.06627v1), 2026-11-04 | Physical AI용 상호작용 월드 시뮬레이션 | 후속 배경/관측 다양화 및 평가 연구 후보 | 생성 영상은 치수·힘·충돌의 공학적 정답이 아니다. 현재 Greneta Mesh/Texture 베타에 3DGS 지원을 추정하지 않는다. |
| [RoboSnap](https://arxiv.org/abs/2607.06699v2), 개정 2026-10-31 | 상호작용 전경과 시각적 배경을 분리하는 real-to-sim | PAI-3의 visual/collision 분리, 향후 실세계 작업대 확장 | 논문은 강체·관절 물체 중심이며 마찰/질량에 VLM prior를 사용한다. 실측 파라미터 식별을 대체하지 않는다. |
| [GAUGE](https://arxiv.org/abs/2608.05948v1), 2026-08-06 | 실측 궤적·파라미터·불확실성에 기반한 물리 충실도 평가 | PAI-3의 접촉/마찰/에너지 지표, PAI-6의 calibration/validation 분리 | 엔진 간 일치나 영상의 그럴듯함만으로 실물 정확도를 판정하지 않는다. 재료·조건의 적용 범위가 제한된다. |
| [FA-QEM](https://arxiv.org/abs/2605.14029v1), 2026-05-13 | 기하·곡률·노멀을 고려한 메시 단순화 | PAI-2의 보존해야 할 국소 피처와 비교 기준선 후보 | 기하·시각 개선 결과만으로 로봇 작업 성공률 보존을 주장하지 않는다. |

## 활용할 공식 도구

- [Isaac Lab-Arena](https://developer.nvidia.com/isaac/lab-arena): 작업·자산·정책 평가를 구성하는 재사용 후보. 현재 Daedalus에 통합됐다는 뜻이 아니다.
- [Arena 성능 측정 조건](https://isaac-sim.github.io/IsaacLab-Arena/main/pages/references/performance.html): 카메라 없는 zero-action workload와 실제 시각 정책의 비용을 구분해야 한다. 공식 throughput 수치를 우리의 워크로드에 복사하지 않는다.
- [Isaac Sim 자산 구조](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/robot_setup/asset_structure.html): visual, collision, simulation 구성을 명시적으로 관리한다.
- [Physical AI Data Factory 발표, 2026-03-16](https://nvidianews.nvidia.com/news/nvidia-announces-open-physical-ai-data-factory-blueprint-to-accelerate-robotics-vision-ai-agents-and-autonomous-vehicle-development): 생성·증강·평가를 잇는 데이터 파이프라인의 제품 방향 참고.

위 도구의 main/latest 문서는 바뀔 수 있다. 구현 시 release/commit, simulator, Python, CUDA/driver 호환성을 고정하고 실행 기록에 남긴다. Ubuntu 24.04를 우선 재현 대상으로, 26.04를 별도 실험 대상으로 둔다. Greneta 최소 드라이버 요건이 Isaac 스택의 요건도 만족한다고 가정하지 않는다.

## 선택한 전략과 보류할 투자

**채택:** 절차적 CAD의 정확한 파라미터 + 출처 있는 물성 + 기능 영역 + 실패를 포함한 작업 평가. 이 조합으로 압축/변환/학습이 공학적 의미를 훼손하는 지점을 찾는다.

**후순위:** 범용 text-to-3D 모델 사전학습, 신규 물리 엔진, 대형 VLA 사전학습, 전신 휴머노이드, 유체/천의 범용 생성. 현재 강점을 활용하지 못하고 검증 비용을 크게 늘린다. 향후 데이터와 실제 사용자가 요구할 때 별도 평가한다.

**가설:** 기능을 유지하는 가장 작은 표현을 선택하면 저장·전송·렌더링 또는 데이터 생산 비용 중 일부를 줄일 수 있다. 디코딩 후 동일 표현이면 런타임 메모리는 같을 수 있으며, 기존 collision proxy를 쓰면 시각 메시 단순화가 물리 step을 빠르게 만들지 않을 수 있다. PAI-2/3에서 이 가설을 반증 가능하게 검사한다.

이 문서는 논문 구현이나 성능 재현 보고서가 아니다. 신규성 판단에는 추가 선행연구 비교가 필요하며 수상·논문 채택·상용 성능을 보장하지 않는다.
