import yfinance as yf
import pandas as pd
import time

def get_best_stocks_in_sector():
    print("--- 1. DEFINIR UNIVERSO DE INVESTIMENTO (Setor: SAÚDE/HEALTHCARE) ---")
    
    # Lista das Top Holdings do XLV (Healthcare Select Sector SPDR Fund)
    # Podes alterar esta lista manualmente para outros setores no futuro
    tickers = [
        'LLY',   # Eli Lilly (Pharma)
        'UNH',   # UnitedHealth (Seguros)
        'JNJ',   # Johnson & Johnson (Diversificado)
        'MRK',   # Merck (Pharma)
        'ABBV',  # AbbVie (Biotech)
        'TMO',   # Thermo Fisher (Equipamento)
        'ABT',   # Abbott Labs (Equipamento)
        'PFE',   # Pfizer (Pharma)
        'DHR',   # Danaher (Diagnóstico)
        'BMY'    # Bristol-Myers Squibb (Pharma)
    ]
    
    print(f"A analisar os fundamentais de {len(tickers)} empresas... (Isto pode demorar 30 segundos)")
    
    stock_data = []
    
    for ticker in tickers:
        try:
            print(f" > A ler balanço de: {ticker}...")
            t = yf.Ticker(ticker)
            info = t.info
            
            # Recolha de Métricas Profissionais
            current_price = info.get('currentPrice', 0)
            peg_ratio = info.get('pegRatio', 0)  # Valor (Menor é melhor, idealmente < 1.5)
            roe = info.get('returnOnEquity', 0)  # Qualidade (Maior é melhor)
            profit_margin = info.get('profitMargins', 0) # Eficiência
            beta = info.get('beta', 1) # Volatilidade
            
            # Momentum Técnico (Preço vs Média Móvel 200 dias)
            ma200 = info.get('twoHundredDayAverage', current_price)
            trend = "BULL" if current_price > ma200 else "BEAR"
            
            # SCORING MODEL (O teu Motor de Decisão)
            # Vamos dar pontos baseados na qualidade e preço
            score = 0
            
            # 1. Qualidade (ROE alto)
            if roe > 0.20: score += 30      # Excelente
            elif roe > 0.10: score += 15    # Bom
            
            # 2. Valor (PEG Ratio baixo) - "Growth at a Reasonable Price"
            if peg_ratio > 0 and peg_ratio < 1.5: score += 30
            elif peg_ratio > 0 and peg_ratio < 2.5: score += 15
            
            # 3. Momentum (Tendência de subida)
            if trend == "BULL": score += 20
            
            # 4. Margens Sólidas
            if profit_margin > 0.15: score += 20
            
            stock_data.append({
                'Ticker': ticker,
                'Empresa': info.get('shortName', ticker),
                'Score (0-100)': score,
                'Preço': current_price,
                'PEG Ratio': peg_ratio,
                'ROE (%)': round(roe * 100, 2) if roe else 0,
                'Trend': trend
            })
            
            # Pequena pausa para o Yahoo não bloquear
            time.sleep(0.5)
            
        except Exception as e:
            print(f"   Erro ao ler {ticker}: {e}")
            continue

    # Criar DataFrame e Ordenar pelo Score
    df = pd.DataFrame(stock_data)
    df = df.sort_values(by='Score (0-100)', ascending=False)
    
    return df

def display_shortlist(df):
    print("\n" + "="*80)
    print(f"SHORTLIST FINAL - AS MELHORES AÇÕES DE SAÚDE")
    print("="*80)
    
    # Mostrar top 5
    cols = ['Ticker', 'Empresa', 'Score (0-100)', 'PEG Ratio', 'ROE (%)', 'Trend']
    print(df[cols].head(5).to_string(index=False))
    
    print("-" * 80)
    winner = df.iloc[0]
    print(f"\n>>> A VENCEDORA: {winner['Ticker']} ({winner['Empresa']})")
    print(f">>> LÓGICA: Score de {winner['Score (0-100)']}/100.")
    if winner['Trend'] == 'BEAR':
        print(">>> AVISO: A tendência é de baixa (Bear). Esperar reversão ou comprar aos poucos.")
    else:
        print(">>> SINAL: Tendência favorável (Bull). Candidata a compra.")

if __name__ == "__main__":
    df_stocks = get_best_stocks_in_sector()
    if not df_stocks.empty:
        display_shortlist(df_stocks)