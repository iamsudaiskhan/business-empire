# Business Empire

[![tests](https://github.com/iamsudaiskhan/business-empire/actions/workflows/tests.yml/badge.svg)](https://github.com/iamsudaiskhan/business-empire/actions/workflows/tests.yml)

A business game in Python. Start with nothing, click for your first dollars, then grow them with taxis, stores, shares, property and loans.

![The share market with a price chart, and the property screen with buildings under construction](docs/screens.png)

## Play

```bash
pip install -r requirements.txt
python game.py
```

Everything is done with the mouse. The game saves when you change slot or close the window, and there are three slots.

## How to get rich

- **Earn:** click the circle, and pay to make each click worth more.
- **Business:** taxis are cheap, but wear out. Stores last forever, but each one costs more than the last.
- **Invest:** ten share prices move every minute.
- **Property:** buildings take minutes to finish and pay rent after that. Upgrading stops the rent until the work is done.
- **Bank:** borrow to grow faster, at 1% interest a minute. Clearing big loans raises your limit.

## How it is built

- `empire.py` holds every rule. It never draws and never looks at the clock: the window tells it how many seconds have passed. That lets a test play two hours in a moment.
- `game.py` draws the window. Each frame makes a new list of buttons, so a click always meets what is on the screen.

Money is always a whole number, so there are no rounding surprises. Saves are plain JSON, and a damaged one starts a new game instead of crashing.

## Tests

```bash
python -m pytest
```

One test makes 12,000 random moves and checks after each one that no rule is broken. Another opens every tab and presses every button, without needing a screen.

## Background

This is a rewrite of an older Pygame game with the same name. The code here is new, with fewer screens, clearer rules and tests.
