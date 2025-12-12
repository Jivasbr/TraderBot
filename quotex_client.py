import asyncio
import time
from typing import List, Tuple, Optional
from pyquotex.stable_api import Quotex


class QuotexClient:
    def __init__(self, email: str, password: str, account_mode: str = "PRACTICE"):
        self.email = email
        self.password = password
        self.account_mode = account_mode.upper()
        self.client: Optional[Quotex] = None

    async def connect(self) -> bool:
        self.client = Quotex(email=self.email, password=self.password, lang="pt")
        ok, reason = await self.client.connect()
        if not ok:
            print("Erro ao conectar:", reason)
            return False

        self.client.set_account_mode(self.account_mode)
        await self.client.get_instruments()
        print(f"Conectado à Quotex. Modo: {self.account_mode}")
        return True

    def get_tradeable_assets(self, min_payout: float) -> List[Tuple[str, str, float]]:
        payment = self.client.get_payment()
        assets = self.client.get_all_asset_name()
        valid = []

        for code, name in assets:
            data = payment.get(name)
            if not data or not data.get("open"):
                continue

            payout = data.get("profit", {}).get("1M")
            if payout and float(payout) >= min_payout:
                valid.append((code, name, float(payout)))

        return valid

    async def get_candles(self, asset: str, period: int = 300, offset: int = 80):
        try:
            end = int(time.time())
            return await self.client.get_candles(
                asset, end, offset, period, False
            )
        except:
            return []

    async def buy_put(self, asset: str, amount: float, duration_minutes: int = 5):
        duration = duration_minutes * 60
        return await self.client.buy(
            amount=amount,
            asset=asset,
            direction="put",
            duration=duration,
            time_mode="duration"
        )

    async def check_result(self, bet_id: str):
        win = await self.client.check_win(bet_id)
        profit = self.client.get_profit()
        return win, profit

    async def close(self):
        if self.client:
            await self.client.close()
