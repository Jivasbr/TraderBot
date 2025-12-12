import asyncio
import time
from quotex_client import QuotexClient


# ================= TEMPO =================
def seconds_to_next_m5():
    now = time.time()
    return 300 - (now % 300)


# ================= LÓGICA =================
def tendencia_baixa(candles):
    closes = [c["close"] for c in candles[-8:]]
    return closes[-1] < closes[0]


def candle_rejeicao(c):
    corpo = abs(c["close"] - c["open"])
    pavio = c["high"] - max(c["open"], c["close"])
    return pavio > corpo * 1.5


def sinal_put(candles):
    if len(candles) < 10:
        return False
    ultima_fechada = candles[-2]
    return tendencia_baixa(candles) and candle_rejeicao(ultima_fechada)


# ================= BOT =================
async def main():
    print("\n=== BOT M5 — ENTRADA NA ABERTURA DA PRÓXIMA VELA ===\n")

    email = input("Email: ").strip()
    senha = input("Senha: ").strip()
    conta = input("1 DEMO | 2 REAL: ").strip()

    amount = float(input("Valor entrada: ").strip())
    min_payout = float(input("Payout mínimo: ").strip())
    stop_loss = float(input("Stop Loss (valor positivo): ").strip())
    stop_gain = float(input("Stop Gain: ").strip())

    modo = "PRACTICE" if conta == "1" else "REAL"

    client = QuotexClient(email, senha, modo)
    if not await client.connect():
        return

    lucro = 0.0

    print("\n🚀 Bot iniciado com sucesso")
    print(f"🔻 Stop Loss: {-stop_loss}")
    print(f"🔺 Stop Gain: {stop_gain}\n")

    while True:
        ativos = client.get_tradeable_assets(min_payout)

        for asset, name, payout in ativos:
            candles = await client.get_candles(asset)
            if not candles or not sinal_put(candles):
                continue

            wait = seconds_to_next_m5() - 0.15
            if wait <= 0:
                continue

            print(f"\n🚨 SINAL CONFIRMADO EM {name}")
            print(f"⏳ Aguardando {round(wait, 2)}s para abertura da vela")

            await asyncio.sleep(wait)

            status, info = await client.buy_put(
                asset=asset,
                amount=amount,
                duration_minutes=5
            )

            if not status:
                print("❌ Falha ao abrir ordem")
                continue

            bet_id = info.get("id")
            if not bet_id:
                print("❌ ID da operação não retornado")
                continue

            print("📥 Ordem enviada:", bet_id)

            # Aguarda fechamento da vela
            await asyncio.sleep(305)

            win, profit = await client.check_result(bet_id)
            lucro += profit

            print("✅ WIN" if win else "❌ LOSS", "| Resultado:", profit)
            print("💰 Lucro acumulado:", round(lucro, 2))

            # DEBUG DE SEGURANÇA
            print(f"[DEBUG] StopLoss={-stop_loss} | StopGain={stop_gain}")

            # ✅ STOP CORRETO
            if lucro <= -stop_loss:
                print("🛑 STOP LOSS ATINGIDO")
                await client.close()
                return

            if lucro >= stop_gain:
                print("🛑 STOP GAIN ATINGIDO")
                await client.close()
                return

            # Sai do loop de ativos após uma operação
            break

        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
