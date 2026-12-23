"""Business Empire: the window. Run: python game.py"""
from pathlib import Path

import pygame

from empire import ACHIEVEMENTS, ASSETS, LADDER, PROPERTY, STORE_INCOME, TAXIS, Empire, NotAllowed

SAVES = Path(__file__).parent / "saves"
INK, SOFT, BACK, CARD = (236, 239, 244), (150, 160, 178), (24, 28, 38), (38, 44, 58)
GO, STOP, BLUE = (52, 168, 104), (74, 82, 100), (72, 128, 230)
TABS = ["Earn", "Business", "Invest", "Property", "Bank", "Profile"]


def money(amount):
    return f"-${-amount:,}" if amount < 0 else f"${amount:,}"


class Game:
    def __init__(self, saves=SAVES):
        pygame.init()
        self.screen = pygame.display.set_mode((800, 600))
        pygame.display.set_caption("Business Empire")
        self.fonts = {size: pygame.font.Font(None, size) for size in (22, 26, 34, 52)}
        self.saves, self.slot, self.me = saves, None, None
        self.tab, self.asset, self.news, self.buttons = "Earn", ASSETS[0], [], []

    # Drawing. Every frame lists its buttons again, so a click always meets what is on the screen.

    def text(self, words, x, y, size=26, color=INK, center=False):
        image = self.fonts[size].render(words, True, color)
        self.screen.blit(image, image.get_rect(center=(x, y)) if center else (x, y))

    def button(self, words, box, action, ok=True, color=GO):
        rect = pygame.Rect(box)
        pygame.draw.rect(self.screen, color if ok else STOP, rect, border_radius=8)
        self.text(words, *rect.center, 22, INK if ok else SOFT, center=True)
        self.buttons.append((rect, action))

    def draw(self):
        self.screen.fill(BACK)
        self.buttons = []
        if self.me is None:
            self.draw_slots()
        else:
            pygame.draw.rect(self.screen, CARD, (0, 0, 800, 64))
            self.text(money(self.me.cash), 24, 16, 52)
            self.text(f"{money(self.me.income())} a minute", 560, 14, 22, SOFT)
            self.text(f"Payday in {60 - int(self.me.since_payday)} s", 560, 36, 22, SOFT)
            getattr(self, f"draw_{self.tab.lower()}")()
            for i, tab in enumerate(TABS):
                self.button(tab, (16 + i * 129, 552, 123, 36), lambda t=tab: setattr(self, "tab", t),
                            color=BLUE if tab == self.tab else CARD)
            if self.news:
                self.text(self.news[0][0], 400, 528, 26, (250, 204, 90), center=True)
        pygame.display.flip()

    def draw_slots(self):
        self.text("Business Empire", 400, 110, 52, center=True)
        for slot in (1, 2, 3):
            saved = Empire.load(self.path(slot))
            words = f"Slot {slot}: {money(saved.net_worth())}" if saved else f"Slot {slot}: new game"
            self.button(words, (250, 120 + slot * 80, 300, 56), lambda s=slot: self.start(s), color=BLUE)

    def draw_earn(self):
        me = self.me
        pygame.draw.circle(self.screen, BLUE, (400, 250), 110)
        self.text(f"+{money(me.click)}", 400, 250, 52, center=True)
        self.buttons.append((pygame.Rect(290, 140, 220, 220), me.tap))
        self.button(f"Better clicks: {money(me.click_cost)}", (250, 400, 300, 50), me.upgrade_click,
                    me.cash >= me.click_cost)

    def draw_business(self):
        me = self.me
        self.text(f"Taxis: {len(me.taxis)} of {me.garage} spaces", 24, 84, 34)
        self.button("Garage is full size" if me.garage >= 15 else f"3 more spaces: {money(me.garage_cost)}",
                    (520, 80, 256, 36), me.buy_garage, me.garage < 15 and me.cash >= me.garage_cost)
        for i, (kind, t) in enumerate(TAXIS.items()):
            y = 130 + i * 48
            owned = [taxi["miles"] for taxi in me.taxis if taxi["kind"] == kind]
            self.text(f"{kind}: {money(t['income'])} a minute, lasts {t['miles'] // 5} minutes", 24, y + 8)
            self.text(f"own {len(owned)}", 470, y + 8, 26, SOFT)
            self.button(f"Buy: {money(t['price'])}", (600, y, 176, 36), lambda k=kind: me.buy_taxi(k),
                        me.cash >= t["price"] and len(me.taxis) < me.garage)
        self.text(f"Grocery stores: {me.stores}", 24, 310, 34)
        self.text(f"{money(STORE_INCOME)} a minute each, forever", 24, 346, 26, SOFT)
        self.button(f"Buy: {money(me.store_cost)}", (600, 314, 176, 36), me.buy_store, me.cash >= me.store_cost)

    def draw_invest(self):
        me = self.me
        for i, name in enumerate(ASSETS):
            y, history = 80 + i * 42, me.prices[name]
            self.button(name, (24, y, 130, 34), lambda n=name: setattr(self, "asset", n),
                        color=BLUE if name == self.asset else CARD)
            up = len(history) < 2 or history[-1] >= history[-2]
            self.text(money(history[-1]), 168, y + 8, 26, GO if up else (232, 92, 92))
            self.text(f"own {me.shares.get(name, 0)}", 234, y + 8, 26, SOFT)
        history = me.prices[self.asset]
        area = pygame.Rect(330, 120, 446, 280)
        pygame.draw.rect(self.screen, CARD, area, border_radius=8)
        self.text(f"{self.asset}, last {len(history)} minute{'s' * (len(history) > 1)}", 330, 88)
        low, high = min(history), max(history)
        if len(history) > 1:
            points = [(area.x + 12 + i * (area.w - 24) / (len(history) - 1),
                       area.bottom - 16 - (p - low) * (area.h - 32) / max(1, high - low)) for i, p in enumerate(history)]
            pygame.draw.lines(self.screen, BLUE, False, points, 3)
        self.text(money(high), 338, 126, 22, SOFT)
        self.text(money(low), 338, 380, 22, SOFT)
        self.button("Buy 1", (330, 420, 215, 44), lambda: me.buy_share(self.asset), me.cash >= history[-1])
        self.button("Sell 1", (561, 420, 215, 44), lambda: me.sell_share(self.asset), bool(me.shares.get(self.asset)))

    def draw_property(self):
        me = self.me
        for i, (kind, p) in enumerate(PROPERTY.items()):
            y = 78 + i * 38
            self.text(f"{kind}: {money(p['rent'])} a minute, {p['build'] // 60} min to build", 24, y + 7)
            self.button(f"Build: {money(p['price'])}", (600, y, 176, 32), lambda k=kind: me.build(k),
                        me.cash >= p["price"])
        self.text(f"Yours: {len(me.property)}", 24, 276, 34)
        newest = list(enumerate(me.property))[-6:]
        for row, (i, p) in enumerate(newest):
            y = 312 + row * 34
            self.text(f"{p['kind']}" + (f", {int(p['left']) + 1} s left" if p["left"] else ""), 24, y + 5)
            if p["kind"] != LADDER[-1]:
                bigger = LADDER[LADDER.index(p["kind"]) + 1]
                cost = PROPERTY[bigger]["price"] - PROPERTY[p["kind"]]["price"]
                self.button(f"Upgrade to {bigger}: {money(cost)}", (460, y, 316, 28),
                            lambda n=i: me.upgrade_property(n), not p["left"] and me.cash >= cost)

    def draw_bank(self):
        me = self.me
        self.text(f"You owe {money(me.debt)}", 24, 90, 34)
        self.text(f"Limit {money(me.loan_limit())}. Interest is 1% a minute.", 24, 130, 26, SOFT)
        self.text("Clear a loan of $5,000 or more to raise your limit.", 24, 156, 26, SOFT)
        for i, amount in enumerate((1000, 5000, 10_000)):
            self.button(f"Borrow {money(amount)}", (24 + i * 256, 210, 240, 50), lambda a=amount: me.borrow(a),
                        me.debt + amount <= me.loan_limit())
        self.button("Repay", (24, 280, 240, 50), me.repay, me.debt > 0 and me.cash > 0)

    def draw_profile(self):
        me = self.me
        facts = [("Net worth", money(me.net_worth())), ("Earned so far", money(me.earned)), ("Clicks", f"{me.clicks:,}"),
                 ("Trades", me.trades), ("Loans repaid", me.credit)]
        for i, (name, value) in enumerate(facts):
            self.text(name, 24, 90 + i * 36, 26, SOFT)
            self.text(str(value), 190, 90 + i * 36)
        self.text("Achievements", 400, 86, 34)
        for i, name in enumerate(ACHIEVEMENTS):
            done = name in me.done
            pygame.draw.circle(self.screen, GO if done else STOP, (410, 140 + i * 34), 8)
            self.text(name, 430, 131 + i * 34, 26, INK if done else SOFT)
        self.button("Save and change slot", (24, 460, 240, 44), self.leave, color=BLUE)

    # Playing

    def path(self, slot):
        return self.saves / f"slot{slot}.json"

    def start(self, slot):
        self.slot, self.me, self.tab, self.news = slot, Empire.load(self.path(slot)) or Empire(), "Earn", []

    def leave(self):
        if self.me:
            self.me.save(self.path(self.slot))
        self.me = None

    def click(self, position):
        for rect, action in self.buttons:
            if rect.collidepoint(position):
                try:
                    action()
                except NotAllowed as problem:
                    self.news = [[str(problem), 2.0]]
                return

    def advance(self, seconds):
        if self.me is None:
            return
        self.news += [[words, 2.5] for words in self.me.advance(seconds)]
        if self.news:
            self.news[0][1] -= seconds
            if self.news[0][1] <= 0:
                self.news.pop(0)

    def run(self):
        clock = pygame.time.Clock()
        while True:
            self.draw()
            seconds = clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.leave()
                    pygame.quit()
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.click(event.pos)
            self.advance(seconds)


if __name__ == "__main__":
    Game().run()
