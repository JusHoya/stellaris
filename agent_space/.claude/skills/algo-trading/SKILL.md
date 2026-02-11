---
name: algo-trading
description: "Design algorithmic trading strategies with backtesting and risk controls. Use when building trading systems."
---

# Algo Trading Architecture

Design, scaffold, and review algorithmic trading strategies.

## Strategy Lifecycle

```
Strategy → Backtest → Paper Trade → Live Trade
```

## Strategy Blueprint Template

```markdown
## Algo Strategy Blueprint

### Strategy Name
[Name]

### Alpha Thesis
[Why will this make money?]

### Target Asset
[Asset class/specific instruments]

### Logic Pseudocode
```python
def on_market_data(self, data):
    signal = calculate_signal(data)
    if signal > threshold:
        self.buy()
    elif signal < -threshold:
        self.sell()
```

### Entry Rules
- [Condition 1]
- [Condition 2]

### Exit Rules
- [Take profit at X%]
- [Stop loss at Y%]

### Risk Controls
- Max position size: [%]
- Max drawdown: [%]
- Daily loss limit: [$]

### Required Libraries
- pandas, numpy
- [backtest framework]
- [execution library]
```

## Backtest Configuration

```python
config = {
    'start_date': '2020-01-01',
    'end_date': '2023-12-31',
    'initial_capital': 100000,
    'commission': 0.001,  # 10 bps
    'slippage': 0.0005,   # 5 bps
    'position_sizing': 'fixed_fractional',
    'max_position': 0.1,  # 10% max
}
```

## Performance Metrics

| Metric | Good | Excellent |
|--------|------|-----------|
| Sharpe Ratio | >1.0 | >2.0 |
| Max Drawdown | <20% | <10% |
| Win Rate | >50% | >60% |
| Profit Factor | >1.5 | >2.0 |
| CAGR | >10% | >20% |

## Common Pitfalls

- Look-ahead bias
- Survivorship bias
- Overfitting to historical data
- Ignoring transaction costs
- Not accounting for slippage
