# biocomputing-lab

공개 데이터로 하는 바이오컴퓨팅 개인 실험. 살아있는 뉴런이 계산을 하려면 무엇을 알아야 하는지, 노트북만으로 하나씩 확인한다.

## 실험

| 폴더 | 질문 | 상태 |
|---|---|---|
| [01_Synapse-STA](01_Synapse-STA/) | 세포 내 기록에서 시냅스 연결을 어떻게 판정하나? (하버드 iMEA 논문 STA 템플릿 매칭 재현) | 완료 (2026-11-12) |
| [02_ReservoirComputing](02_ReservoirComputing/) | 기록된 배양 뉴런 반응에 선형 리드아웃만 붙여 음성 조건(화자·숫자)을 구분할 수 있나? (Tohoku 데이터) | 완료 (2026-12-05), 추가 분석 M4 뉴런 섞어 읽기 (2026-12-09) |
| [03_Organoid-Segmentation](03_Organoid-Segmentation/) | 뇌 오가노이드 사진에서 영역을 칠하는 방법 넷을 비교하면 어느 것이 낫나? 학습 오가노이드는 몇 개면 충분한가? (Zenodo 공개 데이터) | 완료 (2026-12-09) |

## 실행

```bash
python3 -m venv ~/.venvs/biocomp
~/.venvs/biocomp/bin/pip install -r requirements.txt
```

데이터는 `external/data/데이터_출처.md`(로컬 문서)를 보고 받는다. 원본은 모두 루트 `external/data/`(또는 환경변수 `BIOCOMP_DATA_DIR`) 아래에 둔다: 실험 1은 `data/harvard_dataverse/`, 실험 2는 `data/tohoku/`, 실험 3은 `data/zenodo_organoid_images/`.

## 문서

- `external/data/데이터_출처.md`(로컬 문서): 데이터 출처·라이선스·형식
- [docs/](docs/): 실험을 넘는 조사. [공개 데이터 점검](docs/공개_데이터_점검.md). 목표·지원·실험 정리·시장 조사는 개인 노트라 로컬에만 있다
- `external/data_analysis_code/`: 데이터를 읽고 연결을 판정하는 코드
- 각 실험 폴더: `README.md`(질문 → 방법 → 결과 → 한계), `PREDICTION.md`(실험 전에 정한 예측·판정 기준), `STATE.md`(현재 상태), `BACKLOG.md`(할 일·비범위), `WORKLOG.md`(실험 일지), `LEARNED.md`(배운 것: 예측 vs 실제), `FIGURES.md`(그림 설명). 코드는 `m0/`, `m1/` …, 그림은 `figures/`(`mN_` 접두사)
