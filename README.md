# 스트리밍 알고리즘 2종 구현 및 성능 비교

빅데이터분석 과제 — Bloom Filter / Count-Min Sketch 직접 구현

## 데이터
- MovieLens 1M (GroupLens 공식 공개 자료): https://files.grouplens.org/datasets/movielens/ml-1m.zip
- `ratings.dat` 형식: `UserID::MovieID::Rating::Timestamp`
- 실제 평점 기록 **1,000,209건**, 한 줄씩 읽어서 처리했습니다.
- 이용 조건은 공식 GroupLens 안내를 따릅니다.

## 실행 (Python 3.12)
```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
py -3.12 build_report.py --github-url https://github.com/GGS126/streaming-algorithms-analysis
```

첫 실행에서 ZIP을 내려받습니다. Python의 SSL 인증서 오류로 다운로드에 실패한다면 [공식 ZIP](https://files.grouplens.org/datasets/movielens/ml-1m.zip)을 브라우저로 내려받아 `data/ml-1m.zip`에 넣고 다시 실행하면 됩니다.

## 실험 방법
- **Bloom Filter:** 첫 200,000건의 사용자-영화 쌍을 비트 배열에 저장합니다. 실제 있는 쌍 5,000개와 없는 쌍 5,000개에 대해 False Positive Rate(FPR)와 False Negative를 확인합니다. 정확한 비교 값은 `set`으로 구했습니다.
- **Count-Min Sketch:** 전체 1,000,209건의 영화 번호 빈도를 추정하고 `dict`의 정확한 값과 비교합니다. MAE, 상대오차, 정확히 일치한 비율을 확인합니다.
- **파라미터 비교:** Bloom은 비트 수 및 해시 수를, CMS는 width와 depth를 바꿔 각각 네 차례 실험했습니다.
- **메모리:** `sys.getsizeof`로 자료구조 크기를 측정하며, 실제 프로그램 전체 메모리 사용량과는 다릅니다.
- **처리시간:** 각 업데이트에 `perf_counter`를 사용하여 대략적인 갱신 시간을 합산했습니다. 실행 PC에 따라 시간은 달라집니다.

## 실제 결과
- [Bloom Filter 결과 CSV](results/bloom_results.csv)
- [Count-Min Sketch 결과 CSV](results/cms_results.csv)
- [실행 정보 JSON](results/overview.json)

가장 큰 Bloom 설정(4,000,000비트, 5해시)은 **FPR 0.04%**, CMS의 가장 큰 설정(width 2048, depth 5)은 **MAE 35.06**이었습니다.

## 보고서
본 저장소의 `build_report.py`는 실제 MovieLens 결과를 읽고 PDF를 생성합니다. Windows에서는 맑은 고딕, Linux에서는 나눔고딕을 자동으로 찾습니다. 생성되는 보고서는 `2226448_김규성_빅데이터분석_스트리밍알고리즘_보고서.pdf`입니다.

**주의:** `python main.py --demo`는 코드를 확인하기 위한 합성 연습 데이터이며 실제 제출 결과로 사용하지 않습니다. 결과 PDF 생성도 정식 MovieLens 1M 실행 결과에만 허용합니다.
