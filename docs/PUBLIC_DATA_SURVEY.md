# 공개 데이터·코드 점검: pretrained 뉴런망 재료가 있는가

점검일: 2026-12-02. 자료 조사이며 실험 결과나 BRIEF가 아니다. 이 문서에서 말하는 정확도 등은 모두 논문·저장소에 적힌 값이고 우리가 재현한 값이 아니다.

## 1. 목적과 결론

- [내 아이디어] 장기적으로 "입력망과 출력망을 조절해 끼워 쓸 수 있는, pretrained 모델 같은 뉴런망"을 만들고 싶다. 쓰는 쪽이 아니라 만드는 쪽이 목표다.
- **결론:** 공개 자료만으로는 그런 뉴런망을 만들 재료가 없다. 입력(자극)까지 기록된 공개 자료는 있으나 배양이 하나이거나 요약값뿐이다. 여러 배양이 같은 과제를 한 공개 자료는 Tohoku뿐이고, 입력 원본이 없다.
- CL1과 FinalSpark Neuroplatform은 인코더·디코더를 바꿔 가며 실험할 수 있는 서비스다. 이 점검에서는 접근 조건과 비용을 확인하지 않았다(보도 기준 CL1 클라우드는 주 약 $300).

## 2. 어디서 어떻게 찾았나

도구는 WebSearch(표준·확장 모드)와 Zenodo·DANDI·GitHub·Europe PMC 공개 API다. 검색 결과 요약만 믿지 않고 API로 레코드를 열어 파일 목록·설명·라이선스를 확인했다.

| 구분 | 확인한 곳 |
|---|---|
| 저장소 | Zenodo(API 직접 조회와 검색), DANDI, Figshare(KCL), OSF·Dryad·EBRAINS(검색만), Potter Lab, 저자 연구실 사이트, GitHub(저자 저장소·모든 관련 브랜치) |
| 논문 | arXiv, bioRxiv(검색), Nature Electronics, PNAS, Frontiers, Cell Reports, Scientific Data, PMC·Europe PMC의 Data availability 문단 |
| 주제 키워드 | cultured neurons / organoid + reservoir computing, MEA·HD-MEA + stimulation + evoked, DishBrain·CL1, Brainoware, Neuroplatform, Braille, FORCE learning, Isomura, Dranias·Bakkum |

**검색의 한계**
- Zenodo API 본문 검색은 관련도가 낮아 일부는 쓸모 있는 결과가 나오지 않았다.
- Hugging Face·Kaggle·OSF·Dryad·EBRAINS는 검색 엔진으로만 훑었고 각 사이트 안에서 직접 찾지는 못했다.
- bioRxiv·PNAS 본문에는 접근하지 못한 것이 있다. "공개 안 됨"으로 단정하지 않는다.

## 3. 후보별 판정

| 자료 | 입력(자극) | 반응 | 배양 수 | 공개 | 판정 |
|---|---|---|---|---|---|
| **Tohoku PNAS 2023** [Zenodo 7792577](https://zenodo.org/records/7792577) | 원본 없음(파일명 조건만) | 칼슘 형광 ΔF/F, 60뉴런 | 음성 29개 네트워크 | CC BY-NC-ND 4.0 | 02 기본 실험에 사용. 입력 원본·시험 순서 없음 |
| **Iannello MNIST** [Zenodo 20413192](https://zenodo.org/records/20413192) | MNIST 이미지는 있음, 전극별 자극 JSON은 **없음** | 스파이크 시각, 200시행 | **1개**(N1) | CC BY 4.0 | 받음. 아래 4절 |
| **Robbins 오가노이드** [Zenodo 17684862](https://zenodo.org/records/17684862) | cartpole 자극 로그(진폭·전극·태그) | 요약 통계, cartpole은 좌우 스파이크 수 시계열 | 오가노이드 16개, 실험 38개 | CC BY 4.0 | 받음. 시행별 반응 없음 |
| **Sono PNAS 2026** [Zenodo 18654317](https://zenodo.org/records/18654317) | 피드백 제어(FORCE) | 자발 활동 스파이크 래스터와 사인파·로렌츠 생성 출력 신호 | 미확인 | CC BY 4.0, 413MB | **받지 않음.** 새로 찾음. 자극-반응 쌍이 있는지 미확인 |
| FinalSpark 자발 활동 [Zenodo 18298694](https://zenodo.org/records/18298694) | 자극 없음 | 8전극 스파이크 | 오가노이드 다수 | CC BY 4.0 | 부적합(자극 없음) |
| DANDI 001336 | 자극 있음(shell MEA) | NWB, 약 34GB | 3명 유래 | CC BY 4.0 | 내용 미확인, 크기 큼 |
| Potter Lab 발달 데이터 | 전극 순차 자극 | 60채널 MEA | 58개 배양 | 인용 조건 | 오래된 자료, 약 40~45GB. 자극이 단순 |
| Isomura 2015 | 자극 있음 | 스파이크 열 CSV | 배양 여러 개 | 링크 미확인 | 미확인 |
| ScreenNeuroPharm [Zenodo 6882374](https://zenodo.org/records/6882374) | 0.2Hz 저주파 전기자극 | MEA 유발 반응 | 미확인 | 열린 라이선스, 122MB | 내용 미확인. 과제가 아님 |
| Brainoware(Cai 2023) | 있음 | 있음 | 오가노이드 | 소스 데이터만, 나머지 "요청 시" | 접근 불가 |
| DishBrain(Kagan 2022) | 있음 | 있음 | 다수 | 인증된 사용자만 | 접근 제한 |
| Braille 오가노이드(Liu 2026) | 있음 | 있음 | 다수 | 요청 시 | 접근 불가 |
| cc-RC(Kim 2026, arXiv 2604.02552) | 광자극 | 전기 | 수백 개 | 요청 시, 게재 후 공개 예정 | 접근 불가. 코드는 공개 |
| Embodied Neurocomputation(2026) | 있음 | 있음 | 있음 | "곧 공개" | 공개 여부 미확인 |
| Yamamoto 2025 (obstacle avoidance) | 광자극 | 있음 | 있음 | 요청 시 | 접근 불가 |
| "A benchmarking framework for organoid computing" | 있음 | 있음 | 있음 | 논문과 보충자료 안, 코드만 [Zenodo 23001541](https://doi.org/10.5281/zenodo.23001541) | 원자료 미공개로 보임 |
| 학회 포스터 3건(Zenodo 22639757, 22639911 등) | - | - | - | 포스터 PDF뿐 | 데이터 없음 |

## 4. 받은 자료의 점검 결과

### 4.1 Zenodo 20413192 (Iannello, MNIST on HD-MEA)

위치: `data/zenodo_mnist/MNIST_DIV54_MiBi_N1/`(저장소 루트). Safari가 zip을 풀어서 받았기 때문에 zip 체크섬은 대조하지 못했다.

- `.pt` 200개와 `_params.json`. 한 파일은 이미지 한 장에 대한 한 시행이다. 폴더 이름이 정답 숫자이고 `label`과 일치한다. 라벨별 개수는 6번 12개에서 4번 30개로 불균등.
- 한 파일에는 MNIST 입력 이미지(28×28, 값 0~1), 스파이크 시각 8,500~13,500개와 전극 번호, 파형 78점, 전극별 잡음, 자극 시각이 들어 있다. `raw`는 비어 있고 `pred`는 거의 0으로 채워지지 않은 값이므로 쓰지 않는다.
- 64×64 HD-MEA, 약 20kHz, 4초 기록(자극 시각 약 2.08초).
- **전극별 자극 패턴(JSON)은 Zenodo에도, 저자 GitHub에도 없다.** 저자 저장소는 `master` 브랜치 하나이고 모든 커밋(5개)을 조회했으나 `data/`가 한 번도 없었다.
- 저자 코드가 읽는 특징은 자극 후 1.5~10ms 창의 전극별 스파이크 수(4,096차원 한 벡터)다. 분류는 `SGDClassifier`를 200개 전체에 5겹 교차검증한다. `clf_trained_0~4.sav`가 그 5겹의 모델이다. 학습용 기록은 따로 없다.
- **저장소에 커밋된 결과 그림의 생물 데이터 전체 정확도는 약 0.11±0.05**로 10클래스 우연 수준이다. ESN 비교는 0.54. 어떤 설정으로 만든 그림인지는 확인하지 못했고 우리가 재현한 적도 없다. 논문 초록은 "정확한 분류"라고 서술한다.
- 안전 점검: `.pt`는 `torch` 텐서 복원 함수와 `OrderedDict`만 사용(200개 전수). `.sav`는 joblib 배열 때문에 부분 점검만 가능했고 위험한 호출·문자열은 발견하지 못했다. torch·sklearn이 환경에 없어서 `.pt`는 제한된 unpickler로 numpy만으로 열었다.

### 4.2 Zenodo 17684862 (Robbins, 오가노이드 cartpole)

위치: `data/zenodo_organoid/`(저장소 루트). MD5가 Zenodo 값과 일치.

- 실험 38개, 오가노이드 16개, 배양 배치 7개. 전극 8개 단위의 요약 통계다.
- `baseline`: 유닛 수, 발화율, STTC 연결성 8×8.
- `causal`: 자극 패턴 8개와 패턴당 자극 횟수(대개 50), 연결성, burst 비율, 반응 창. **시행별 반응 스파이크는 없다**(키 9개 전부 확인). 38개 중 32개에만 있다.
- `cartpole`: 실행 약 426개(출력 목록 합산, 부정확할 수 있음). 실행마다 에피소드 보상 100개, 게임 스텝(막대 각도·행동·좌우 스파이크 수) 약 1,200개, 자극 로그. 뉴런별 반응은 없다.
- 코드(`phases.py`, `trainer.py`)에서 읽은 설계:
  - 입력은 막대 각도 θ를 감각 전극 두 개의 자극 주파수 `((∓sinθ+bias)·scale)²`Hz로 바꾼다.
  - 출력은 운동 전극 두 개의 스파이크율 차이(지수이동평균 0.2)의 부호. 둘 다 학습하지 않는 고정 규칙이다.
  - 학습은 `TetanusTrainer`가 훈련 전극에 보낼 자극 패턴을 강화학습으로 고르는 방식이다. 뉴런 가중치를 직접 학습하지 않는다.
- 안전 점검: `pickletools`로 전체를 훑어 불러오는 함수가 `numpy` 세 개뿐임을 확인했고, 그 세 개만 허용하는 unpickler로 열었다.

### 4.3 cc-RC와 KT (Kim 2026)

- 논문 본문 9쪽(`papers/` 에 보관). 보충자료(SI)는 arXiv에도 PDF에도 없다.
- 코드는 MiV-OS의 `feat/rc-kt-example` 브랜치 `examples/rc_kt/`에 있다. `pub/RC-KT` 브랜치 끝에는 `examples`가 없고 테스트만 있다. 데이터는 저장소에 없고 README가 "논문 게재 시 PR을 합치고 데이터셋을 공개"한다고 적었다. 모든 RC·KT·chaos 관련 브랜치(`0.2.4-arc`, `feat/rc-kt-example`, `pub/RC-KT`)를 훑었으나 데이터 파일은 없었다.
- 논문 게재 시점은 알 수 없다(검색에서 저널 게재 정보 없음, arXiv 2026-04-02).
- KT 알고리즘(`miv/statistics/reservoir.py`)은 릿지 회귀 세 번이다.
  - 전문가 헤드: `W_e = (ZₑᵀZₑ+αI)⁻¹ZₑᵀY`
  - 정렬: 잠재 9차원을 3+3+3 대역으로 나눠 `T_b = (Z_sᵀZ_s+εI)⁻¹Z_sᵀZₑ`, 블록 대각으로 합침
  - 이식: `W_s = T·W_e`, 보정은 `min‖Z_sW−Y‖²+λ‖W−W_s‖²`
- 짝짓기(같은 입력을 준 두 배양의 같은 번째 시행)가 전제이며 코드는 두 배양의 라벨 배열이 완전히 같아야 한다.
- 코드를 읽고 본 문제점(실행해서 확인한 것은 아님): `KT.py`에서 정렬 T를 모든 시행으로 구한 뒤 시험 시행을 나누므로 `immediate` 점수에는 시험 시행의 정보가 섞여 들어간다. `refined` 점수는 학습 구간만 쓴다.

## 5. 지금 알 수 없는 것

- Sono 2026(Zenodo 18654317)에 자극-반응 쌍이 있는지.
- DANDI 001336, ScreenNeuroPharm, Isomura의 실제 내용.
- Iannello 결과가 설정 차이 때문에 11%인지, 데이터가 분류에 약한 것인지.
- 보충자료와 cc-RC 원자료의 공개 시점.
- CL1·Neuroplatform의 학술 접근 조건과 비용(보도는 있으나 공식 확인 안 함).

## 6. 다음에 정할 것

- Tohoku 기본 실험(`02_ResorvoirComputing/docs/EXPERIMENT_PLAN.md`)은 계획대로 진행한다.
- 여러 논문의 아이디어와 자료를 합친 새 실험은 데이터를 다 본 뒤 계획에 추가한다. 후보 하나: Tohoku 네트워크 16개 사이에서 헤드 이식(KT 유사)을 시도하는 것(계획서 5번의 후속). [내 아이디어] 형광에서 스파이크를 추정해 입력으로 쓰는 안은 계획서가 "스파이크 추정 별도 실험"으로 분리한 항목이므로 묶는 방식을 따로 결정한다. 가설과 판정 기준은 BRIEF에 사용자가 직접 쓴다.
