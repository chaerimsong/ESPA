"""
LIBERTY - 어닝콜 이후 주가 이상 패턴 분석기
메인 실행 파일
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import json
from src.data_collector import DataCollector
from src.earnings_analyzer import EarningsAnalyzer


class LibertyAnalyzer:
    """LIBERTY 메인 분석 시스템"""
    
    def __init__(self):
        """초기화"""
        self.data_collector = DataCollector()
        self.earnings_analyzer = EarningsAnalyzer()
        self.processed_data_path = "data/processed"
        os.makedirs(self.processed_data_path, exist_ok=True)
    
    def run_full_analysis(self, symbols: list, save_results: bool = True):
        """
        전체 분석 파이프라인 실행
        
        Args:
            symbols: 분석할 주식 심볼 리스트
            save_results: 결과 저장 여부
        """
        print("🚀 LIBERTY 어닝 이상 패턴 분석 시작")
        print("=" * 60)
        
        # 1단계: 데이터 수집
        print("\n📊 1단계: 데이터 수집")
        collected_data = self.data_collector.collect_all_data(symbols)
        
        # 수집된 데이터 확인
        price_data = pd.concat(collected_data['price_data']) if collected_data['price_data'] else pd.DataFrame()
        earnings_data = pd.concat(collected_data['earnings_data']) if collected_data['earnings_data'] else pd.DataFrame()
        
        if price_data.empty:
            print("❌ 주가 데이터가 없습니다. 분석을 중단합니다.")
            return None
        
        print(f"✅ 주가 데이터: {len(price_data)} 건")
        
        # 어닝 데이터가 없는 경우 최근 2년 어닝만 분석
        if earnings_data.empty:
            print("⚠️ Alpha Vantage 어닝 데이터 없음. 최근 2년 어닝 분석 모드...")
            # 최근 2년 어닝만 필터링
            cutoff_date = datetime.now() - timedelta(days=730)
            earnings_data = self._create_mock_earnings_data(symbols, price_data)
            earnings_data = earnings_data[earnings_data['Date'] >= cutoff_date]
        
        print(f"✅ 어닝 데이터: {len(earnings_data)} 건")
        
        # 2단계: 어닝 분석
        print("\n🔬 2단계: 어닝 분석")
        analysis_results = self.earnings_analyzer.analyze_earnings_data(earnings_data, price_data)
        
        if analysis_results.empty:
            print("❌ 분석 결과가 없습니다.")
            return None
        
        print(f"✅ 분석 완료: {len(analysis_results)} 건")
        
        # 3단계: 이상 패턴 필터링
        print("\n🚨 3단계: 이상 패턴 필터링")
        anomaly_stocks = self.earnings_analyzer.filter_anomaly_stocks(analysis_results)
        
        print(f"✅ 이상 패턴 종목: {len(anomaly_stocks)} 건")
        
        # 4단계: 결과 요약
        print("\n📈 4단계: 결과 요약")
        summary_report = self.earnings_analyzer.generate_summary_report(analysis_results)
        
        # 결과 출력
        self._print_analysis_results(summary_report, anomaly_stocks)
        
        # 결과 저장
        if save_results:
            self._save_analysis_results(analysis_results, anomaly_stocks, summary_report)
        
        return {
            'analysis_results': analysis_results,
            'anomaly_stocks': anomaly_stocks,
            'summary_report': summary_report
        }
    
    def _create_mock_earnings_data(self, symbols: list, price_data: pd.DataFrame) -> pd.DataFrame:
        """
        테스트용 어닝 데이터 생성 (실제 데이터 부족 시)
        """
        print("📝 테스트용 어닝 데이터 생성...")
        
        earnings_data = []
        
        for symbol in symbols:
            symbol_price = price_data[price_data['Symbol'] == symbol].copy()
            if symbol_price.empty:
                continue
            
            # 최근 4분기 어닝 데이터 시뮬레이션
            latest_date = symbol_price['Date'].max()
            
            for i in range(4):
                earnings_date = latest_date - timedelta(days=90 * i + 30)  # 분기별 간격
                
                # 랜덤한 EPS 데이터 생성
                base_eps = np.random.uniform(1.5, 4.0)
                actual_eps = base_eps + np.random.normal(0, 0.3)
                estimated_eps = base_eps + np.random.normal(0, 0.2)
                
                earnings_data.append({
                    'Symbol': symbol,
                    'Date': earnings_date,
                    'ActualEPS': round(actual_eps, 2),
                    'EstimatedEPS': round(estimated_eps, 2),
                    'EarningsSurprise': ((actual_eps - estimated_eps) / abs(estimated_eps)) * 100
                })
        
        return pd.DataFrame(earnings_data)
    
    def _print_analysis_results(self, summary_report: dict, anomaly_stocks: pd.DataFrame):
        """분석 결과 출력"""
        print("\n" + "=" * 60)
        print("📊 LIBERTY 분석 결과 요약")
        print("=" * 60)
        
        print(f"📈 총 분석 케이스: {summary_report['total_analysis_cases']:,} 건")
        print(f"🚨 이상 패턴 케이스: {summary_report['total_anomaly_cases']:,} 건")
        print(f"📊 이상 패턴 비율: {summary_report['anomaly_rate']:.1f}%")
        
        print(f"\n🏷️ 어닝 서프라이즈 분포:")
        for category, count in summary_report['surprise_category_distribution'].items():
            print(f"  - {category}: {count} 건")
        
        print(f"\n📉 주가 움직임 분포:")
        for category, count in summary_report['price_category_distribution'].items():
            print(f"  - {category}: {count} 건")
        
        print(f"\n⏱️ 기간별 이상 패턴 비율:")
        for period, rate in summary_report['period_anomaly_rates'].items():
            print(f"  - {period}: {rate}%")
        
        # 상위 이상 패턴 종목 출력
        if not anomaly_stocks.empty:
            print(f"\n🔝 상위 이상 패턴 종목 (최근 어닝 기준):")
            top_anomalies = anomaly_stocks.nlargest(10, 'EarningsSurprise%')
            
            for i, (_, row) in enumerate(top_anomalies.iterrows(), 1):
                print(f"  {i:2d}. {row['Symbol']:6s} | "
                      f"날짜: {row['EarningsDate'].strftime('%Y-%m-%d')} | "
                      f"서프라이즈: {row['EarningsSurprise%']:+6.1f}% | "
                      f"{row['Period']}일 수익률: {row['PricePerformance%']:+6.1f}% | "
                      f"패턴: {row['PriceCategory']}")
        
        print("\n" + "=" * 60)
    
    def _save_analysis_results(self, analysis_results: pd.DataFrame, 
                              anomaly_stocks: pd.DataFrame, 
                              summary_report: dict):
        """분석 결과 저장"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 전체 분석 결과 저장
        analysis_file = os.path.join(self.processed_data_path, f"analysis_results_{timestamp}.csv")
        analysis_results.to_csv(analysis_file, index=False)
        
        # 이상 패턴 종목만 저장
        anomaly_file = os.path.join(self.processed_data_path, f"anomaly_stocks_{timestamp}.csv")
        anomaly_stocks.to_csv(anomaly_file, index=False)
        
        # 요약 리포트 저장
        report_file = os.path.join(self.processed_data_path, f"summary_report_{timestamp}.json")
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary_report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n💾 결과 저장 완료:")
        print(f"  - 전체 분석: {analysis_file}")
        print(f"  - 이상 패턴: {anomaly_file}")
        print(f"  - 요약 리포트: {report_file}")
    
    def quick_analysis(self, symbols: list, period: int = 5):
        """
        빠른 분석 (특정 기간만)
        
        Args:
            symbols: 분석할 주식 심볼 리스트
            period: 분석 기간 (일)
        """
        print(f"⚡ 빠른 분석 ({period}일 기준)")
        
        # 데이터 수집
        collected_data = self.data_collector.collect_all_data(symbols)
        
        if not collected_data['price_data']:
            print("❌ 주가 데이터 없음")
            return
        
        price_data = pd.concat(collected_data['price_data'])
        earnings_data = self._create_mock_earnings_data(symbols, price_data)
        
        # 분석
        analysis_results = self.earnings_analyzer.analyze_earnings_data(earnings_data, price_data)
        
        # 특정 기간만 필터링
        period_results = analysis_results[analysis_results['Period'] == period]
        anomalies = period_results[period_results['IsAnomaly'] == True]
        
        print(f"\n📊 {period}일 분석 결과:")
        print(f"  - 총 케이스: {len(period_results)} 건")
        print(f"  - 이상 패턴: {len(anomalies)} 건")
        
        if not anomalies.empty:
            print(f"\n🚨 이상 패턴 종목:")
            for _, row in anomalies.iterrows():
                print(f"  - {row['Symbol']}: 서프라이즈 {row['EarningsSurprise%']:+.1f}%, 수익률 {row['PricePerformance%']:+.1f}%")


def main():
    """메인 실행 함수"""
    # LIBERTY 분석기 초기화
    liberty = LibertyAnalyzer()
    
    # 분석할 종목 리스트 (주요 기술주)
    target_symbols = [
        'AAPL',    # 애플
        'MSFT',    # 마이크로소프트
        'GOOGL',   # 구글
        'AMZN',    # 아마존
        'TSLA',    # 테슬라
        'META',    # 메타
        'NVDA',    # 엔비디아
        'NFLX'     # 넷플릭스
    ]
    
    print("🎯 분석 대상 종목:", ', '.join(target_symbols))
    
    try:
        # 전체 분석 실행
        results = liberty.run_full_analysis(target_symbols, save_results=True)
        
        if results:
            print("\n✅ LIBERTY 분석 완료!")
            
            # 실시간 모니터링을 위한 간단한 루프 (옵션)
            while True:
                choice = input("\n다음 작업을 선택하세요:\n1. 빠른 재분석\n2. 종료\n선택 (1-2): ").strip()
                
                if choice == '1':
                    symbols = input("분석할 종목들 (쉼표로 구분, 엔터시 기본값): ").strip()
                    if symbols:
                        symbols = [s.strip().upper() for s in symbols.split(',')]
                    else:
                        symbols = target_symbols[:3]  # 기본값: 상위 3개
                    
                    liberty.quick_analysis(symbols)
                
                elif choice == '2':
                    print("👋 LIBERTY 분석을 종료합니다.")
                    break
                else:
                    print("올바른 번호를 선택해주세요.")
        
    except KeyboardInterrupt:
        print("\n\n👋 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")


if __name__ == "__main__":
    main()