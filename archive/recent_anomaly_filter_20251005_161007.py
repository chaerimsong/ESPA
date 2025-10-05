#!/usr/bin/env python3
"""
LIBERTY - 최근 분기 이상 패턴 필터링 도구
===========================================

최근 분기에서 어닝 서프라이즈가 있었는데도 주가가 미약하게만 상승하거나 
횡보한 종목들을 필터링하고 분석하는 도구

작성자: LIBERTY 시스템
날짜: 2025-10-05
"""

import pandas as pd
import json
from datetime import datetime, timedelta
import os
from typing import Dict, List, Tuple

class RecentAnomalyFilter:
    def __init__(self, data_path: str = "data/processed"):
        """
        최근 이상 패턴 필터 초기화
        
        Args:
            data_path: 처리된 데이터 파일들이 있는 경로
        """
        self.data_path = data_path
        self.current_date = datetime(2025, 10, 5)  # 현재 날짜
        
    def load_latest_data(self) -> Tuple[pd.DataFrame, Dict]:
        """
        가장 최신 분석 데이터를 로드
        
        Returns:
            Tuple[DataFrame, Dict]: (상세 데이터, 리포트 요약)
        """
        # 가장 최신 파일들 찾기
        files = os.listdir(self.data_path)
        
        # 기본 분석 파일
        basic_files = [f for f in files if f.startswith('analysis_2y_') and f.endswith('.csv')]
        if basic_files:
            latest_basic = sorted(basic_files)[-1]
            basic_df = pd.read_csv(os.path.join(self.data_path, latest_basic))
        else:
            basic_df = pd.DataFrame()
            
        # 섹터 분석 파일들
        sector_files = [f for f in files if 'sector_' in f and f.endswith('.csv')]
        sector_dfs = []
        for sector_file in sector_files:
            df = pd.read_csv(os.path.join(self.data_path, sector_file))
            df['Source'] = sector_file.split('_')[1]  # financial, technology 등
            sector_dfs.append(df)
        
        # 모든 데이터 결합
        all_dfs = [basic_df] + sector_dfs if not basic_df.empty else sector_dfs
        if all_dfs:
            combined_df = pd.concat(all_dfs, ignore_index=True)
        else:
            combined_df = pd.DataFrame()
            
        # 리포트 로드
        report_files = [f for f in files if f.startswith('report_') and f.endswith('.json')]
        if report_files:
            latest_report = sorted(report_files)[-1]
            with open(os.path.join(self.data_path, latest_report), 'r') as f:
                report = json.load(f)
        else:
            report = {}
            
        return combined_df, report
    
    def filter_recent_quarters(self, df: pd.DataFrame, months_back: int = 6) -> pd.DataFrame:
        """
        최근 N개월 이내의 어닝 데이터만 필터링
        
        Args:
            df: 전체 데이터프레임
            months_back: 몇 개월 전까지 포함할지
            
        Returns:
            DataFrame: 필터링된 데이터
        """
        cutoff_date = self.current_date - timedelta(days=months_back * 30)
        
        # EarningsDate 컬럼을 datetime으로 변환
        df['EarningsDate'] = pd.to_datetime(df['EarningsDate'])
        
        # 최근 데이터만 필터링
        recent_df = df[df['EarningsDate'] >= cutoff_date].copy()
        
        print(f"📅 필터링 기준: {cutoff_date.strftime('%Y-%m-%d')} 이후")
        print(f"📊 전체 데이터: {len(df)} 건 → 최근 데이터: {len(recent_df)} 건")
        
        return recent_df
    
    def identify_weak_responders(self, df: pd.DataFrame, 
                                min_surprise: float = 5.0,
                                max_price_gain: float = 3.0) -> pd.DataFrame:
        """
        어닝 서프라이즈는 좋은데 주가 반응이 미약한 종목들 식별
        
        Args:
            df: 데이터프레임
            min_surprise: 최소 어닝 서프라이즈 (%)
            max_price_gain: 최대 주가 상승률 (%)
            
        Returns:
            DataFrame: 미약 반응 종목들
        """
        # 조건 필터링
        weak_responders = df[
            (df['EarningsSurprise%'] >= min_surprise) &  # 좋은 어닝 서프라이즈
            (df['PricePerformance%'] <= max_price_gain) &  # 미약한 주가 상승
            (df['PricePerformance%'] >= -2.0)  # 너무 큰 하락은 제외
        ].copy()
        
        return weak_responders
    
    def analyze_weak_responders(self, weak_df: pd.DataFrame) -> Dict:
        """
        미약 반응 종목들에 대한 상세 분석
        
        Args:
            weak_df: 미약 반응 종목 데이터프레임
            
        Returns:
            Dict: 분석 결과
        """
        if len(weak_df) == 0:
            return {"message": "조건에 맞는 종목이 없습니다."}
        
        analysis = {}
        
        # 1. 기본 통계
        analysis['total_cases'] = len(weak_df)
        analysis['avg_surprise'] = weak_df['EarningsSurprise%'].mean()
        analysis['avg_price_performance'] = weak_df['PricePerformance%'].mean()
        
        # 2. 종목별 빈도
        stock_counts = weak_df['Symbol'].value_counts()
        analysis['frequent_stocks'] = stock_counts.head(10).to_dict()
        
        # 3. 기간별 분석
        if 'Period' in weak_df.columns:
            period_analysis = weak_df.groupby('Period').agg({
                'EarningsSurprise%': 'mean',
                'PricePerformance%': 'mean',
                'Symbol': 'count'
            }).round(2)
            analysis['period_breakdown'] = period_analysis.to_dict()
        
        # 4. 최근 사례들 (가장 최근 어닝 날짜 순)
        recent_cases = weak_df.nlargest(20, 'EarningsDate')[
            ['Symbol', 'EarningsDate', 'EarningsSurprise%', 'PricePerformance%', 'Period']
        ].to_dict('records')
        analysis['recent_cases'] = recent_cases
        
        # 5. 섹터별 분석 (있는 경우)
        if 'Source' in weak_df.columns:
            sector_analysis = weak_df.groupby('Source').agg({
                'EarningsSurprise%': 'mean',
                'PricePerformance%': 'mean',
                'Symbol': 'count'
            }).round(2)
            analysis['sector_breakdown'] = sector_analysis.to_dict()
        
        return analysis
    
    def generate_investment_alerts(self, weak_df: pd.DataFrame) -> List[Dict]:
        """
        투자 알림 생성 - 최근 이상 패턴을 보인 종목들
        
        Args:
            weak_df: 미약 반응 종목 데이터프레임
            
        Returns:
            List[Dict]: 투자 알림 리스트
        """
        alerts = []
        
        # 최근 30일 이내 사례만
        recent_cutoff = self.current_date - timedelta(days=30)
        very_recent = weak_df[weak_df['EarningsDate'] >= recent_cutoff]
        
        for _, row in very_recent.iterrows():
            alert = {
                'symbol': row['Symbol'],
                'earnings_date': row['EarningsDate'].strftime('%Y-%m-%d'),
                'surprise': round(row['EarningsSurprise%'], 1),
                'price_performance': round(row['PricePerformance%'], 1),
                'period_days': row.get('Period', 'Unknown'),
                'alert_type': self._classify_alert(row),
                'risk_level': self._assess_risk(row)
            }
            alerts.append(alert)
        
        # 위험도 순으로 정렬
        alerts.sort(key=lambda x: (x['risk_level'], -x['surprise']), reverse=True)
        
        return alerts
    
    def _classify_alert(self, row: pd.Series) -> str:
        """알림 유형 분류"""
        surprise = row['EarningsSurprise%']
        performance = row['PricePerformance%']
        
        if surprise >= 20 and performance <= 1:
            return "HIGH_SURPRISE_NO_REACTION"
        elif surprise >= 10 and performance <= 0:
            return "GOOD_SURPRISE_NEGATIVE"
        elif surprise >= 5 and abs(performance) <= 2:
            return "SIDEWAYS_DESPITE_BEAT"
        else:
            return "WEAK_REACTION"
    
    def _assess_risk(self, row: pd.Series) -> int:
        """위험도 평가 (1-5, 5가 가장 위험)"""
        surprise = row['EarningsSurprise%']
        performance = row['PricePerformance%']
        
        if surprise >= 20 and performance <= 0:
            return 5
        elif surprise >= 15 and performance <= 1:
            return 4
        elif surprise >= 10 and performance <= 2:
            return 3
        elif surprise >= 5 and performance <= 3:
            return 2
        else:
            return 1
    
    def run_analysis(self, months_back: int = 6, min_surprise: float = 5.0, 
                    max_price_gain: float = 3.0) -> Dict:
        """
        전체 분석 실행
        
        Args:
            months_back: 분석할 과거 개월 수
            min_surprise: 최소 어닝 서프라이즈
            max_price_gain: 최대 주가 상승률
            
        Returns:
            Dict: 전체 분석 결과
        """
        print("🔍 LIBERTY - 최근 분기 이상 패턴 분석 시작")
        print("=" * 50)
        
        # 1. 데이터 로드
        print("📊 데이터 로딩 중...")
        df, report = self.load_latest_data()
        
        if df.empty:
            return {"error": "분석할 데이터가 없습니다."}
        
        # 2. 최근 데이터 필터링
        print("\n📅 최근 데이터 필터링 중...")
        recent_df = self.filter_recent_quarters(df, months_back)
        
        # 3. 미약 반응 종목 식별
        print(f"\n🎯 필터링 조건:")
        print(f"   • 어닝 서프라이즈: {min_surprise}% 이상")
        print(f"   • 주가 상승률: {max_price_gain}% 이하")
        
        weak_df = self.identify_weak_responders(recent_df, min_surprise, max_price_gain)
        
        # 4. 상세 분석
        print(f"\n📈 미약 반응 종목 발견: {len(weak_df)} 건")
        analysis = self.analyze_weak_responders(weak_df)
        
        # 5. 투자 알림 생성
        alerts = self.generate_investment_alerts(weak_df)
        
        # 6. 결과 통합
        result = {
            'analysis_date': self.current_date.strftime('%Y-%m-%d'),
            'filter_criteria': {
                'months_back': months_back,
                'min_surprise': min_surprise,
                'max_price_gain': max_price_gain
            },
            'data_summary': {
                'total_records': len(df),
                'recent_records': len(recent_df),
                'weak_responders': len(weak_df)
            },
            'analysis': analysis,
            'investment_alerts': alerts,
            'raw_data': weak_df.to_dict('records') if not weak_df.empty else []
        }
        
        return result
    
    def print_results(self, result: Dict):
        """결과를 보기 좋게 출력"""
        print("\n🎯 최근 분기 이상 패턴 분석 결과")
        print("=" * 50)
        
        if 'error' in result:
            print(f"❌ {result['error']}")
            return
        
        # 데이터 요약
        summary = result['data_summary']
        print(f"📊 데이터 요약:")
        print(f"   • 전체 기록: {summary['total_records']:,} 건")
        print(f"   • 최근 기록: {summary['recent_records']:,} 건")
        print(f"   • 미약 반응: {summary['weak_responders']:,} 건")
        
        # 분석 결과
        if result['analysis'] and 'total_cases' in result['analysis']:
            analysis = result['analysis']
            print(f"\n📈 분석 결과:")
            print(f"   • 평균 어닝 서프라이즈: {analysis['avg_surprise']:.1f}%")
            print(f"   • 평균 주가 성과: {analysis['avg_price_performance']:.1f}%")
            
            # 빈발 종목
            if 'frequent_stocks' in analysis:
                print(f"\n🔴 자주 나타나는 종목 (상위 5개):")
                for symbol, count in list(analysis['frequent_stocks'].items())[:5]:
                    print(f"   • {symbol}: {count} 건")
        
        # 투자 알림
        alerts = result['investment_alerts']
        if alerts:
            print(f"\n🚨 최근 투자 알림 (상위 10개):")
            for i, alert in enumerate(alerts[:10], 1):
                risk_emoji = "🔥" if alert['risk_level'] >= 4 else "⚠️" if alert['risk_level'] >= 3 else "📋"
                print(f"   {i:2d}. {risk_emoji} {alert['symbol']} | {alert['earnings_date']} | "
                      f"서프라이즈: +{alert['surprise']}% | 주가: {alert['price_performance']:+.1f}%")


def main():
    """메인 실행 함수"""
    filter_tool = RecentAnomalyFilter()
    
    # 기본 분석 실행
    result = filter_tool.run_analysis(
        months_back=6,      # 최근 6개월
        min_surprise=5.0,   # 5% 이상 서프라이즈
        max_price_gain=3.0  # 3% 이하 주가 상승
    )
    
    # 결과 출력
    filter_tool.print_results(result)
    
    # 결과 저장
    output_file = f"data/processed/recent_anomaly_filter_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        # DataFrame을 JSON 직렬화 가능하게 변환
        if 'raw_data' in result:
            for record in result['raw_data']:
                if 'EarningsDate' in record and hasattr(record['EarningsDate'], 'strftime'):
                    record['EarningsDate'] = record['EarningsDate'].strftime('%Y-%m-%d')
        
        json.dump(result, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n💾 결과 저장: {output_file}")
    
    return result


if __name__ == "__main__":
    main()