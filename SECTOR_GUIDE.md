# 섹터별 분석 사용법

## 🚀 빠른 시작

### 1. 전체 섹터 분석
```bash
python sector_analyzer.py
# 선택: 1 (전체 섹터)
```

### 2. 개별 섹터 분석
```bash
python sector_analyzer.py
# 선택: 2 (개별 섹터)
# 입력: financial, technology, utilities 중 선택
```

## 📊 분석 대상

### 🏦 금융 섹터 (5종목)
- **BRK-B**: Berkshire Hathaway
- **JPM**: JPMorgan Chase  
- **V**: Visa
- **MA**: Mastercard
- **BAC**: Bank of America

### 💻 기술 섹터 (5종목)
- **NVDA**: NVIDIA
- **MSFT**: Microsoft
- **AAPL**: Apple  
- **AVGO**: Broadcom
- **ORCL**: Oracle

### ⚡ 유틸리티 섹터 (5종목)
- **NEE**: NextEra Energy
- **CEG**: Constellation Energy
- **SO**: Southern Company
- **DUK**: Duke Energy  
- **VST**: Vistra Corp

## 📁 결과 저장

```
data/sectors/
├── financial_analysis_*.csv      # 금융섹터 분석결과
├── financial_anomalies_*.csv     # 금융섹터 이상패턴
├── financial_report_*.json       # 금융섹터 리포트
├── technology_analysis_*.csv     # 기술섹터 분석결과
├── ... (기타 섹터별 파일들)
└── sector_comparison_*.json      # 섹터간 비교분석
```

## 💡 API 사용량 계산

- **현재 사용**: 8/25
- **섹터당**: 5종목 = 5 API 호출
- **전체 섹터**: 15종목 = 15 API 호출
- **총 예상 사용량**: 8 + 15 = 23/25 ✅

## 🎯 분석 결과 예시

```
🏆 섹터별 이상 패턴 비교 분석
========================================
📊 섹터별 이상 패턴 비율:
  • 기술 섹터      : 45.2% (128 건)
  • 유틸리티 섹터  : 32.1%  (95 건)  
  • 금융 섹터      : 28.7% (112 건)

🔥 가장 높은 이상 패턴: 기술 섹터 (45.2%)
🛡️ 가장 낮은 이상 패턴: 금융 섹터 (28.7%)
📈 섹터 간 격차: 16.5%p
```