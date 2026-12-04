# biocomputing-lab

공개 데이터로 하는 바이오컴퓨팅 개인 실험. 살아있는 뉴런이 계산을 하려면 무엇을 알아야 하는지, 노트북만으로 하나씩 확인한다.

## 실험

| 폴더 | 질문 | 상태 |
|---|---|---|
| [01_Synapse-STA](01_Synapse-STA/) | 세포 내 기록에서 시냅스 연결을 어떻게 판정하나? (하버드 iMEA 논문 STA 템플릿 매칭 재현) | 완료 (2026-11-12) |
| [02_ResorvoirComputing](02_ResorvoirComputing/) | 기록된 배양 뉴런 반응에 선형 리드아웃만 붙여 음성 조건(화자·숫자)을 구분할 수 있나? (Tohoku 데이터) | 진행 중 (M3까지 완료, README 정리 남음) |

## 실행

```bash
python3 -m venv ~/.venvs/biocomp
~/.venvs/biocomp/bin/pip install -r requirements.txt
```

데이터는 [DATA.md](DATA.md)를 보고 받는다. 원본은 모두 루트 `data/`(또는 환경변수 `BIOCOMP_DATA_DIR`) 아래에 둔다: 실험 1은 `data/harvard_dataverse/`, 실험 2는 `data/tohoku/`.

## 문서

- [DATA.md](DATA.md): 데이터 출처·라이선스·형식
- [docs/](docs/): 실험을 넘는 조사. [공개 데이터 점검](docs/PUBLIC_DATA_SURVEY.md), [에너지 근거](docs/ENERGY_RESEARCH.md), [시장 경로](docs/MARKET_PATHS.md), [공통 역량](docs/COMMON_CAPABILITIES.md)
- 각 실험 폴더: `README.md`(질문 → 방법 → 결과 → 한계), `BRIEF.md`(실험 전에 정한 가설·판정 기준), `STATE.md`(현재 상태), `WORKLOG.md`(실험 일지), `CONCEPTS.md`(개념 노트), `FIGURES.md`(그림 설명). 코드는 `m0/`, `m1/` …, 그림은 `figures/`(`mN_` 접두사)
