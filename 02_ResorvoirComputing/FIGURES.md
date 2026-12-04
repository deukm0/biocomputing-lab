# 그림과 설명

## 2026-12-01 · Network1의 네 음성 조건 예시

`figures/network1_four_fluorescence_examples.png`: 음성 Network1의 f1_zero1, f1_one1, m1_zero1, m1_one1을 각각 하나씩, 동일 색상 범위로 그렸다. 각 60×200 CSV의 행=뉴런·열=시간은 논문과 형태를 토대로 한 추정이며 Zenodo 설명과 충돌한다. 20 Hz, 파일 시작 시각 기준 10초이며 실제 자극 시작 시각이라고 가정하지 않는다. 각 조건 1개씩의 예시이므로 구분 성능, 독립성 또는 일반화를 보여주지 않는다. 데이터로 계산한 수치와 그림은 로컬에만 보관한다.

출처: Sumi et al., [Zenodo 공개 데이터](https://zenodo.org/records/7792577), CC BY-NC-ND 4.0 표기. 반응 데이터는 저장소 루트 `data/tohoku/`에 로컬 보관한다.

## 2026-12-04 · M2 4분류 결과 (로컬 보관)

- `figures/m2_four_accuracy.png`: 방법 9개(+탐색 2개) × 분할 방식(cv10, paper73)별 네트워크 16개의 시험 정확도(점)와 자기 라벨 섞기 상위 5% 선(회색). 파란 점 = 통과. 점선 = 찍기 25%. 제목의 [BRIEF]/[보조]/[탐색]이 분석 구분.
- `figures/m2_four_confusion.png`: cv10 혼동 행렬(16개 네트워크 합). 0 여-zero, 1 여-one, 2 남-zero, 3 남-one. 오답이 대각선 옆 2×2 블록(같은 화자 안)에 몰려 "화자는 쉽고 숫자가 어렵다"가 보인다.
- `figures/m2_similarity.png`: 녹화별 구간 평균을 뉴런별 표준화한 뒤 녹화끼리 상관 → 조건 쌍 평균(16개 평균), 0–2.5초와 2.5–10초 나란히. 앞 구간은 대각선만 붉고, 뒤 구간은 화자별 2×2 블록이 붉다 → 앞은 숫자+화자, 뒤는 화자만. 표준화 때문에 값은 0 근처로 맞춰지므로 서로 비교용.


## 2026-12-05 · M3 같은 화자·화자 전환 결과 (로컬 보관)

- `figures/m2_same_f_accuracy.png`, `m2_same_m_accuracy.png`: 같은 화자 2분류, 방법 9개 × (cv10, paper73)의 네트워크별 정확도와 섞기 상위 5% 선. paper73 줄은 시험이 6개뿐이라 회색 선이 약 80%로 높다 → 같은 점수라도 cv10(선 약 68%)보다 통과가 어렵다는 게 보인다. 점선 = 찍기 50%.
- `figures/m2_transfer_f2m_accuracy.png`, `m2_transfer_m2f_accuracy.png`: 화자 전환. 대부분 점이 50%보다 위지만 68% 선 아래에 모여 있다 → "평균은 우연보다 낫지만 확실히 통과한 네트워크는 적다".
- `figures/m2_same_*_confusion.png`(cv10), `m2_transfer_*_confusion.png`(전환): 2×2 혼동 행렬, 16개 네트워크 합. 0 = zero, 1 = one.

원본 데이터로 만든 그림이라 Git에서 제외한다.
