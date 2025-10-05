# 섹터별 어닝 서프라이즈 & 주가 추이 요약 보고서 생성기
import pandas as pd
from datetime import datetime

def generate_readable_report():
    print("📊 LIBERTY 섹터별 어닝 서프라이즈 & 주가 추이 보고서")
    print("=" * 80)
    print(f"📅 보고서 생성일: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M')}")
    print()
    
    # 통합 데이터 로드
    unified_df = pd.read_csv("data/processed/unified_analysis_20251005_025934.csv")
    unified_df['EarningsDate'] = pd.to_datetime(unified_df['EarningsDate'])
    
    # 섹터 정의
    sectors = {
        "💼 금융 섹터": ["BRK-B", "JPM", "V", "MA", "BAC"],
        "💻 기술 섹터": ["NVDA", "MSFT", "AAPL"]
    }
    
    # 실제 보유 종목 확인
    available_symbols = unified_df['Symbol'].unique()
    
    report_content = []
    report_content.append("📊 LIBERTY 섹터별 어닝 서프라이즈 & 주가 추이 보고서")
    report_content.append("=" * 80)
    report_content.append(f"📅 보고서 생성일: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M')}")
    report_content.append("")
    
    for sector_name, symbols in sectors.items():
        available_in_sector = [s for s in symbols if s in available_symbols]
        
        if not available_in_sector:
            continue
            
        print(f"{sector_name}")
        print("=" * 60)
        print()
        
        report_content.append(f"{sector_name}")
        report_content.append("=" * 60)
        report_content.append("")
        
        for symbol in available_in_sector:
            # 해당 종목의 최근 데이터
            symbol_data = unified_df[unified_df['Symbol'] == symbol].copy()
            
            if len(symbol_data) == 0:
                continue
            
            # 가장 최근 어닝 날짜
            latest_date = symbol_data['EarningsDate'].max()
            latest_data = symbol_data[symbol_data['EarningsDate'] == latest_date].copy()
            
            if len(latest_data) == 0:
                continue
            
            # 기본 정보
            first_row = latest_data.iloc[0]
            earnings_date = latest_date.strftime('%Y년 %m월 %d일')
            earnings_surprise = first_row['EarningsSurprise%']
            actual_eps = first_row['ActualEPS']
            estimated_eps = first_row['EstimatedEPS']
            
            # 서프라이즈 여부 판단
            if earnings_surprise >= 10:
                surprise_status = "🚀 높은 서프라이즈"
                surprise_desc = f"예상보다 {earnings_surprise:.1f}% 높음"
            elif earnings_surprise >= 5:
                surprise_status = "📈 중간 서프라이즈"
                surprise_desc = f"예상보다 {earnings_surprise:.1f}% 높음"
            elif earnings_surprise > 0:
                surprise_status = "✅ 약한 서프라이즈"
                surprise_desc = f"예상보다 {earnings_surprise:.1f}% 높음"
            else:
                surprise_status = "❌ 서프라이즈 없음"
                surprise_desc = f"예상보다 {abs(earnings_surprise):.1f}% 낮음"
            
            print(f"📈 종목명: {symbol}")
            print(f"📅 어닝 발표일: {earnings_date}")
            print(f"💰 실제 EPS: ${actual_eps:.3f} (예상: ${estimated_eps:.3f})")
            print(f"🎯 어닝 서프라이즈: {surprise_status} - {surprise_desc}")
            print()
            
            report_content.append(f"📈 종목명: {symbol}")
            report_content.append(f"📅 어닝 발표일: {earnings_date}")
            report_content.append(f"💰 실제 EPS: ${actual_eps:.3f} (예상: ${estimated_eps:.3f})")
            report_content.append(f"🎯 어닝 서프라이즈: {surprise_status} - {surprise_desc}")
            report_content.append("")
            
            # 주가 추이 분석
            print("📊 주가 추이:")
            report_content.append("📊 주가 추이:")
            
            # Period 순으로 정렬
            latest_data_sorted = latest_data.sort_values('Period')
            
            anomaly_count = 0
            price_movements = []
            
            for _, row in latest_data_sorted.iterrows():
                period = row['Period']
                performance = row['PricePerformance%']
                is_anomaly = row['IsAnomaly']
                
                if is_anomaly:
                    anomaly_count += 1
                
                # 주가 성과 분석
                if performance >= 5:
                    trend = "📈 큰 상승"
                    trend_emoji = "🟢🟢"
                elif performance >= 3:
                    trend = "📈 상승"
                    trend_emoji = "🟢"
                elif performance >= 0:
                    trend = "📊 미약 상승"
                    trend_emoji = "🟡"
                elif performance >= -2:
                    trend = "📊 횡보"
                    trend_emoji = "⚫"
                elif performance >= -5:
                    trend = "📉 하락"
                    trend_emoji = "🔴"
                else:
                    trend = "📉 큰 하락"
                    trend_emoji = "🔴🔴"
                
                anomaly_mark = " (⚠️ 이상패턴)" if is_anomaly else ""
                movement_text = f"   • {period}일 후: {trend_emoji} {performance:+.1f}% ({trend}){anomaly_mark}"
                
                print(movement_text)
                report_content.append(movement_text)
                price_movements.append((period, performance, trend, is_anomaly))
            
            # 종합 평가
            anomaly_rate = (anomaly_count / len(latest_data) * 100) if len(latest_data) > 0 else 0
            
            if anomaly_rate >= 80:
                risk_assessment = "🔥🔥🔥 매우 위험"
                risk_desc = "어닝 서프라이즈에도 불구하고 주가가 거의 반응하지 않음"
            elif anomaly_rate >= 60:
                risk_assessment = "🔥🔥 위험"
                risk_desc = "어닝 서프라이즈 대비 주가 반응이 부족함"
            elif anomaly_rate >= 40:
                risk_assessment = "🔥 주의"
                risk_desc = "어닝 서프라이즈 효과가 제한적임"
            elif anomaly_rate >= 20:
                risk_assessment = "⚠️ 보통"
                risk_desc = "어닝 서프라이즈가 어느 정도 주가에 반영됨"
            else:
                risk_assessment = "✅ 양호"
                risk_desc = "어닝 서프라이즈가 주가에 잘 반영됨"
            
            print(f"🎯 종합 평가: {risk_assessment}")
            print(f"   → {risk_desc}")
            print(f"   → 이상 패턴 비율: {anomaly_rate:.0f}% ({anomaly_count}/{len(latest_data)})")
            print()
            print("-" * 50)
            print()
            
            report_content.append(f"🎯 종합 평가: {risk_assessment}")
            report_content.append(f"   → {risk_desc}")
            report_content.append(f"   → 이상 패턴 비율: {anomaly_rate:.0f}% ({anomaly_count}/{len(latest_data)})")
            report_content.append("")
            report_content.append("-" * 50)
            report_content.append("")
    
    # 파일로 저장
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_filename = f"data/processed/sector_earnings_readable_report_{timestamp}.txt"
    
    with open(report_filename, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report_content))
    
    print(f"💾 읽기 쉬운 보고서가 저장되었습니다: {report_filename}")
    print("📋 이 보고서는 텍스트 파일로 저장되어 쉽게 읽을 수 있습니다.")

if __name__ == "__main__":
    generate_readable_report()