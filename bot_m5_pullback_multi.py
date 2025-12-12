import asyncio
from collections import Counter

from pyquotex.stable_api import Quotex


# =========================================
#   CONFIGURAÇÕES INICIAIS DO BOT
# =========================================

def get_user_config():
    print("=== CONFIGURAÇÃO DO BOT M5 PULLBACK + REJEIÇÃO ===")
    amount = float(input("Valor de entrada (ex: 5): ").strip())
    stop_loss = float(input("Stop Loss (máx. de perda, ex: 50): ").strip())
    stop_gain = float(input("Stop Gain (meta de lucro, ex: 100): ").strip())
    min_payout = float(input("Payout mínimo (Lucro +1 min, ex: 65): ").strip())

    print("\nIniciando com:")
    print(f"- Entrada: {amount}")
    print(f"- Stop Loss: {stop_loss}")
    print(f"- Stop Gain: {stop_gain}")
    print(f"- Payout mínimo (Lucro +1 min): {min_payout}%")
    print("=================================================\n")

    return amount, stop_loss, stop_gain, min_payout


# =========================================
#   FUNÇÕES DE ANÁLISE TÉCNICA
# =========================================

def sma(candles, length, key="close"):
    if len(candles) < length:
        return None
    vals = [c[key] for c in candles[-length:]]
    return sum(vals) / len(vals)


def is_downtrend(candles):
    """SMA20 < SMA50 e ambas caindo."""
    if len(candles) < 60:
        return False

    sma20_now = sma(candles, 20)
    sma50_now = sma(candles, 50)
    sma20_prev = sma(candles[:-1], 20)
    sma50_prev = sma(candles[:-1], 50)

    if None in (sma20_now, sma50_now, sma20_prev, sma50_prev):
        return False

    return (
        sma20_now < sma50_now
        and sma20_now < sma20_prev
        and sma50_now < sma50_prev
    )


def find_resistance_level(candles, lookback=40, precision=4):
    """Resistência por máximas repetidas."""
    if len(candles) < lookback:
        return None

    highs = [
        round(c["high"], precision)
        for c in candles[-lookback:]
    ]

    counts = Counter(highs)
    level, touches = max(counts.items(), key=lambda kv: kv[1])

    return float(level) if touches >= 2 else None


def is_pullback_rejection_short(candles, resistance, tolerance_factor=0.0007):
    """Vela verde toca resistência e fecha abaixo."""
    if not candles or resistance is None:
        return False

    last = candles[-1]
    open_, close, high = last["open"], last["close"], last["high"]

    if close <= open_:
        return False

    tolerance = resistance * tolerance_factor

    touched = abs(high - resistance) <= tolerance or high >= resistance
    closed_below = close < resistance

    return touched and closed_below


async def fetch_candles(client, asset_code, period=300, offset=80):
    """Candles M5."""
    candles = await client.get_candles(
        asset=asset_code,
        end_from_time=None,
        offset=offset,
        period=period,
        progressive=False
    )
    return candles or []


# =========================================
#   FILTRO DE ATIVOS (USANDO LUCRO +1 MIN)
# =========================================

def normalize_payout(p):
    if p is None:
        return None
    return round(p * 100, 2) if p <= 1 else float(p)


def get_tradeable_assets(client, min_payout_percent):
    """Usa Lucro +1min = profit['60']."""
    payment = client.get_payment()
    codes = client.get_all_asset_name()

    valid = []

    for code, display_name in codes:
        data = payment.get(display_name)
        if not data or not data.get("open"):
            continue

        payout_raw = data.get("profit", {}).get("60")
        payout = normalize_payout(payout_raw)

        if payout and payout >= min_payout_percent:
            valid.append((code, display_name, payout))

    return valid


# =========================================
#   LÓGICA PRINCIPAL DO BOT
# =========================================

async def bot_loop():
    amount, stop_loss, stop_gain, min_payout = get_user_config()

    # Escolher conta
    print("=== SELECIONE O TIPO DE CONTA ===")
    print("[1] Conta DEMO")
    print("[2] Conta REAL")
    mode = input("Opção: ").strip()

    account_mode = "REAL" if mode == "2" else "PRACTICE"

    email = input("Email da Quotex: ").strip()
    password = input("Senha da Quotex: ").strip()

    client = Quotex(email=email, password=password, lang="pt")

    print("\nConectando à Quotex...")
    ok, reason = await client.connect()
    if not ok:
        print("Erro ao conectar:", reason)
        return

    client.set_account_mode(account_mode)
    print(f"Conectado. Conta definida: {account_mode}\n")

    await client.get_instruments()

    # Obter saldo
    try:
        profile = await client.get_profile()
        balance = getattr(profile, "balance", None)
    except:
        balance = None

    print(f"Saldo detectado: {balance}\n")

    total_profit = 0.0
    in_operation = False
    current_op = None

    print("Iniciando monitoramento M5...\n")

    # =========================================
    #       LOOP PRINCIPAL
    # =========================================

    try:
        while True:
            # CHECK STOP
            if total_profit <= -stop_loss:
                print(f"STOP LOSS atingido! Total: {total_profit}")
                break

            if total_profit >= stop_gain:
                print(f"STOP GAIN atingido! Total: {total_profit}")
                break

            # AGUARDAR RESULTADO SE TIVER OPERAÇÃO ABERTA
            if in_operation and current_op:
                print(f"Aguardando resultado de {current_op['asset_display']}...")

                win = await client.check_win(current_op["id"])
                profit = client.get_profit()
                total_profit += profit

                print(f"Resultado: {'WIN' if win else 'LOSS'} | {profit}")
                print(f"Total acumulado: {total_profit}\n")

                in_operation = False
                current_op = None
                continue

            # COLETAR ATIVOS
            ativos = get_tradeable_assets(client, min_payout)
            if not ativos:
                print("Sem ativos com payout adequado...")
                await asyncio.sleep(10)
                continue

            print("ATIVOS COM LUCRO +1 MIN >= mínimo:")
            print(", ".join([a[0] for a in ativos]))

            sinal = False

            # ANALISAR ATIVOS
            for code, display, payout in ativos:
                print(f"\nAnalisando {display} ({code}) | Payout {payout}%")

                candles = await fetch_candles(client, code, period=300)
                if len(candles) < 60:
                    print("Poucos candles.")
                    continue

                if not is_downtrend(candles):
                    print("Sem tendência de baixa.")
                    continue

                res = find_resistance_level(candles)
                print("Resistência:", res)

                if not res:
                    continue

                if not is_pullback_rejection_short(candles, res):
                    continue

                # SINAL CONFIRMADO
                print(f"\n🚨 ENCONTRADO SINAL EM {display} — ENTRANDO!")

                status, order = await client.buy(
                    amount=amount,
                    asset=code,
                    direction="put",
                    duration=5,
                    time_mode="duration"
                )

                print("RETORNO BUY:", status, order)

                if not status:
                    print("Falha ao enviar ordem!")
                    continue

                op_id = order.get("id")
                if not op_id:
                    print("API não retornou ID real da operação!")
                    continue

                # MARCAR OPERAÇÃO ATIVA
                in_operation = True
                current_op = {
                    "id": op_id,
                    "asset_code": code,
                    "asset_display": display,
                    "direction": "put",
                    "payout": payout
                }

                print(f"✔ ORDEM ENVIADA COM SUCESSO → ID {op_id}\n")

                sinal = True
                break

            if not sinal:
                print("\nNenhum sinal válido. Aguardando próxima verificação...")
                await asyncio.sleep(15)

    except KeyboardInterrupt:
        print("\nBot interrompido.")

    finally:
        client.close()
        print("Conexão encerrada.")


# =========================================

if __name__ == "__main__":
    asyncio.run(bot_loop())
