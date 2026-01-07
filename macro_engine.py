import pandas as pd
from fredapi import Fred
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import webbrowser
import os

# --- CONFIGURAÇÃO ---
# (A tua chave já está a funcionar, mantém-na aqui)
FRED_KEY = '190f11b342c366647c1cb2b2de02c74d'
fred = Fred(api_key=FRED_KEY)

def get_macro_data():
    print("--- 1. A EXTRAIR DADOS MACRO ECONÓMICOS ---")
    
    # 1. CPI (Inflação) - Consumer Price Index for All Urban Consumers
    # 2. UNRATE (Desemprego) - Unemployment Rate
    # 3. INDPRO (Produção Industrial) - Proxy de Crescimento
    
    print("A descarregar CPI, Desemprego e Produção Industrial...")
    cpi = fred.get_series('CPIAUCSL')
    unemployment = fred.get_series('UNRATE')
    ind_prod = fred.get_series('INDPRO')

    # Criar um DataFrame (Tabela Mestra)
    df = pd.DataFrame({
        'CPI': cpi,
        'Desemprego': unemployment,
        'Producao_Industrial': ind_prod
    })

    # --- TRANSFORMAÇÃO DE DADOS (A Lógica Hedge Fund) ---
    # Não queremos o numero absoluto, queremos a mudança (Rate of Change)
    
    # Inflação YoY (Year over Year) %
    df['Inflacao_YoY'] = df['CPI'].pct_change(12) * 100
    
    # Produção Industrial YoY % (Crescimento)
    df['Crescimento_YoY'] = df['Producao_Industrial'].pct_change(12) * 100
    
    # Filtrar dados desde 2000 até hoje para ser mais legível
    df = df.loc['2000-01-01':]
    
    return df.dropna()

def analyze_regime(df):
    print("--- 2. A ANALISAR O REGIME ECONÓMICO ATUAL ---")
    
    current = df.iloc[-1]
    prev_month = df.iloc[-2]
    
    # Dados atuais
    inf_atual = current['Inflacao_YoY']
    cresc_atual = current['Crescimento_YoY']
    
    # Tendência (Delta)
    inf_delta = inf_atual - prev_month['Inflacao_YoY']
    cresc_delta = cresc_atual - prev_month['Crescimento_YoY']

    print(f"DATA: {current.name.strftime('%Y-%m-%d')}")
    print(f"Inflação YoY: {inf_atual:.2f}% (Mudança: {inf_delta:.2f})")
    print(f"Crescimento Ind.: {cresc_atual:.2f}% (Mudança: {cresc_delta:.2f})")

    # MATRIZ DE DECISÃO SIMPLIFICADA (Dalio / Bridgewater Style)
    regime = ""
    acao = ""
    
    if cresc_atual > 0 and inf_delta > 0:
        regime = "REFLAÇÃO (Crescimento UP, Inflação UP)"
        acao = "LONG: Commodities, Ações (Value), Ouro. SHORT: Bonds."
    elif cresc_atual > 0 and inf_delta < 0:
        regime = "GOLDILOCKS / RECUPERAÇÃO (Crescimento UP, Inflação DOWN)"
        acao = "LONG: Ações (Growth/Tech), Crédito Corp. SHORT: Cash."
    elif cresc_atual < 0 and inf_delta > 0:
        regime = "ESTAGFLAÇÃO (Crescimento DOWN, Inflação UP)"
        acao = "LONG: Cash, Ouro, Petróleo. SHORT: Ações, Bonds."
    else:
        regime = "DEFLAÇÃO / RECESSÃO (Crescimento DOWN, Inflação DOWN)"
        acao = "LONG: Treasury Bonds (TLT), Dólar. SHORT: Ações, Commodities."

    print(f"\n>>> REGIME DETETADO: {regime}")
    print(f">>> ALOCAÇÃO SUGERIDA: {acao}")
    
    return df, regime, acao

def plot_dashboard(df, regime):
    print("--- 3. A GERAR GRÁFICO INTERATIVO ---")
    
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # Linha 1: Crescimento (Produção Industrial)
    fig.add_trace(
        go.Scatter(x=df.index, y=df['Crescimento_YoY'], name="Crescimento Económico (IndPro)", line=dict(color='green', width=2)),
        secondary_y=False,
    )

    # Linha 2: Inflação
    fig.add_trace(
        go.Scatter(x=df.index, y=df['Inflacao_YoY'], name="Inflação (CPI)", line=dict(color='red', width=2, dash='dot')),
        secondary_y=True,
    )

    fig.update_layout(
        title=f'<b>RADAR MACRO ECONÓMICO</b><br>Regime Atual: {regime}',
        template='plotly_dark',
        hovermode='x unified'
    )
    
    # Eixos
    fig.update_yaxes(title_text="Crescimento %", secondary_y=False)
    fig.update_yaxes(title_text="Inflação %", secondary_y=True)

    # Guardar e abrir
    file_path = "macro_report.html"
    fig.write_html(file_path)
    print(f"Relatório gerado em: {file_path}")
    webbrowser.open('file://' + os.path.realpath(file_path))

if __name__ == "__main__":
    data = get_macro_data()
    data, regime_atual, sugestao = analyze_regime(data)
    plot_dashboard(data, regime_atual)