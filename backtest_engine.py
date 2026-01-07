import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import numpy as np

def run_backtest():
    print("--- ⏳ A INICIAR MÁQUINA DO TEMPO (BACKTEST) ---")
    
    # 1. Definir o Universo de Investimento (Os 11 Setores + Benchmark)
    sector_map = {
        'XLK': 'Tecnologia', 'XLF': 'Financeiro', 'XLV': 'Saúde',
        'XLE': 'Energia', 'XLY': 'Consumo Discr.', 'XLP': 'Consumo Básico',
        'XLI': 'Industrial', 'XLC': 'Comunicações', 'XLB': 'Materiais',
        'XLU': 'Utilities', 'XLRE': 'Imobiliário'
    }
    tickers = list(sector_map.keys()) + ['SPY']
    
    print("1. A descarregar 5 anos de dados históricos mensais...")
    # interval="1mo" dá-nos o preço de fecho de cada mês
    try:
        data = yf.download(tickers, period="5y", interval="1mo", progress=False, auto_adjust=True)['Close']
    except:
        data = yf.download(tickers, period="5y", interval="1mo", progress=False)['Adj Close']

    # Limpar dados (remover linhas vazias)
    data = data.dropna()

    # 2. Configuração Inicial
    capital_inicial = 10000.00
    capital_estrategia = capital_inicial
    capital_benchmark = capital_inicial
    
    historico_estrategia = [capital_inicial]
    historico_benchmark = [capital_inicial]
    datas = [data.index[3]] # Começamos no mês 3 (para ter dados de momentum)
    
    trade_log = [] # Para guardar o registo das trocas

    print("2. A simular mês a mês...")
    
    # 3. O Loop de Simulação
    # Começamos no índice 3 porque precisamos de 3 meses para calcular o Momentum inicial
    for i in range(3, len(data)-1):
        
        # A. Olhar para o passado (Janela de Observação)
        # Calcula o retorno dos últimos 3 meses para todos os setores (excluindo SPY)
        prices_today = data.iloc[i]
        prices_3m_ago = data.iloc[i-3]
        
        momentum = (prices_today / prices_3m_ago) - 1
        momentum = momentum.drop('SPY') # Não queremos comprar o SPY, só setores
        
        # B. Escolher o Vencedor
        best_ticker = momentum.idxmax()
        best_sector_name = sector_map[best_ticker]
        
        # C. Calcular o resultado no mês seguinte (Segurar o vencedor)
        price_buy = data[best_ticker].iloc[i]
        price_sell = data[best_ticker].iloc[i+1]
        
        monthly_return = (price_sell / price_buy) - 1
        
        # Atualizar a nossa conta
        capital_estrategia = capital_estrategia * (1 + monthly_return)
        historico_estrategia.append(capital_estrategia)
        
        # D. Calcular o Benchmark (SPY) para comparação
        spy_buy = data['SPY'].iloc[i]
        spy_sell = data['SPY'].iloc[i+1]
        spy_return = (spy_sell / spy_buy) - 1
        capital_benchmark = capital_benchmark * (1 + spy_return)
        historico_benchmark.append(capital_benchmark)
        
        datas.append(data.index[i+1])
        
        # Registo (Log)
        trade_log.append({
            'Data': data.index[i].date(),
            'Comprei': best_sector_name,
            'Retorno Mês': f"{monthly_return*100:.2f}%",
            'Capital': f"{capital_estrategia:.0f}€"
        })

    # 4. Cálculo de Estatísticas Finais
    total_return_est = ((capital_estrategia / capital_inicial) - 1) * 100
    total_return_spy = ((capital_benchmark / capital_inicial) - 1) * 100
    
    # Calcular Drawdown (Queda máxima desde o topo)
    series_est = pd.Series(historico_estrategia)
    rolling_max = series_est.cummax()
    drawdown = (series_est - rolling_max) / rolling_max
    max_drawdown = drawdown.min() * 100

    print("\n" + "="*50)
    print(f"RELATÓRIO DE PERFORMANCE (5 ANOS)")
    print("="*50)
    print(f"Investimento Inicial:      {capital_inicial:.2f}€")
    print("-" * 50)
    print(f"Resultado FINAL Estratégia: {capital_estrategia:.2f}€ (+{total_return_est:.2f}%)")
    print(f"Resultado FINAL S&P 500:    {capital_benchmark:.2f}€ (+{total_return_spy:.2f}%)")
    print("-" * 50)
    print(f"Max Drawdown (Risco Máx):   {max_drawdown:.2f}%")
    print("="*50)

    if capital_estrategia > capital_benchmark:
        print("✅ SUCESSO: A Estratégia BATEU o Mercado!")
    else:
        print("⚠️ ALERTA: A Estratégia PERDEU para o Mercado.")

    # 5. Gerar Gráfico Visual
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=datas, y=historico_estrategia, name="Estratégia (Rotação)", line=dict(color='green', width=3)))
    fig.add_trace(go.Scatter(x=datas, y=historico_benchmark, name="S&P 500 (Buy & Hold)", line=dict(color='gray', dash='dot')))
    
    fig.update_layout(title="Backtest: Rotação Setorial vs S&P 500", yaxis_title="Capital Acumulado (€)", template="plotly_dark")
    fig.show()

if __name__ == "__main__":
    run_backtest()