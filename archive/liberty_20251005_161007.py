#!/usr/bin/env python3
"""
LIBERTY - 어닝 서프라이즈 이후 주가 이상 패턴 분석기
최종 정리된 버전
"""

import pandas as pd
from datetime import datetime, timedelta
import os
import sys

# 프로젝트 루트를 Python 경로에 추가
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)

from src.data_collector import DataCollector
from src.earnings_analyzer import EarningsAnalyzer

def main():
    """LIBERTY 메인 실행"""
    print("🚀 LIBERTY - 어닝 이상 패턴 분석기")
    print("=" * 50)
    
    # 주요 기술주 8종목
    symbols = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX']
    
    print(f"🎯 분석 대상: {', '.join(symbols)}")
    print(f"📊 데이터: 2년 주가 + 최근 어닝")
    print(f"🎨 API 사용량: 8/25 (Alpha Vantage)")
    
    # 분석 실행
    try:
        # 데이터 수집 및 분석
        collector = DataCollector()
        analyzer = EarningsAnalyzer()
        
        print(f"\n📈 1단계: 데이터 수집")
        collected_data = collector.collect_all_data(symbols)
        
        if not collected_data['price_data']:
            print("❌ 주가 데이터 수집 실패")
            return
        
        # 데이터 합치기
        price_data = pd.concat(collected_data['price_data'])
        earnings_data = pd.concat(collected_data['earnings_data']) if collected_data['earnings_data'] else pd.DataFrame()
        
        # 최근 2년 어닝만 분석
        if not earnings_data.empty:
            cutoff_date = datetime.now() - timedelta(days=730)
            earnings_data = earnings_data[earnings_data['Date'] >= cutoff_date]
        
        print(f"✅ 주가: {len(price_data)} 건, 어닝: {len(earnings_data)} 건")
        
        print(f"\n🔬 2단계: 어닝 분석")
        analysis_results = analyzer.analyze_earnings_data(earnings_data, price_data)
        
        if analysis_results.empty:
            print("❌ 분석 결과 없음")
            return
        
        # 이상 패턴 필터링
        anomaly_stocks = analyzer.filter_anomaly_stocks(analysis_results)
        summary_report = analyzer.generate_summary_report(analysis_results)
        
        # 결과 출력
        print(f"\n" + "=" * 50)
        print(f"📊 LIBERTY 분석 결과")
        print(f"=" * 50)
        
        unknown_count = len(analysis_results[analysis_results['PriceCategory'] == 'Unknown'])
        unknown_rate = unknown_count / len(analysis_results) * 100
        
        print(f"📈 총 분석: {len(analysis_results):,} 건")
        print(f"🚨 이상 패턴: {len(anomaly_stocks):,} 건 ({summary_report['anomaly_rate']:.1f}%)")
        print(f"✅ 정확도: {100-unknown_rate:.1f}% (Unknown: {unknown_rate:.1f}%)")
        
        # 상위 이상 패턴
        if not anomaly_stocks.empty:
            print(f"\n🔝 주요 이상 패턴 종목:")
            top_5 = anomaly_stocks.nlargest(5, 'EarningsSurprise%')
            
            for i, (_, row) in enumerate(top_5.iterrows(), 1):
                date = pd.to_datetime(row['EarningsDate']).strftime('%Y-%m-%d')
                print(f"  {i}. {row['Symbol']:6s} | {date} | "
                      f"서프라이즈: {row['EarningsSurprise%']:+5.1f}% | "
                      f"{row['Period']}일: {row['PricePerformance%']:+5.1f}%")
        
        # 결과 저장
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        analysis_results.to_csv(f'data/processed/liberty_analysis_{timestamp}.csv', index=False)
        anomaly_stocks.to_csv(f'data/processed/liberty_anomalies_{timestamp}.csv', index=False)
        
        print(f"\n💾 결과 저장 완료")
        print(f"✅ LIBERTY 분석 완료!")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")

if __name__ == "__main__":
    main()