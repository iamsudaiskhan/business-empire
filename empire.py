"""The rules of Business Empire. Nothing here draws or reads the clock, so every rule can be tested."""
import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

MINUTE = 60
TAXIS = {  # each trip wears a taxi out by 5 miles a minute
    "Economy": {"price": 500, "miles": 600, "income": 50},
    "Standard": {"price": 1000, "miles": 1000, "income": 100},
    "Luxury": {"price": 2000, "miles": 1500, "income": 175}}
STORE_INCOME = 150
ASSETS = ["EmpireTech", "RichBank", "PowerCorp", "MetaLux", "VentureOne",
          "CoinRich", "EmpireCoin", "ByteToken", "NovaCash", "BlockMint"]
PROPERTY = {  # in upgrade order; build time in seconds
    "House": {"price": 10_000, "rent": 800, "build": 60},
    "Apartment": {"price": 25_000, "rent": 2_000, "build": 120},
    "Office": {"price": 75_000, "rent": 6_000, "build": 180},
    "Mall": {"price": 150_000, "rent": 12_000, "build": 240},
    "Skyscraper": {"price": 500_000, "rent": 40_000, "build": 360}}
LADDER = list(PROPERTY)
INTEREST = 0.01  # a minute
ACHIEVEMENTS = {
    "First taxi": lambda e: bool(e.taxis),
    "Investor: 50 trades": lambda e: e.trades >= 50,
    "Fleet owner: 10 taxis": lambda e: len(e.taxis) >= 10,
    "Landlord: 5 properties": lambda e: len(e.property) >= 5,
    "Sky high: a finished skyscraper": lambda e: any(p["kind"] == "Skyscraper" and not p["left"] for p in e.property),
    "Trusted: 5 loans repaid": lambda e: e.credit >= 5,
    "Millionaire": lambda e: e.net_worth() >= 1_000_000}


class NotAllowed(ValueError):
    """The move breaks a rule. The message is shown to the player."""


@dataclass
class Empire:
    cash: int = 0
    click: int = 25
    click_cost: int = 250
    clicks: int = 0
    earned: int = 0
    taxis: list = field(default_factory=list)  # [{"kind", "miles"}]
    garage: int = 0
    garage_cost: int = 2500
    stores: int = 0
    store_cost: int = 3000
    shares: dict = field(default_factory=dict)
    prices: dict = field(default_factory=lambda: {name: [100] for name in ASSETS})  # newest last
    trades: int = 0
    property: list = field(default_factory=list)  # [{"kind", "left"}]: seconds left to build
    debt: int = 0
    credit: int = 0
    done: list = field(default_factory=list)
    since_payday: float = 0.0

    # Money

    def pay(self, cost):
        if cost > self.cash:
            raise NotAllowed("Not enough money")
        self.cash -= cost

    def earn(self, amount):
        self.cash += amount
        self.earned += amount

    def income(self):
        """What comes in every minute."""
        return (sum(TAXIS[t["kind"]]["income"] for t in self.taxis) + self.stores * STORE_INCOME
                + sum(PROPERTY[p["kind"]]["rent"] for p in self.property if not p["left"]))

    def net_worth(self):
        return (self.cash - self.debt + sum(n * self.prices[name][-1] for name, n in self.shares.items())
                + sum(PROPERTY[p["kind"]]["price"] for p in self.property)
                + sum(TAXIS[t["kind"]]["price"] // 2 for t in self.taxis))

    def loan_limit(self):
        return 20_000 + 5_000 * self.credit

    # Moves

    def tap(self):
        self.clicks += 1
        self.earn(self.click)

    def upgrade_click(self):
        self.pay(self.click_cost)
        self.click = self.click * 3 // 2
        self.click_cost = self.click_cost * 9 // 5

    def buy_garage(self):
        if self.garage >= 15:
            raise NotAllowed("The garage is as big as it gets")
        self.pay(self.garage_cost)
        self.garage += 3
        self.garage_cost = self.garage_cost * 3 // 2

    def buy_taxi(self, kind):
        if len(self.taxis) >= self.garage:
            raise NotAllowed("Buy more garage space first")
        self.pay(TAXIS[kind]["price"])
        self.taxis.append({"kind": kind, "miles": TAXIS[kind]["miles"]})

    def buy_store(self):
        self.pay(self.store_cost)
        self.stores += 1
        self.store_cost = self.store_cost * 8 // 5

    def buy_share(self, name):
        self.pay(self.prices[name][-1])
        self.shares[name] = self.shares.get(name, 0) + 1
        self.trades += 1

    def sell_share(self, name):
        if not self.shares.get(name):
            raise NotAllowed("You own none of these")
        self.shares[name] -= 1
        self.cash += self.prices[name][-1]
        self.trades += 1

    def build(self, kind):
        self.pay(PROPERTY[kind]["price"])
        self.property.append({"kind": kind, "left": PROPERTY[kind]["build"]})

    def upgrade_property(self, index):
        """Rebuild as the next kind for the difference in price. It earns nothing until it is finished."""
        old = self.property[index]
        if old["left"]:
            raise NotAllowed("Still being built")
        if old["kind"] == LADDER[-1]:
            raise NotAllowed("Nothing is bigger than this")
        kind = LADDER[LADDER.index(old["kind"]) + 1]
        self.pay(PROPERTY[kind]["price"] - PROPERTY[old["kind"]]["price"])
        self.property[index] = {"kind": kind, "left": PROPERTY[kind]["build"]}

    def borrow(self, amount):
        if self.debt + amount > self.loan_limit():
            raise NotAllowed("The bank will not lend that much")
        self.debt += amount
        self.cash += amount

    def repay(self):
        """Pay back as much as possible. Clearing a debt of at least 5,000 raises the credit score."""
        if not self.debt:
            raise NotAllowed("You owe nothing")
        paid = min(self.cash, self.debt)
        self.pay(paid)
        if paid == self.debt >= 5000:
            self.credit += 1
        self.debt -= paid

    # Time

    def advance(self, seconds, rng=random):
        """Move the game forward. Returns the news: a list of short messages."""
        news = []
        while seconds > 0:
            step = min(seconds, MINUTE - self.since_payday)
            for p in self.property:
                if p["left"]:
                    p["left"] = max(0, p["left"] - step)
                    if not p["left"]:
                        news.append(f"{p['kind']} finished")
            self.since_payday += step
            seconds -= step
            if self.since_payday >= MINUTE:
                self.since_payday = 0.0
                news += self._payday(rng)
        for name, reached in ACHIEVEMENTS.items():
            if name not in self.done and reached(self):
                self.done.append(name)
                news.append(f"Achievement: {name}")
        return news

    def _payday(self, rng):
        news = []
        if income := self.income():
            self.earn(income)
            news.append(f"+${income:,} income")
        for taxi in self.taxis:
            taxi["miles"] -= 5
        if worn := sum(t["miles"] <= 0 for t in self.taxis):
            self.taxis = [t for t in self.taxis if t["miles"] > 0]
            news.append(f"{worn} taxi{'s' * (worn > 1)} worn out")
        for history in self.prices.values():
            history.append(max(1, history[-1] + rng.randint(-20, 20)))
            del history[:-60]
        self.debt += round(self.debt * INTEREST)
        return news

    # Saving

    def save(self, path):
        """Write to a second file first, so a crash cannot leave half a save."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        spare = path.with_suffix(".tmp")
        spare.write_text(json.dumps(asdict(self)))
        spare.replace(path)

    @classmethod
    def load(cls, path):
        """Return the saved game, or None if there is none or it is damaged."""
        try:
            return cls(**json.loads(Path(path).read_text()))
        except (OSError, ValueError, TypeError):
            return None
