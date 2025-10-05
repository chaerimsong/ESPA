"""
LIBERTY 분석 결과 데이터 탐색기
수집된 데이터를 체계적으로 분석하고 인사이트 도출
"""

import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
from datetime import datetime
import os

class LibertyDataExplorer:
    """LIBERTY 분석 결과 탐색 클래스"""
    
    def __init__(self):
        """초기화"""
        self.data_path = "data"
        self.sector_path = "data/sectors"
        
        # 한글 폰트 설정 (macOS)
        plt.rcParams['font.family'] = ['Arial Unicode MS', 'Helvetica']
        plt.rcParams['axes.unicode_minus'] = False
        
    def load_all_data(self):
        """모든 분석 데이터 로드"""
        data = {}
        
        print("📊 LIBERTY 분석 결과 데이터 로드")
        print("=" * 50)
        
        # 1. 기본 2년 분석 결과
        try:
            latest_2y = self._get_latest_file("data/processed", "analysis_2y_")
            if latest_2y:
                data['basic_analysis'] = pd.read_csv(latest_2y)
                print(f"✅ 기본 2년 분석: {len(data['basic_analysis'])} 건")
        except Exception as e:
            print(f"❌ 기본 분석 로드 실패: {e}")
        
        # 2. 섹터별 분석 결과
        sector_files = {
            'financial': self._get_latest_file(self.sector_path, "financial_analysis_"),
            'technology': self._get_latest_file(self.sector_path, "technology_analysis_")
        }
        
        for sector, file_path in sector_files.items():
            if file_path:
                try:
                    data[f'{sector}_analysis'] = pd.read_csv(file_path)
                    print(f"✅ {sector} 섹터: {len(data[f'{sector}_analysis'])} 건")
                except Exception as e:
                    print(f"❌ {sector} 섹터 로드 실패: {e}")
        
        # 3. 섹터 비교 리포트
        try:
            comparison_file = self._get_latest_file(self.sector_path, "sector_comparison_")
            if comparison_file:
                with open(comparison_file, 'r', encoding='utf-8') as f:
                    data['sector_comparison'] = json.load(f)
                print(f"✅ 섹터 비교 리포트 로드 완료")
        except Exception as e:
            print(f"❌ 섹터 비교 리포트 로드 실패: {e}")
        
        return data
    
    def _get_latest_file(self, directory, prefix):
        """가장 최신 파일 경로 반환"""
        try:
            files = [f for f in os.listdir(directory) if f.startswith(prefix)]
            if files:
                latest = sorted(files)[-1]
                return os.path.join(directory, latest)
        except:
            pass
        return None
    
    def analyze_anomaly_patterns(self, data):
        """이상 패턴 상세 분석"""
        print(f"\n🔍 이상 패턴 상세 분석")
        print("=" * 50)
        
        # 모든 분석 데이터 합치기
        all_data = []
        sector_labels = {}
        
        if 'basic_analysis' in data:
            basic = data['basic_analysis'].copy()
            basic['DataSource'] = 'Basic'
            all_data.append(basic)
        
        if 'financial_analysis' in data:
            financial = data['financial_analysis'].copy()
            financial['DataSource'] = 'Financial'
            all_data.append(financial)
            
        if 'technology_analysis' in data:
            tech = data['technology_analysis'].copy()
            tech['DataSource'] = 'Technology'
            all_data.append(tech)
        
        if not all_data:
            print("❌ 분석할 데이터가 없습니다.")
            return
        
        combined = pd.concat(all_data, ignore_index=True)
        
        # 1. 이상 패턴 비율 분석
        print(f"\n📊 1. 이상 패턴 비율 분석")
        print("-" * 30)
        
        anomaly_by_source = combined.groupby('DataSource')['IsAnomaly'].agg(['count', 'sum', 'mean'])
        anomaly_by_source['anomaly_rate'] = anomaly_by_source['mean'] * 100
        
        for source, row in anomaly_by_source.iterrows():
            print(f"  • {source:12s}: {row['anomaly_rate']:5.1f}% ({row['sum']:3.0f}/{row['count']:3.0f} 건)")
        
        # 2. 어닝 서프라이즈 분포
        print(f"\n📈 2. 어닝 서프라이즈 분포 분석")
        print("-" * 30)
        
        surprise_stats = combined.groupby('DataSource')['EarningsSurprise%'].describe()
        
        for source in surprise_stats.index:
            stats = surprise_stats.loc[source]
            print(f"  • {source:12s}: 평균 {stats['mean']:+5.1f}%, 최대 {stats['max']:+6.1f}%, 최소 {stats['min']:+6.1f}%")
        
        # 3. 기간별 이상 패턴
        print(f"\n⏱️ 3. 기간별 이상 패턴 분석")
        print("-" * 30)
        
        period_anomaly = combined[combined['IsAnomaly'] == True].groupby(['DataSource', 'Period']).size().unstack(fill_value=0)
        
        for source in period_anomaly.index:
            print(f"  • {source:12s}:")
            for period in [1, 3, 5, 10, 20]:
                if period in period_anomaly.columns:
                    count = period_anomaly.loc[source, period]
                    print(f"    - {period:2d}일 후: {count:2d} 건")
        
        # 4. 극단적 사례 분석
        print(f"\n🚨 4. 극단적 이상 패턴 사례")
        print("-" * 30)
        
        extreme_cases = combined[
            (combined['IsAnomaly'] == True) & 
            (combined['EarningsSurprise%'] > 20)
        ].nlargest(10, 'EarningsSurprise%')
        
        if not extreme_cases.empty:
            print("  🔝 상위 극단 사례:")
            for i, (_, row) in enumerate(extreme_cases.iterrows(), 1):
                date = pd.to_datetime(row['EarningsDate']).strftime('%Y-%m-%d')
                print(f"    {i:2d}. {row['Symbol']:8s} | {date} | "
                      f"서프라이즈: {row['EarningsSurprise%']:+6.1f}% | "
                      f"{row['Period']}일: {row['PricePerformance%']:+6.1f}% | "
                      f"출처: {row['DataSource']}")
        
        return combined
    
    def analyze_sector_differences(self, data):
        """섹터 간 차이점 분석"""
        print(f"\n🏢 섹터 간 차이점 분석")
        print("=" * 50)
        
        if 'sector_comparison' not in data:
            print("❌ 섹터 비교 데이터가 없습니다.")
            return
        
        comparison = data['sector_comparison']
        
        # 1. 섹터별 순위
        print(f"\n🏆 1. 섹터별 이상 패턴 순위")
        print("-" * 30)
        
        for i, (sector, rate) in enumerate(comparison['sector_rankings']['ranking_list'], 1):
            cases = comparison['total_cases'][sector]
            print(f"  {i}. {sector:15s}: {rate:5.1f}% ({cases:3d} 건)")
        
        # 2. 섹터 특성 분석
        print(f"\n📊 2. 섹터 특성 분석")
        print("-" * 30)
        
        if 'financial_analysis' in data and 'technology_analysis' in data:
            financial = data['financial_analysis']
            technology = data['technology_analysis']
            
            # 평균 서프라이즈 비교
            fin_surprise = financial['EarningsSurprise%'].mean()
            tech_surprise = technology['EarningsSurprise%'].mean()
            
            print(f"  • 평균 어닝 서프라이즈:")
            print(f"    - 금융 섹터: {fin_surprise:+5.1f}%")
            print(f"    - 기술 섹터: {tech_surprise:+5.1f}%")
            
            # 변동성 비교
            fin_volatility = financial['PricePerformance%'].std()
            tech_volatility = technology['PricePerformance%'].std()
            
            print(f"  • 주가 성과 변동성:")
            print(f"    - 금융 섹터: {fin_volatility:.1f}%")
            print(f"    - 기술 섹터: {tech_volatility:.1f}%")
    
    def find_investment_insights(self, combined_data):
        """투자 인사이트 도출"""
        print(f"\n💡 투자 인사이트 도출")
        print("=" * 50)
        
        # 1. 가장 위험한 종목들
        print(f"\n🚨 1. 이상 패턴 빈발 종목 (위험 신호)")
        print("-" * 30)
        
        risky_stocks = combined_data[combined_data['IsAnomaly'] == True]['Symbol'].value_counts().head(5)
        
        for symbol, count in risky_stocks.items():
            total_cases = len(combined_data[combined_data['Symbol'] == symbol])
            risk_rate = count / total_cases * 100
            print(f"  • {symbol:8s}: {count:2d}/{total_cases:2d} 건 ({risk_rate:4.1f}%)")
        
        # 2. 가장 안전한 종목들
        print(f"\n🛡️ 2. 이상 패턴 희소 종목 (안전 신호)")
        print("-" * 30)
        
        stock_anomaly_rates = combined_data.groupby('Symbol').agg({
            'IsAnomaly': ['count', 'sum']
        }).round(1)
        
        stock_anomaly_rates.columns = ['total', 'anomaly']
        stock_anomaly_rates['rate'] = stock_anomaly_rates['anomaly'] / stock_anomaly_rates['total'] * 100
        
        safe_stocks = stock_anomaly_rates[stock_anomaly_rates['total'] >= 10].nsmallest(5, 'rate')
        
        for symbol, row in safe_stocks.iterrows():
            print(f"  • {symbol:8s}: {row['anomaly']:2.0f}/{row['total']:2.0f} 건 ({row['rate']:4.1f}%)")
        
        # 3. 기간별 위험도
        print(f"\n⏰ 3. 기간별 위험도 분석")
        print("-" * 30)
        
        period_risk = combined_data.groupby('Period')['IsAnomaly'].mean() * 100
        
        for period in sorted(period_risk.index):
            print(f"  • {period:2d}일 후: {period_risk[period]:4.1f}% 위험")
        
        most_dangerous_period = period_risk.idxmax()
        print(f"\n  🔥 가장 위험한 기간: {most_dangerous_period}일 후 ({period_risk[most_dangerous_period]:.1f}%)")
        
        # 4. 어닝 서프라이즈 임계점
        print(f"\n📊 4. 위험한 서프라이즈 수준")
        print("-" * 30)
        
        # 서프라이즈 구간별 이상 패턴 비율
        surprise_bins = pd.cut(combined_data['EarningsSurprise%'], 
                              bins=[-100, 0, 10, 20, 50, 100], 
                              labels=['부정적', '0-10%', '10-20%', '20-50%', '50%+'])
        
        surprise_risk = combined_data.groupby(surprise_bins)['IsAnomaly'].mean() * 100
        
        for level, risk in surprise_risk.items():
            if not pd.isna(risk):
                print(f"  • {level:8s} 서프라이즈: {risk:4.1f}% 위험")
    
    def generate_recommendations(self, combined_data):
        """투자 권장사항 생성"""
        print(f"\n🎯 투자 권장사항")
        print("=" * 50)
        
        print(f"\n✅ DO (추천)")
        print("-" * 20)
        print(f"1. 어닝 발표 후 3-5일간 주의 깊게 모니터링")
        print(f"2. 20% 이상 서프라이즈 시 과도한 기대 금지")
        print(f"3. 금융/기술 섹터는 30% 확률로 예상과 다르게 움직임을 인지")
        print(f"4. 이상 패턴 빈발 종목은 어닝 전후 신중한 접근")
        
        print(f"\n❌ DON'T (주의)")
        print("-" * 20)
        print(f"1. 긍정적 어닝 서프라이즈 = 주가 상승이라는 단순 공식 믿지 말기")
        print(f"2. 어닝 발표 직후 즉시 매수/매도 결정 금지")
        print(f"3. 대형주(BRK-B 등)라고 해서 이상 패턴에서 자유롭다고 생각하지 말기")
        print(f"4. 50% 이상 극단적 서프라이즈 시 오히려 더 신중하게 접근")
        
        # 상위 위험 종목 경고
        risky_stocks = combined_data[combined_data['IsAnomaly'] == True]['Symbol'].value_counts().head(3)
        if not risky_stocks.empty:
            print(f"\n⚠️ 특별 주의 종목")
            print("-" * 20)
            for symbol in risky_stocks.index:
                print(f"• {symbol}: 이상 패턴 빈발 종목")

def main():
    """메인 실행"""
    explorer = LibertyDataExplorer()
    
    print("🚀 LIBERTY 분석 결과 탐색 시작")
    print("=" * 60)
    
    # 데이터 로드
    data = explorer.load_all_data()
    
    if not data:
        print("❌ 분석할 데이터가 없습니다.")
        return
    
    # 분석 실행
    combined_data = explorer.analyze_anomaly_patterns(data)
    
    if combined_data is not None:
        explorer.analyze_sector_differences(data)
        explorer.find_investment_insights(combined_data)
        explorer.generate_recommendations(combined_data)
        
        print(f"\n✅ 분석 완료! 위 인사이트를 참고하여 투자 전략을 수립하세요.")
    
    return data, combined_data

if __name__ == "__main__":
    data, combined = main()