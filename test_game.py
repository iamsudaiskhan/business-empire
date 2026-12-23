import os
import random

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from empire import ASSETS, PROPERTY, TAXIS, Empire, NotAllowed  # noqa: E402
from game import TABS, Game  # noqa: E402


def test_clicks_and_upgrade():
    me = Empire()
    for _ in range(10):
        me.tap()
    assert (me.cash, me.earned, me.clicks) == (250, 250, 10)
    me.upgrade_click()
    assert (me.cash, me.click, me.click_cost) == (0, 37, 450)


def test_nothing_changes_when_a_move_is_refused():
    me = Empire(cash=100)
    before = repr(me)
    for move in (me.upgrade_click, me.buy_garage, me.buy_store, me.repay, lambda: me.buy_taxi("Economy"),
                 lambda: me.build("House"), lambda: me.sell_share("RichBank"), lambda: me.borrow(20_001)):
        with pytest.raises(NotAllowed):
            move()
        assert repr(me) == before


def test_taxis_need_space_earn_and_wear_out():
    me = Empire(cash=10_000)
    me.buy_garage()
    for _ in range(3):
        me.buy_taxi("Economy")
    with pytest.raises(NotAllowed, match="garage"):
        me.buy_taxi("Economy")
    cash = me.cash
    me.advance(59)
    assert me.cash == cash
    me.advance(1)
    assert me.cash == cash + 150
    news = me.advance(119 * 60)
    assert me.taxis == [] and "3 taxis worn out" in news
    assert me.cash == cash + 150 * TAXIS["Economy"]["miles"] // 5


def test_property_pays_rent_only_when_finished():
    me = Empire(cash=100_000)
    me.build("Apartment")
    with pytest.raises(NotAllowed, match="Still"):
        me.upgrade_property(0)
    me.advance(119)
    assert me.income() == 0
    assert "Apartment finished" in me.advance(1)
    assert me.income() == 2000
    cash, worth = me.cash, me.net_worth()
    me.upgrade_property(0)
    assert me.cash == cash - 50_000 and me.net_worth() == worth and me.income() == 0


def test_loans():
    me = Empire()
    me.borrow(20_000)
    assert me.net_worth() == 0
    me.advance(60)
    assert me.debt == 20_200 and me.cash == 20_000  # interest is added once, to the debt
    me.repay()
    assert (me.cash, me.debt, me.credit) == (0, 200, 0)
    me.cash = 200
    me.repay()
    assert (me.debt, me.credit) == (0, 0)  # paying off the last bit is not a big loan
    me.borrow(5000)
    me.repay()
    assert me.credit == 1 and me.loan_limit() == 25_000


def test_small_steps_and_one_big_step_agree():
    def play(steps):
        me = Empire(cash=200_000)
        me.build("House"), me.build("Office"), me.buy_store(), me.borrow(1000)
        rng = random.Random(3)
        for step in steps:
            me.advance(step, rng)
        return me
    big, small = play([600]), play([0.25] * 2400)
    assert (big.cash, big.debt, big.prices, big.property) == (small.cash, small.debt, small.prices, small.property)


def test_prices_stay_positive_and_history_stays_short():
    me = Empire()
    me.advance(500 * 60, random.Random(1))
    assert all(len(h) == 60 and min(h) >= 1 for h in me.prices.values())


def test_save_and_load(tmp_path):
    me = Empire(cash=50_000)
    me.build("House"), me.buy_share("RichBank"), me.advance(90)
    me.save(tmp_path / "s" / "slot1.json")
    assert Empire.load(tmp_path / "s" / "slot1.json") == me
    assert Empire.load(tmp_path / "missing.json") is None
    for damaged in ("", "{", "[]", '{"unknown": 1}'):
        (tmp_path / "bad.json").write_text(damaged)
        assert Empire.load(tmp_path / "bad.json") is None


def test_random_play_never_breaks_a_rule():
    for seed in range(30):
        rng = random.Random(seed)
        me = Empire(cash=rng.choice([0, 5000, 2_000_000]))
        moves = [me.tap, me.upgrade_click, me.buy_garage, me.buy_store, me.repay,
                 lambda: me.buy_taxi(rng.choice(list(TAXIS))), lambda: me.build(rng.choice(list(PROPERTY))),
                 lambda: me.buy_share(rng.choice(ASSETS)), lambda: me.sell_share(rng.choice(ASSETS)),
                 lambda: me.borrow(rng.choice([1000, 5000])), lambda: me.advance(rng.random() * 90, rng),
                 lambda: me.property and me.upgrade_property(rng.randrange(len(me.property)))]
        for _ in range(400):
            worth = me.net_worth()
            move = rng.choice(moves)
            try:
                move()
            except NotAllowed:
                assert me.net_worth() == worth
            assert me.cash >= 0 and me.debt >= 0 and len(me.taxis) <= me.garage <= 15
            assert all(type(x) is int for x in (me.cash, me.debt, me.click, me.net_worth()))


@pytest.fixture
def game(tmp_path):
    game = Game(tmp_path)
    game.draw()
    return game


def press(game, position):
    game.click(position)
    game.draw()


def test_window_play_save_and_continue(game, tmp_path):
    press(game, (400, 228))
    for _ in range(10):
        press(game, (400, 250))
    press(game, (400, 425))
    assert (game.me.cash, game.me.click) == (0, 37)
    press(game, (400, 425))
    assert game.news[0][0] == "Not enough money"
    game.advance(3)
    assert game.news == []
    press(game, (16 + 5 * 129 + 60, 570))
    press(game, (140, 480))
    assert game.me is None and (tmp_path / "slot1.json").exists()
    press(game, (400, 228))
    assert game.me.click == 37


def test_every_button_on_every_tab_can_be_pressed(game):
    press(game, (400, 228))
    for cash in (0, 5_000_000):
        for i, tab in enumerate(TABS):
            press(game, (16 + i * 129 + 60, 570))
            assert game.tab == tab
            for rect, _ in game.buttons:
                assert game.screen.get_rect().contains(rect)
                game.me = game.me or Empire()
                game.me.cash, game.tab = cash, tab
                game.draw()
                press(game, rect.center)
                game.advance(1)
