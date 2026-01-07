import yfinance as yf
import pandas as pd
from datetime import datetime

def get_sector_data():
    print("--- 1. A LIGAR AO MERCADO (Yahoo Finance) ---")
    
    # Dicionário dos ETFs Setoriais do S&P 500
    sectors = {
        'XLK': 'Tecnologia',
        'XLF': 'Financeiro',
        'XLV': 'Saúde',
        'XLE': 'Energia',
        'XLY': 'Consumo Discricionário',
        'XLP': 'Consumo Básico',
        'XLI': 'Industrial',
        'XLC': 'Comunicações',
        'XLB': 'Materiais',
        'XLU': 'Utilities',
        'XLRE': 'Imobiliário',
        'SPY': 'S&P 500 (Benchmark)'
    }
    
    tickers = list(sectors.keys())
    
    # CORREÇÃO AQUI: auto_adjust=True e usamos 'Close'
    print(f"A descarregar dados de {len(tickers)} setores...")
    try:
        data = yf.download(tickers, period="2y", progress=False, auto_adjust=True)['Close']
    except KeyError:
        # Fallback caso a versão antiga do yfinance esteja instalada
        data = yf.download(tickers, period="2y", progress=False)['Adj Close']
        
    return data, sectors

def calculate_relative_strength(data, sectors):
    print("--- 2. A CALCULAR FORÇA RELATIVA (RS) ---")
    
    ranking = []
    
    # Verificar se temos dados suficientes
    if data.empty:
        print("ERRO: Não foram descarregados dados.")
        return pd.DataFrame()

    spy = data['SPY']
    
    for ticker, name in sectors.items():
        if ticker == 'SPY': continue
        
        # Fórmula de Força Relativa: Preço do Setor / Preço do SPY
        try:
            rs_series = data[ticker] / spy
            
            # Calcular Momentum (Performance da RS nos últimos 3 meses)
            rs_current = rs_series.iloc[-1]
            rs_3m_ago = rs_series.iloc[-60] # aprox 60 dias de trading
            
            momentum_score = ((rs_current / rs_3m_ago) - 1) * 100
            
            # Tendência: O preço está acima da média móvel de 200 dias?
            price_current = data[ticker].iloc[-1]
            sma_200 = data[ticker].rolling(window=200).mean().iloc[-1]
            trend = "ALTISTA" if price_current > sma_200 else "BAIXISTA"
            
            ranking.append({
                'Ticker': ticker,
                'Setor': name,
                'RS_Momentum_3M (%)': round(momentum_score, 2),
                'Tendencia_LongoPrazo': trend,
                'Preco_Atual': round(price_current, 2)
            })
        except Exception as e:
            print(f"Aviso: Não foi possível calcular para {ticker}. Erro: {e}")
            continue
    
    # Criar tabela e ordenar pelos mais fortes
    df_rank = pd.DataFrame(ranking)
    if not df_rank.empty:
        df_rank = df_rank.sort_values(by='RS_Momentum_3M (%)', ascending=False)
    
    return df_rank

def display_results(df):
    if df.empty:
        print("Sem dados para mostrar.")
        return

    print("\n" + "="*60)
    print(f"RANKING DE SETORES (Top Down Strategy) - {datetime.now().strftime('%d/%m/%Y')}")
    print("="*60)
    print("Interpretação: Quem tem Momentum > 0 está a bater o S&P 500.")
    print("-" * 60)
    
    # Formatar para imprimir bonito no terminal
    print(df[['Ticker', 'Setor', 'RS_Momentum_3M (%)', 'Tendencia_LongoPrazo']].to_string(index=False))
    
    print("="*60)
    
    # Identificar o Vencedor
    top_sector = df.iloc[0]
    print(f"\n>>> SETOR MAIS FORTE HOJE: {top_sector['Setor']} ({top_sector['Ticker']})")
    print(f">>> ESTRATÉGIA: Procurar ações dentro de {top_sector['Ticker']}.")

if __name__ == "__main__":
    market_data, sector_map = get_sector_data()
    ranking_df = calculate_relative_strength(market_data, sector_map)
    display_results(ranking_df)