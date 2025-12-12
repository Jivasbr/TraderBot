from pyquotex.stable_api import Quotex
import asyncio

async def main():
    email = "leandrobrito038@gmail.com"
    password = "Jl050920"

    client = Quotex(email=email, password=password, lang="pt")
    ok, reason = await client.connect()

    if not ok:
        print("Erro ao conectar:", reason)
        return

    client.set_account_mode("PRACTICE")
    await client.get_instruments()

    payment = client.get_payment()

    print("\n=== RAW PAYMENT DATA ===\n")
    for k, v in payment.items():
        print(k, "=>", v)
        break  # só mostrar um para inspecionar

asyncio.run(main())
