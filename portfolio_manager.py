import yfinance as yf
import pandas as pd
import numpy as np

def calculate_atr(data, period=14):
    # Cálculo manual do ATR (Average True Range) para medir volatilidade
    high_low = data['High'] - data['Low']
    high_close = np.abs(data['High'] - data['Close'].shift())
    low_close = np.abs(data['Low'] - data['Close'].shift())
    
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    
    atr = true_range.rolling(period).mean()
    return atr

def generate_trade_ticket():
    print("--- GESTOR DE RISCO & TAMANHO DE POSIÇÃO ---")
    
    # 1. Inputs do Utilizador (Configura aqui a tua banca real)
    capital_total = 100000.00   # Exemplo: 100k
    risco_por_trade = 0.01      # Arriscar 1% da conta por trade (Regra de Ouro)
    stop_loss_atr = 2.0         # Stop Loss a 2x a volatilidade (espaço para respirar)
    
    # Pergunta qual a ação vencedora do passo anterior
    ticker = input("\n> Qual o Ticker da ação que queres comprar? (Ex: UNH): ").upper()
    
    print(f"\nA calcular volatilidade para {ticker}...")
    
    # 2. Obter Dados
    try:
        data = yf.download(ticker, period="6mo", progress=False)
        if data.empty:
            print("Erro: Ticker não encontrado.")
            return

        # Limpar MultiIndex se existir (correção para versões novas do yfinance)
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        # 3. Calcular Volatilidade (ATR)
        data['ATR'] = calculate_atr(data)
        
        current_price = data['Close'].iloc[-1]
        current_atr = data['ATR'].iloc[-1]
        
        # 4. Matemática da Posição (Risk Parity Simplificado)
        # Quanto dinheiro posso perder?
        risco_monetario = capital_total * risco_por_trade  # Ex: 100k * 1% = 1000€
        
        # Onde fica o meu Stop Loss?
        distancia_stop = current_atr * stop_loss_atr
        preco_stop_loss = current_price - distancia_stop
        
        # Quantas ações posso comprar?
        # Fórmula: Risco em $ / Distancia do Stop por ação
        qtd_acoes = risco_monetario / distancia_stop
        
        # Tamanho total da posição em Dólares
        tamanho_posicao = qtd_acoes * current_price
        
        # 5. O TICKET FINAL (Output)
        print("\n" + "="*50)
        print(f"ORDEM DE COMPRA PROFISSIONAL: {ticker}")
        print("="*50)
        print(f"1. Preço Atual:      ${current_price:.2f}")
        print(f"2. Volatilidade (ATR): {current_atr:.2f} (O preço mexe ~${current_atr:.2f}/dia)")
        print("-" * 50)
        print(f"3. STOP LOSS:        ${preco_stop_loss:.2f}")
        print(f"   (Se o preço bater aqui, vendes automaticamente)")
        print("-" * 50)
        print(f"4. QUANTIDADE A COMPRAR: {int(qtd_acoes)} ações")
        print(f"5. VALOR TOTAL INVESTIDO: ${tamanho_posicao:.2f}")
        print("="*50)
        
        perc_carteira = (tamanho_posicao / capital_total) * 100
        print(f"Nota: Esta posição representa {perc_carteira:.1f}% do teu portfólio total.")
        
        if perc_carteira > 25:
            print("AVISO: Posição muito grande (>25%). Considera reduzir o risco.")

    except Exception as e:
        print(f"Ocorreu um erro: {e}")

if __name__ == "__main__":
    generate_trade_ticket()