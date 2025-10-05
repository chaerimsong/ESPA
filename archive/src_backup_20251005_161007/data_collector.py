"""
데이터 수집 모듈
yfinance, Alpha Vantage, SEC API를 통해 주가 및 어닝 데이터 수집
"""

import yfinance as yf
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import time
import os
from typing import Dict, List, Optional, Tuple


class DataCollector:
    """주가 및 어닝 데이터 수집 클래스"""
    
    def __init__(self, config_path: str = "config/settings.json"):
        """설정 파일을 로드하여 초기화"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.alpha_vantage_key = self.config['data_sources']['alpha_vantage']['api_key']
        self.sec_headers = self.config['data_sources']['sec']['headers']
        self.raw_data_path = self.config['data_storage']['raw_data_path']
        
        # 디렉토리 생성
        os.makedirs(self.raw_data_path, exist_ok=True)
    
    def get_stock_price_data(self, symbol: str, period: str = "2y") -> pd.DataFrame:
        """
        yfinance를 사용하여 주가 데이터 수집
        
        Args:
            symbol: 주식 심볼 (예: 'AAPL')
            period: 데이터 기간 ('1mo', '3mo', '6mo', '1y', '2y', '5y', 'max')
        
        Returns:
            주가 데이터 DataFrame
        """
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            if hist.empty:
                print(f"❌ {symbol}: 주가 데이터를 찾을 수 없습니다.")
                return pd.DataFrame()
            
            # 데이터 정리
            hist.reset_index(inplace=True)
            hist['Symbol'] = symbol
            hist['Date'] = pd.to_datetime(hist['Date'])
            
            print(f"✅ {symbol}: {len(hist)}일간 주가 데이터 수집 완료")
            return hist
            
        except Exception as e:
            print(f"❌ {symbol} 주가 데이터 수집 오류: {e}")
            return pd.DataFrame()
    
    def get_earnings_data_alpha_vantage(self, symbol: str) -> pd.DataFrame:
        """
        Alpha Vantage API를 사용하여 어닝 데이터 수집
        
        Args:
            symbol: 주식 심볼
        
        Returns:
            어닝 데이터 DataFrame
        """
        try:
            url = f"https://www.alphavantage.co/query?function=EARNINGS&symbol={symbol}&apikey={self.alpha_vantage_key}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if "quarterlyEarnings" not in data:
                print(f"❌ {symbol}: Alpha Vantage 어닝 데이터 없음 - {data}")
                return pd.DataFrame()
            
            earnings = data["quarterlyEarnings"]
            df = pd.DataFrame(earnings)
            
            if df.empty:
                return pd.DataFrame()
            
            # 데이터 정리
            df['Symbol'] = symbol
            df['Date'] = pd.to_datetime(df['fiscalDateEnding'])
            df['ActualEPS'] = pd.to_numeric(df['reportedEPS'], errors='coerce')
            df['EstimatedEPS'] = pd.to_numeric(df['estimatedEPS'], errors='coerce')
            
            # 어닝 서프라이즈 계산
            df['EarningsSurprise'] = np.where(
                df['EstimatedEPS'] != 0,
                ((df['ActualEPS'] - df['EstimatedEPS']) / abs(df['EstimatedEPS'])) * 100,
                np.nan
            )
            
            # 정렬
            df = df.sort_values('Date', ascending=False).reset_index(drop=True)
            
            print(f"✅ {symbol}: {len(df)}개 분기 어닝 데이터 수집 완료")
            return df[['Symbol', 'Date', 'ActualEPS', 'EstimatedEPS', 'EarningsSurprise']]
            
        except Exception as e:
            print(f"❌ {symbol} Alpha Vantage 어닝 데이터 오류: {e}")
            return pd.DataFrame()
    
    def get_earnings_data_sec(self, symbol: str, cik: str) -> pd.DataFrame:
        """
        SEC API를 사용하여 어닝 데이터 수집
        
        Args:
            symbol: 주식 심볼
            cik: SEC CIK 번호
        
        Returns:
            SEC EPS 데이터 DataFrame
        """
        try:
            url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik.zfill(10)}/us-gaap/EarningsPerShareDiluted.json"
            response = requests.get(url, headers=self.sec_headers, timeout=10)
            
            if response.status_code != 200:
                print(f"❌ {symbol}: SEC API 오류 {response.status_code}")
                return pd.DataFrame()
            
            data = response.json()
            units = data.get('units', {})
            
            if 'USD/shares' not in units:
                print(f"❌ {symbol}: SEC EPS 데이터 형식 오류")
                return pd.DataFrame()
            
            eps_data = units['USD/shares']
            df = pd.DataFrame(eps_data)
            
            if df.empty:
                return pd.DataFrame()
            
            # 분기별 데이터만 필터링 (10-Q, 10-K)
            df = df[df['form'].isin(['10-Q', '10-K'])].copy()
            
            # 데이터 정리
            df['Symbol'] = symbol
            df['Date'] = pd.to_datetime(df['end'])
            df['ActualEPS'] = pd.to_numeric(df['val'], errors='coerce')
            
            # 최신 데이터부터 정렬
            df = df.sort_values('Date', ascending=False).reset_index(drop=True)
            
            print(f"✅ {symbol}: {len(df)}개 SEC EPS 데이터 수집 완료")
            return df[['Symbol', 'Date', 'ActualEPS', 'form']].head(20)  # 최근 20개만
            
        except Exception as e:
            print(f"❌ {symbol} SEC 데이터 오류: {e}")
            return pd.DataFrame()
    
    def get_company_info(self, symbol: str) -> Dict:
        """
        회사 기본 정보 수집
        
        Args:
            symbol: 주식 심볼
        
        Returns:
            회사 정보 딕셔너리
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            company_info = {
                'symbol': symbol,
                'name': info.get('longName', 'N/A'),
                'sector': info.get('sector', 'N/A'),
                'industry': info.get('industry', 'N/A'),
                'market_cap': info.get('marketCap', 0),
                'employees': info.get('fullTimeEmployees', 0)
            }
            
            return company_info
            
        except Exception as e:
            print(f"❌ {symbol} 회사 정보 오류: {e}")
            return {'symbol': symbol, 'name': 'N/A'}
    
    def save_data(self, data: pd.DataFrame, filename: str):
        """데이터를 CSV 파일로 저장"""
        try:
            filepath = os.path.join(self.raw_data_path, filename)
            data.to_csv(filepath, index=False)
            print(f"💾 데이터 저장 완료: {filepath}")
        except Exception as e:
            print(f"❌ 데이터 저장 오류: {e}")
    
    def collect_all_data(self, symbols: List[str]) -> Dict[str, pd.DataFrame]:
        """
        여러 종목의 모든 데이터 수집
        
        Args:
            symbols: 주식 심볼 리스트
        
        Returns:
            수집된 데이터 딕셔너리
        """
        collected_data = {
            'price_data': [],
            'earnings_data': [],
            'company_info': []
        }
        
        print(f"🚀 {len(symbols)}개 종목 데이터 수집 시작...")
        
        for i, symbol in enumerate(symbols, 1):
            print(f"\n📊 [{i}/{len(symbols)}] {symbol} 데이터 수집 중...")
            
            # 주가 데이터
            price_data = self.get_stock_price_data(symbol)
            if not price_data.empty:
                collected_data['price_data'].append(price_data)
            
            # 어닝 데이터 (Alpha Vantage)
            earnings_data = self.get_earnings_data_alpha_vantage(symbol)
            if not earnings_data.empty:
                collected_data['earnings_data'].append(earnings_data)
            
            # 회사 정보
            company_info = self.get_company_info(symbol)
            collected_data['company_info'].append(company_info)
            
            # API 레이트 리밋 고려
            if i < len(symbols):
                time.sleep(1)  # 1초 대기
        
        # 데이터 합치기 및 저장
        if collected_data['price_data']:
            all_price_data = pd.concat(collected_data['price_data'], ignore_index=True)
            self.save_data(all_price_data, f"price_data_{datetime.now().strftime('%Y%m%d')}.csv")
        
        if collected_data['earnings_data']:
            all_earnings_data = pd.concat(collected_data['earnings_data'], ignore_index=True)
            self.save_data(all_earnings_data, f"earnings_data_{datetime.now().strftime('%Y%m%d')}.csv")
        
        if collected_data['company_info']:
            company_df = pd.DataFrame(collected_data['company_info'])
            self.save_data(company_df, f"company_info_{datetime.now().strftime('%Y%m%d')}.csv")
        
        print(f"\n🎉 데이터 수집 완료!")
        return collected_data


# CIK 매핑 (주요 종목들)
CIK_MAPPING = {
    'AAPL': '0000320193',
    'MSFT': '0000789019',
    'GOOGL': '0001652044',
    'AMZN': '0001018724',
    'TSLA': '0001318605',
    'META': '0001326801',
    'NVDA': '0001045810',
    'NFLX': '0001065280'
}


if __name__ == "__main__":
    # 테스트 실행
    collector = DataCollector()
    
    # 테스트용 종목들
    test_symbols = ['AAPL', 'MSFT', 'GOOGL']
    
    # 데이터 수집
    data = collector.collect_all_data(test_symbols)
    
    print(f"\n📈 수집된 데이터 요약:")
    print(f"- 주가 데이터: {len(data['price_data'])} 종목")
    print(f"- 어닝 데이터: {len(data['earnings_data'])} 종목")
    print(f"- 회사 정보: {len(data['company_info'])} 종목")