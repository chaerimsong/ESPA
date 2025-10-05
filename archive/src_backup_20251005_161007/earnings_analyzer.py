"""
어닝 분석 모듈
어닝 서프라이즈 계산 및 패턴 분석
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json


class EarningsAnalyzer:
    """어닝 데이터 분석 클래스"""
    
    def __init__(self, config_path: str = "config/settings.json"):
        """설정 파일을 로드하여 초기화"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.surprise_threshold = self.config['analysis']['earnings_surprise_threshold']
        self.decline_threshold = self.config['analysis']['price_decline_threshold']
        self.sideways_range = self.config['analysis']['sideways_threshold']
        self.analysis_periods = self.config['analysis']['analysis_periods']
    
    def calculate_earnings_surprise(self, actual_eps: float, estimated_eps: float) -> float:
        """
        어닝 서프라이즈 계산
        
        Args:
            actual_eps: 실제 EPS
            estimated_eps: 예상 EPS
        
        Returns:
            어닝 서프라이즈 퍼센트
        """
        if pd.isna(actual_eps) or pd.isna(estimated_eps) or estimated_eps == 0:
            return np.nan
        
        return ((actual_eps - estimated_eps) / abs(estimated_eps)) * 100
    
    def categorize_earnings_surprise(self, surprise_pct: float) -> str:
        """
        어닝 서프라이즈 카테고리 분류
        
        Args:
            surprise_pct: 어닝 서프라이즈 퍼센트
        
        Returns:
            카테고리 ('Positive', 'Negative', 'Neutral')
        """
        if pd.isna(surprise_pct):
            return 'Unknown'
        elif surprise_pct > self.surprise_threshold:
            return 'Positive'
        elif surprise_pct < -self.surprise_threshold:
            return 'Negative'
        else:
            return 'Neutral'
    
    def calculate_price_performance(self, price_data: pd.DataFrame, 
                                  earnings_date: datetime, 
                                  periods: List[int] = None) -> Dict[str, float]:
        """
        어닝 발표 후 주가 성과 계산
        
        Args:
            price_data: 주가 데이터 DataFrame
            earnings_date: 어닝 발표일
            periods: 분석 기간 리스트 (일 단위)
        
        Returns:
            기간별 수익률 딕셔너리
        """
        if periods is None:
            periods = self.analysis_periods
        
        # 어닝 발표일 기준 주가 찾기
        price_data = price_data.copy()
        price_data['Date'] = pd.to_datetime(price_data['Date'])
        
        # 어닝 발표일 이후 첫 거래일 찾기 (timezone 처리)
        earnings_date = pd.to_datetime(earnings_date).tz_localize(None) if pd.to_datetime(earnings_date).tz is None else pd.to_datetime(earnings_date).tz_convert(None)
        price_data_clean = price_data.copy()
        price_data_clean['Date'] = pd.to_datetime(price_data_clean['Date']).dt.tz_localize(None)
        after_earnings = price_data_clean[price_data_clean['Date'] >= earnings_date].sort_values('Date')
        
        if after_earnings.empty:
            return {f'{period}d': np.nan for period in periods}
        
        base_price = after_earnings.iloc[0]['Close']  # 어닝 발표 후 첫 거래일 종가
        
        performance = {}
        
        for period in periods:
            # 해당 기간 내 가장 가까운 거래일 찾기
            target_date = earnings_date + timedelta(days=period)
            
            period_data = price_data_clean[
                (price_data_clean['Date'] >= earnings_date) & 
                (price_data_clean['Date'] <= target_date)
            ].sort_values('Date')
            
            if len(period_data) > 0:
                target_price = period_data.iloc[-1]['Close']  # 마지막 거래일 종가
                performance[f'{period}d'] = ((target_price - base_price) / base_price) * 100
            else:
                performance[f'{period}d'] = np.nan
        
        return performance
    
    def categorize_price_movement(self, performance_pct: float) -> str:
        """
        주가 움직임 카테고리 분류
        
        Args:
            performance_pct: 수익률 퍼센트
        
        Returns:
            카테고리 ('Decline', 'Sideways', 'Rise')
        """
        if pd.isna(performance_pct):
            return 'Unknown'
        elif performance_pct < self.decline_threshold:
            return 'Decline'
        elif self.sideways_range['min'] <= performance_pct <= self.sideways_range['max']:
            return 'Sideways'
        else:
            return 'Rise'
    
    def detect_anomaly_pattern(self, earnings_surprise: float, price_performance: float) -> bool:
        """
        이상 패턴 감지 (어닝 서프라이즈 vs 주가 움직임 불일치)
        
        Args:
            earnings_surprise: 어닝 서프라이즈 퍼센트
            price_performance: 주가 수익률 퍼센트
        
        Returns:
            이상 패턴 여부
        """
        if pd.isna(earnings_surprise) or pd.isna(price_performance):
            return False
        
        # 긍정적 어닝 서프라이즈 + 주가 하락/횡보
        positive_surprise = earnings_surprise > self.surprise_threshold
        poor_performance = price_performance <= self.sideways_range['max']
        
        return positive_surprise and poor_performance
    
    def analyze_earnings_data(self, earnings_df: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
        """
        어닝 데이터 종합 분석
        
        Args:
            earnings_df: 어닝 데이터 DataFrame
            price_df: 주가 데이터 DataFrame
        
        Returns:
            분석 결과 DataFrame
        """
        results = []
        
        # 심볼별로 분석
        for symbol in earnings_df['Symbol'].unique():
            symbol_earnings = earnings_df[earnings_df['Symbol'] == symbol].copy()
            symbol_price = price_df[price_df['Symbol'] == symbol].copy()
            
            for _, earnings_row in symbol_earnings.iterrows():
                earnings_date = pd.to_datetime(earnings_row['Date'])
                
                # 어닝 서프라이즈 계산
                surprise = self.calculate_earnings_surprise(
                    earnings_row['ActualEPS'], 
                    earnings_row['EstimatedEPS']
                )
                
                surprise_category = self.categorize_earnings_surprise(surprise)
                
                # 주가 성과 계산
                performance = self.calculate_price_performance(symbol_price, earnings_date)
                
                # 각 기간별 분석
                for period in self.analysis_periods:
                    period_key = f'{period}d'
                    period_performance = performance.get(period_key, np.nan)
                    
                    price_category = self.categorize_price_movement(period_performance)
                    is_anomaly = self.detect_anomaly_pattern(surprise, period_performance)
                    
                    result = {
                        'Symbol': symbol,
                        'EarningsDate': earnings_date,
                        'ActualEPS': earnings_row['ActualEPS'],
                        'EstimatedEPS': earnings_row['EstimatedEPS'],
                        'EarningsSurprise%': surprise,
                        'SurpriseCategory': surprise_category,
                        'Period': period,
                        'PricePerformance%': period_performance,
                        'PriceCategory': price_category,
                        'IsAnomaly': is_anomaly,
                        'AnalysisDate': datetime.now()
                    }
                    
                    results.append(result)
        
        return pd.DataFrame(results)
    
    def filter_anomaly_stocks(self, analysis_df: pd.DataFrame, 
                            min_surprise: float = None,
                            max_performance: float = None,
                            periods: List[int] = None) -> pd.DataFrame:
        """
        이상 패턴 종목 필터링
        
        Args:
            analysis_df: 분석 결과 DataFrame
            min_surprise: 최소 어닝 서프라이즈 기준
            max_performance: 최대 주가 성과 기준
            periods: 필터링할 기간들
        
        Returns:
            필터링된 이상 패턴 종목들
        """
        filtered = analysis_df.copy()
        
        # 기본 필터링: 이상 패턴만
        filtered = filtered[filtered['IsAnomaly'] == True]
        
        # 추가 필터링
        if min_surprise is not None:
            filtered = filtered[filtered['EarningsSurprise%'] >= min_surprise]
        
        if max_performance is not None:
            filtered = filtered[filtered['PricePerformance%'] <= max_performance]
        
        if periods is not None:
            filtered = filtered[filtered['Period'].isin(periods)]
        
        # 결과 정렬
        filtered = filtered.sort_values([
            'EarningsDate', 'EarningsSurprise%'
        ], ascending=[False, False])
        
        return filtered
    
    def generate_summary_report(self, analysis_df: pd.DataFrame) -> Dict:
        """
        분석 결과 요약 리포트 생성
        
        Args:
            analysis_df: 분석 결과 DataFrame
        
        Returns:
            요약 리포트 딕셔너리
        """
        total_cases = len(analysis_df)
        anomaly_cases = len(analysis_df[analysis_df['IsAnomaly'] == True])
        
        # 카테고리별 통계
        surprise_stats = analysis_df['SurpriseCategory'].value_counts().to_dict()
        price_stats = analysis_df['PriceCategory'].value_counts().to_dict()
        
        # 기간별 이상 패턴 비율
        period_anomaly_rates = {}
        for period in self.analysis_periods:
            period_data = analysis_df[analysis_df['Period'] == period]
            if len(period_data) > 0:
                anomaly_rate = len(period_data[period_data['IsAnomaly'] == True]) / len(period_data) * 100
                period_anomaly_rates[f'{period}d'] = round(anomaly_rate, 2)
        
        # 상위 이상 패턴 종목
        top_anomalies = analysis_df[analysis_df['IsAnomaly'] == True].nlargest(10, 'EarningsSurprise%')
        
        summary = {
            'total_analysis_cases': total_cases,
            'total_anomaly_cases': anomaly_cases,
            'anomaly_rate': round(anomaly_cases / total_cases * 100, 2) if total_cases > 0 else 0,
            'surprise_category_distribution': surprise_stats,
            'price_category_distribution': price_stats,
            'period_anomaly_rates': period_anomaly_rates,
            'top_anomaly_stocks': top_anomalies[['Symbol', 'EarningsDate', 'EarningsSurprise%', 'PricePerformance%', 'Period']].to_dict('records'),
            'report_generated': datetime.now().isoformat()
        }
        
        return summary


if __name__ == "__main__":
    # 테스트용 데이터 생성
    print("🔬 어닝 분석 모듈 테스트...")
    
    analyzer = EarningsAnalyzer()
    
    # 테스트용 어닝 데이터
    test_earnings = pd.DataFrame({
        'Symbol': ['AAPL', 'AAPL', 'MSFT', 'MSFT'],
        'Date': ['2024-08-01', '2024-05-01', '2024-07-15', '2024-04-15'],
        'ActualEPS': [2.95, 1.53, 3.04, 2.94],
        'EstimatedEPS': [2.84, 1.45, 2.89, 2.83]
    })
    
    # 테스트용 주가 데이터 (샘플)
    test_price = pd.DataFrame({
        'Symbol': ['AAPL'] * 100 + ['MSFT'] * 100,
        'Date': pd.date_range('2024-07-01', periods=100).tolist() + pd.date_range('2024-06-01', periods=100).tolist(),
        'Close': np.random.normal(220, 10, 100).tolist() + np.random.normal(420, 20, 100).tolist()
    })
    
    # 분석 실행
    results = analyzer.analyze_earnings_data(test_earnings, test_price)
    
    print(f"✅ 분석 완료: {len(results)} 건의 분석 결과")
    
    # 이상 패턴 필터링
    anomalies = analyzer.filter_anomaly_stocks(results)
    print(f"🚨 이상 패턴 감지: {len(anomalies)} 건")
    
    # 요약 리포트
    summary = analyzer.generate_summary_report(results)
    print(f"📊 요약 리포트:")
    print(f"  - 총 분석 케이스: {summary['total_analysis_cases']}")
    print(f"  - 이상 패턴 케이스: {summary['total_anomaly_cases']}")
    print(f"  - 이상 패턴 비율: {summary['anomaly_rate']}%")