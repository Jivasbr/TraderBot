
BOT M5 - PULLBACK + REJEIÇÃO + TENDÊNCIA A FAVOR (Quotex)

Arquivos:
- config.json          -> Configurações gerais (email, senha, payout mínimo, stop gain/loss, etc.)
- indicator_logic.py   -> Lógica de análise técnica (SMA20/50, resistência, pullback + rejeição)
- quotex_client.py     -> Wrapper simples da API pyquotex
- bot_m5.py            -> Script principal do bot

Requisitos:
- Python 3.10+
- Biblioteca pyquotex instalada e configurada
    pip install pyquotex

Como usar:

1) Edite o arquivo config.json e coloque:
   - email        -> seu email da Quotex
   - password     -> sua senha da Quotex
   - account_mode -> "PRACTICE" (recomendado) ou "REAL"
   - ajuste também trade_amount, stop_loss, stop_gain, min_payout_percent se desejar.

2) Execute o bot:

    python bot_m5.py

O bot irá:
- Conectar na Quotex.
- Buscar ativos com payout (Lucro 1 min) >= min_payout_percent.
- Para cada ativo, em M5:
    - Confirmar tendência de baixa (SMA20 < SMA50, ambas caindo).
    - Detectar resistência com base em toques anteriores.
    - Identificar padrão de PULLBACK + REJEIÇÃO:
        * vela verde
        * máxima encostando ou passando ligeiramente a resistência
        * fechamento abaixo da resistência
- Ao encontrar o padrão:
    - Abrir operação de VENDA (PUT) com expiração de 5 minutos.
    - Aguardar o resultado (WIN/LOSS).
    - Atualizar o lucro acumulado.
    - Respeitar Stop Loss e Stop Gain configurados.
