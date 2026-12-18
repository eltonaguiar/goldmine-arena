# A10 Gate 2: 10-Class Costed Run Table

| Asset Class | Costed Run Exists? | Location / Notes |
|-------------|-------------------|------------------|
| CRYPTO | YES | goldmine-arena arena (5 bps applied in audit4_gates.py) |
| EQUITY | YES | goldmine-arena arena (5 bps applied in audit4_gates.py) |
| ETF | YES | goldmine-arena arena (5 bps applied in audit4_gates.py) |
| FOREX | YES | goldmine-arena arena (5 bps applied in audit4_gates.py) |
| COMMODITY | YES | goldmine-arena arena (5 bps applied in audit4_gates.py) |
| BOND | NO | No portfolios in goldmine-arena; canonical class in audit3 |
| FUTURES | NO | No portfolios in goldmine-arena; canonical class in audit3 |
| MEMECOIN | NO_TEST | No canonical audit3 cells; excluded from costed runs |
| PENNY_STOCK | NO_TEST | No canonical audit3 cells; excluded from costed runs |
| MUTUAL_FUND | NO_TEST | No canonical audit3 cells; excluded from costed runs |
| OPTIONS | NO_TEST | No canonical audit3 cells; excluded from costed runs |

**Summary**: 5/10 classes have costed runs (all PASS at 5 bps), 2 canonical classes lack arena data (BOND, FUTURES), 4 classes are NO_TEST (no audit3 cells).