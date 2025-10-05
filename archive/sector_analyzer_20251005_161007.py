"""
섹터별 어닝 이상 패턴 분석기
LIBERTY Sector Analyzer
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os
import sys
from typing import Dict, List, Tuple

# 프로젝트 루트를 Python 경로에 추가
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

from src.data_collector import DataCollector
from src.earnings_analyzer import EarningsAnalyzer


class SectorAnalyzer:
    """섹터별 어닝 이상 패턴 분석 클래스"""
    
    def __init__(self, config_path: str = "config/sectors.json"):
        """초기화"""
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)
        
        self.sectors = self.config['sectors']
        self.data_collector = DataCollector()
        self.earnings_analyzer = EarningsAnalyzer()
        
        # 결과 저장 경로
        self.results_path = "data/sectors"
        os.makedirs(self.results_path, exist_ok=True)
    
    def analyze_single_sector(self, sector_key: str) -> Dict:
        """단일 섹터 분석"""
        sector_info = self.sectors[sector_key]
        sector_name = sector_info['name']
        symbols = sector_info['symbols']
        
        print(f"\n🏢 {sector_name} 분석 시작")
        print(f"📊 종목: {', '.join(symbols)}")
        print("=" * 60)
        
        # 데이터 수집
        print(f"📈 1단계: {sector_name} 데이터 수집")
        collected_data = self.data_collector.collect_all_data(symbols)
        
        if not collected_data['price_data']:
            print(f"❌ {sector_name} 주가 데이터 수집 실패")
            return None
        
        # 데이터 합치기
        price_data = pd.concat(collected_data['price_data'])
        earnings_data = pd.concat(collected_data['earnings_data']) if collected_data['earnings_data'] else pd.DataFrame()
        
        # 최근 2년 어닝 필터링
        if not earnings_data.empty:
            cutoff_date = datetime.now() - timedelta(days=730)
            earnings_data = earnings_data[earnings_data['Date'] >= cutoff_date]
        
        print(f"✅ 수집 완료: 주가 {len(price_data)} 건, 어닝 {len(earnings_data)} 건")
        
        # 어닝 분석
        print(f"\n🔬 2단계: {sector_name} 어닝 분석")
        analysis_results = self.earnings_analyzer.analyze_earnings_data(earnings_data, price_data)
        
        if analysis_results.empty:
            print(f"❌ {sector_name} 분석 결과 없음")
            return None
        
        # 이상 패턴 필터링
        anomaly_stocks = self.earnings_analyzer.filter_anomaly_stocks(analysis_results)
        summary_report = self.earnings_analyzer.generate_summary_report(analysis_results)
        
        # 섹터 특성 추가
        summary_report['sector'] = sector_key
        summary_report['sector_name'] = sector_name
        summary_report['symbols'] = symbols
        summary_report['description'] = sector_info['description']
        
        # 결과 출력
        self._print_sector_results(sector_name, analysis_results, anomaly_stocks, summary_report)
        
        # 결과 저장
        self._save_sector_results(sector_key, analysis_results, anomaly_stocks, summary_report)
        
        return {
            'sector': sector_key,
            'analysis_results': analysis_results,
            'anomaly_stocks': anomaly_stocks,
            'summary_report': summary_report
        }
    
    def analyze_all_sectors(self) -> Dict:
        """모든 섹터 분석"""
        print("🚀 LIBERTY 섹터별 어닝 이상 패턴 분석")
        print("=" * 70)
        
        all_results = {}
        sector_summaries = []
        
        for sector_key in self.sectors.keys():
            try:
                result = self.analyze_single_sector(sector_key)
                if result:
                    all_results[sector_key] = result
                    sector_summaries.append(result['summary_report'])
                
                # API 레이트 리밋 고려 (섹터 간 1초 대기)
                if sector_key != list(self.sectors.keys())[-1]:  # 마지막이 아니면
                    print(f"\n⏳ API 레이트 리밋을 위해 1초 대기...")
                    import time
                    time.sleep(1)
                    
            except Exception as e:
                print(f"❌ {self.sectors[sector_key]['name']} 분석 오류: {e}")
        
        # 섹터 간 비교 분석
        if sector_summaries:
            comparison_report = self._generate_sector_comparison(sector_summaries)
            self._print_sector_comparison(comparison_report)
            self._save_comparison_report(comparison_report)
        
        return all_results
    
    def _print_sector_results(self, sector_name: str, analysis_results: pd.DataFrame, 
                             anomaly_stocks: pd.DataFrame, summary_report: Dict):
        """섹터 분석 결과 출력"""
        unknown_count = len(analysis_results[analysis_results['PriceCategory'] == 'Unknown'])
        unknown_rate = unknown_count / len(analysis_results) * 100
        
        print(f"\n📊 {sector_name} 분석 결과")
        print("-" * 40)
        print(f"📈 총 분석: {len(analysis_results):,} 건")
        print(f"🚨 이상 패턴: {len(anomaly_stocks):,} 건 ({summary_report['anomaly_rate']:.1f}%)")
        print(f"✅ 정확도: {100-unknown_rate:.1f}% (Unknown: {unknown_rate:.1f}%)")
        
        # 상위 이상 패턴 3개
        if not anomaly_stocks.empty:
            print(f"\n🔝 주요 이상 패턴:")
            top_3 = anomaly_stocks.nlargest(3, 'EarningsSurprise%')
            
            for i, (_, row) in enumerate(top_3.iterrows(), 1):
                date = pd.to_datetime(row['EarningsDate']).strftime('%Y-%m-%d')
                print(f"  {i}. {row['Symbol']:8s} | {date} | "
                      f"서프라이즈: {row['EarningsSurprise%']:+5.1f}% | "
                      f"{row['Period']}일: {row['PricePerformance%']:+5.1f}%")
    
    def _generate_sector_comparison(self, sector_summaries: List[Dict]) -> Dict:
        """섹터 간 비교 분석"""
        comparison = {
            'sectors': [],
            'anomaly_rates': {},
            'total_cases': {},
            'sector_rankings': {},
            'analysis_date': datetime.now().isoformat()
        }
        
        for summary in sector_summaries:
            sector = summary['sector_name']
            comparison['sectors'].append(sector)
            comparison['anomaly_rates'][sector] = summary['anomaly_rate']
            comparison['total_cases'][sector] = summary['total_analysis_cases']
        
        # 이상 패턴 비율로 섹터 순위
        sorted_sectors = sorted(comparison['anomaly_rates'].items(), 
                              key=lambda x: x[1], reverse=True)
        
        comparison['sector_rankings'] = {
            'highest_anomaly': sorted_sectors[0] if sorted_sectors else None,
            'lowest_anomaly': sorted_sectors[-1] if sorted_sectors else None,
            'ranking_list': sorted_sectors
        }
        
        return comparison
    
    def _print_sector_comparison(self, comparison: Dict):
        """섹터 간 비교 결과 출력"""
        print(f"\n" + "=" * 70)
        print(f"🏆 섹터별 이상 패턴 비교 분석")
        print("=" * 70)
        
        print(f"\n📊 섹터별 이상 패턴 비율:")
        for sector, rate in comparison['sector_rankings']['ranking_list']:
            cases = comparison['total_cases'][sector]
            print(f"  • {sector:15s}: {rate:5.1f}% ({cases:3d} 건)")
        
        if comparison['sector_rankings']['highest_anomaly']:
            highest = comparison['sector_rankings']['highest_anomaly']
            lowest = comparison['sector_rankings']['lowest_anomaly']
            
            print(f"\n🔥 가장 높은 이상 패턴: {highest[0]} ({highest[1]:.1f}%)")
            print(f"🛡️ 가장 낮은 이상 패턴: {lowest[0]} ({lowest[1]:.1f}%)")
            
            gap = highest[1] - lowest[1]
            print(f"📈 섹터 간 격차: {gap:.1f}%p")
    
    def _save_sector_results(self, sector_key: str, analysis_results: pd.DataFrame,
                           anomaly_stocks: pd.DataFrame, summary_report: Dict):
        """섹터 분석 결과 저장"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 파일명
        analysis_file = os.path.join(self.results_path, f"{sector_key}_analysis_{timestamp}.csv")
        anomaly_file = os.path.join(self.results_path, f"{sector_key}_anomalies_{timestamp}.csv")
        report_file = os.path.join(self.results_path, f"{sector_key}_report_{timestamp}.json")
        
        # 저장
        analysis_results.to_csv(analysis_file, index=False)
        anomaly_stocks.to_csv(anomaly_file, index=False)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary_report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"💾 {summary_report['sector_name']} 결과 저장 완료")
    
    def _save_comparison_report(self, comparison: Dict):
        """섹터 비교 리포트 저장"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.join(self.results_path, f"sector_comparison_{timestamp}.json")
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n💾 섹터 비교 리포트 저장: {filename}")


def main():
    """메인 실행 함수"""
    try:
        analyzer = SectorAnalyzer()
        
        print("🎯 분석 옵션:")
        print("1. 전체 섹터 분석 (금융 + 기술 + 유틸리티)")
        print("2. 개별 섹터 선택")
        
        choice = input("\n선택 (1-2): ").strip()
        
        if choice == "1":
            # 전체 섹터 분석
            results = analyzer.analyze_all_sectors()
            print(f"\n✅ 전체 섹터 분석 완료! ({len(results)}개 섹터)")
            
        elif choice == "2":
            # 개별 섹터 선택
            print(f"\n📋 사용 가능한 섹터:")
            for key, info in analyzer.sectors.items():
                print(f"  {key}: {info['name']} ({len(info['symbols'])}종목)")
            
            sector_key = input("\n섹터 선택: ").strip()
            
            if sector_key in analyzer.sectors:
                result = analyzer.analyze_single_sector(sector_key)
                if result:
                    print(f"\n✅ {analyzer.sectors[sector_key]['name']} 분석 완료!")
            else:
                print(f"❌ 잘못된 섹터: {sector_key}")
        
        else:
            print("❌ 잘못된 선택")
    
    except KeyboardInterrupt:
        print(f"\n\n👋 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")


if __name__ == "__main__":
    main()