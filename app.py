import streamlit as st
import pandas as pd
import yfinance as yf
from fredapi import Fred
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests  # <--- NOVA BIBLIOTECA NECESSÁRIA

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Hedge Fund Dashboard Pro", layout="wide", page_icon="📈")

# Estilo CSS
st.markdown("""
<style>
    .metric-card {background-color: #1E1E1E; padding: 20px; border-radius: 10px; border: 1px solid #333;}
    .stButton>button {width: 100%; font-weight: bold;}
    .stProgress > div > div > div > div { background-color: #4CAF50; }
</style>
""", unsafe_allow_html=True)

# --- FUNÇÕES DE DADOS (CACHED) ---

@st.cache_data
def get_macro_data(api_key):
    """Puxa dados da FRED (Inflação, Desemprego, Produção)"""
    if not api_key: return pd.DataFrame()
    fred = Fred(api_key=api_key)
    try:
        cpi = fred.get_series('CPIAUCSL')
        unrate = fred.get_series('UNRATE')
        indpro = fred.get_series('INDPRO')
        
        df = pd.DataFrame({'CPI': cpi, 'Desemprego': unrate, 'IndPro': indpro})
        df['Inflacao_YoY'] = df['CPI'].pct_change(12) * 100
        df['Crescimento_YoY'] = df['IndPro'].pct_change(12) * 100
        return df.dropna().tail(120)
    except Exception as e:
        st.error(f"Erro na FRED API: {e}")
        return pd.DataFrame()

@st.cache_data
def get_sector_ranking():
    """Calcula a força relativa dos setores do S&P 500"""
    sectors = {
        'XLK': 'Tecnologia', 'XLF': 'Financeiro', 'XLV': 'Saúde',
        'XLE': 'Energia', 'XLY': 'Consumo Discr.', 'XLP': 'Consumo Básico',
        'XLI': 'Industrial', 'XLC': 'Comunicações', 'XLB': 'Materiais',
        'XLU': 'Utilities', 'XLRE': 'Imobiliário', 'SPY': 'S&P 500'
    }
    tickers = list(sectors.keys())
    try:
        data = yf.download(tickers, period="1y", progress=False, auto_adjust=True)['Close']
    except:
        data = yf.download(tickers, period="1y", progress=False)['Adj Close']
        
    ranking = []
    spy = data['SPY']
    
    for ticker, name in sectors.items():
        if ticker == 'SPY': continue
        rs = data[ticker] / spy
        mom = ((rs.iloc[-1] / rs.iloc[-60]) - 1) * 100
        sma200 = data[ticker].rolling(200).mean().iloc[-1]
        trend = "BULL" if data[ticker].iloc[-1] > sma200 else "BEAR"
        
        ranking.append({'Ticker': ticker, 'Setor': name, 'Momentum RS (3M)': mom, 'Trend': trend})
        
    return pd.DataFrame(ranking).sort_values('Momentum RS (3M)', ascending=False)

@st.cache_data
def get_sp500_components():
    """Vai à Wikipedia buscar a lista com Identidade falsa (User-Agent)"""
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
    try:
        # CORREÇÃO: Fingir que somos um browser normal
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, headers=headers)
        
        # Ler a tabela diretamente do HTML descarregado
        df = pd.read_html(response.text)[0]
        return df
    except Exception as e:
        st.error(f"Erro ao ler Wikipedia: {e}")
        return pd.DataFrame()

# --- SIDEBAR ---
st.sidebar.title("🎮 Centro de Controlo")
st.sidebar.markdown("---")
fred_key = st.sidebar.text_input("FRED API Key", value="190f11b342c366647c1cb2b2de02c74d", type="password")
capital = st.sidebar.number_input("Capital Total ($)", value=100000, step=1000)
risk_pct = st.sidebar.slider("Risco por Trade (%)", 0.5, 5.0, 1.0)

# --- DASHBOARD ---
st.title("🏛️ Global Macro Hedge Fund System")

tab1, tab2, tab3, tab4 = st.tabs(["1. Macro Radar", "2. Setores", "3. Dynamic Screener", "4. Execution"])

# === TAB 1: MACRO ===
with tab1:
    st.header("O Clima Económico")
    if fred_key:
        df_macro = get_macro_data(fred_key)
        if not df_macro.empty:
            last = df_macro.iloc[-1]
            prev = df_macro.iloc[-2]
            delta_inf = last['Inflacao_YoY'] - prev['Inflacao_YoY']
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Inflação (CPI)", f"{last['Inflacao_YoY']:.2f}%", f"{delta_inf:.2f}")
            c2.metric("Crescimento Ind.", f"{last['Crescimento_YoY']:.2f}%", f"{last['Crescimento_YoY'] - prev['Crescimento_YoY']:.2f}")
            
            regime, color = "INDEFINIDO", "gray"
            if last['Crescimento_YoY'] > 0 and delta_inf > 0:
                regime, color = "REFLAÇÃO", "orange"
            elif last['Crescimento_YoY'] > 0 and delta_inf < 0:
                regime, color = "GOLDILOCKS (Bull)", "green"
            elif last['Crescimento_YoY'] < 0 and delta_inf > 0:
                regime, color = "ESTAGFLAÇÃO (Bear)", "red"
            else:
                regime, color = "DEFLAÇÃO", "blue"
                
            c3.markdown(f"<div style='background-color:{color}; padding:15px; border-radius:5px; text-align:center; color:white'><b>{regime}</b></div>", unsafe_allow_html=True)
            
            fig = make_subplots(specs=[[{"secondary_y": True}]])
            fig.add_trace(go.Scatter(x=df_macro.index, y=df_macro['Crescimento_YoY'], name="Crescimento", line=dict(color='green')), secondary_y=False)
            fig.add_trace(go.Scatter(x=df_macro.index, y=df_macro['Inflacao_YoY'], name="Inflação", line=dict(color='red', dash='dot')), secondary_y=True)
            st.plotly_chart(fig, use_container_width=True)

# === TAB 2: SETORES ===
with tab2:
    st.header("Rotação Setorial (Momentum)")
    if st.button("🔄 Atualizar Ranking Setorial"):
        with st.spinner("A calcular força relativa..."):
            df_sector = get_sector_ranking()
            
            def color_trend(val):
                return f'background-color: {"#2E8B57" if val == "BULL" else "#8B0000"}; color: white'

            st.dataframe(df_sector.style.applymap(color_trend, subset=['Trend']), use_container_width=True)
            st.success(f"🏆 Líder Atual: **{df_sector.iloc[0]['Setor']}**")

# === TAB 3: DYNAMIC SCREENER ===
with tab3:
    st.header("Seleção de Ações (Filtro Dinâmico)")
    st.markdown("Este motor vai buscar **todas** as ações do setor escolhido e pontua-as.")
    
    sector_map_wiki = {
        'Tecnologia (XLK)': 'Information Technology',
        'Saúde (XLV)': 'Health Care',
        'Energia (XLE)': 'Energy',
        'Financeiro (XLF)': 'Financials',
        'Industrial (XLI)': 'Industrials',
        'Consumo Disc. (XLY)': 'Consumer Discretionary',
        'Consumo Básico (XLP)': 'Consumer Staples',
        'Utilities (XLU)': 'Utilities',
        'Materiais (XLB)': 'Materials',
        'Real Estate (XLRE)': 'Real Estate',
        'Comunicações (XLC)': 'Communication Services'
    }
    
    col_sel, col_btn = st.columns([3, 1])
    with col_sel:
        selected_sector_label = st.selectbox("Escolha o Setor para Varrer:", list(sector_map_wiki.keys()))
    
    wiki_sector_name = sector_map_wiki[selected_sector_label]
    
    # Checkbox para limitar a pesquisa
    limit_search = st.checkbox("Modo Rápido (Analisa apenas as Top 25 empresas)", value=True)
    
    if st.button(f"🔍 Analisar {wiki_sector_name}"):
        df_sp500 = get_sp500_components()
        
        if not df_sp500.empty:
            sector_stocks = df_sp500[df_sp500['GICS Sector'] == wiki_sector_name]
            tickers = sector_stocks['Symbol'].tolist()
            
            if limit_search:
                tickers = tickers[:25] 
            
            st.info(f"A iniciar análise fundamental de {len(tickers)} empresas... Aguarde.")
            
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            analyzed_data = []
            
            for i, ticker in enumerate(tickers):
                ticker_yahoo = ticker.replace('.', '-')
                status_text.text(f"A ler balanço: {ticker_yahoo}...")
                
                try:
                    stock = yf.Ticker(ticker_yahoo)
                    info = stock.info
                    
                    score = 0
                    roe = info.get('returnOnEquity', 0)
                    if roe and roe > 0.20: score += 30
                    elif roe and roe > 0.10: score += 15
                    
                    peg = info.get('pegRatio', 0)
                    if peg and 0 < peg < 1.5: score += 30
                    elif peg and 0 < peg < 2.5: score += 15
                    
                    margin = info.get('profitMargins', 0)
                    if margin and margin > 0.15: score += 20
                    
                    price = info.get('currentPrice', 0)
                    if not price: price = info.get('regularMarketPreviousClose', 0)
                    
                    sma200 = info.get('twoHundredDayAverage', price)
                    trend = "NEUTRO"
                    if price > sma200: 
                        score += 20
                        trend = "BULL"
                    else:
                        trend = "BEAR"
                        
                    analyzed_data.append({
                        'Ticker': ticker_yahoo,
                        'Nome': info.get('shortName', ticker),
                        'Score': score,
                        'Preço ($)': price,
                        'ROE (%)': round(roe*100, 1) if roe else 0,
                        'PEG Ratio': peg,
                        'Trend': trend
                    })
                except Exception as e:
                    pass
                
                progress_bar.progress((i + 1) / len(tickers))
                
            status_text.empty()
            
            if analyzed_data:
                df_final = pd.DataFrame(analyzed_data).sort_values('Score', ascending=False)
                st.success(f"Análise concluída! Vencedora: {df_final.iloc[0]['Ticker']}")
                st.dataframe(df_final, use_container_width=True)
            else:
                st.warning("Não foi possível obter dados suficientes.")
        else:
             st.error("Falha ao obter lista do S&P 500.")

# === TAB 4: CALCULADORA ===
with tab4:
    st.header("📝 Gestão de Risco")
    
    col_a, col_b = st.columns(2)
    with col_a:
        ticker_input = st.text_input("Ticker da Ação", "NVDA").upper()
    with col_b:
        stop_atr_mult = st.number_input("Distância Stop (x ATR)", 1.5, 3.0, 2.0)
        
    if st.button("🧮 Calcular Tamanho da Posição"):
        try:
            data = yf.download(ticker_input, period="3mo", progress=False, auto_adjust=True)
            if data.empty:
                st.error("Ticker inválido.")
            else:
                current_price = float(data['Close'].iloc[-1].item())
                high_low = data['High'] - data['Low']
                atr = high_low.rolling(14).mean().iloc[-1].item()
                stop_dist = atr * stop_atr_mult
                stop_price = current_price - stop_dist
                risk_amount = capital * (risk_pct / 100)
                shares = risk_amount / stop_dist
                position_size = shares * current_price
                
                st.divider()
                c1, c2, c3 = st.columns(3)
                c1.metric("Preço Entrada", f"${current_price:.2f}")
                c2.metric("Stop Loss", f"${stop_price:.2f}", f"-{stop_dist:.2f}")
                c3.metric("Quantidade", f"{int(shares)} ações")
                st.warning(f"💰 Investimento Total: ${position_size:.2f} | Risco Real de Perda: ${risk_amount:.2f}")
                
        except Exception as e:
            st.error(f"Erro no cálculo: {e}")