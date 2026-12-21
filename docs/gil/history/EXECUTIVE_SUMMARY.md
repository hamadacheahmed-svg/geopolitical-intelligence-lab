# What GIL has learned from its historical research: executive summary

21 December 2026. Lab research only: nothing here is published, deployed or used in GIL's live
forecasts. Full account: [RESEARCH_REPORT.md](RESEARCH_REPORT.md).

## The answer

**GIL has not shown that long-run political, economic or coup history makes its forecast
probabilities of new crises more accurate.** Four completed experiments tested this. No model
from them is ready for publication or production.

One modest result stands: a simple model of the **last ten years of conflict** beats a model
that knows only whether a conflict is under way now.

## Results

| Experiment | Question | Result | Status |
| --- | --- | --- | --- |
| HX001, side result | Does ten years of conflict history beat current status alone? | Brier skill +7.3% (95% CI +4.2% to +10.4%); on new conflicts +4.3% (+1.1% to +7.6%) | **Supported**, by one type of interval |
| HX001, main question | Does conflict history back to 1946 add to the last ten years? | −0.5% (−2.6% to +1.6%) | **Inconclusive** |
| HX002, economic shocks | Do combined indicators beat simple baselines? | +2.3% (+0.3% to +4.3%) on all cases; −0.9% on new shocks | **Supported on its own test, not confirmed** |
| HX002, other four areas | Same question for conflict within states, conflict between states, democratic decline and regime change | All four intervals include zero | **Inconclusive** |
| HX003 | Do combined indicators predict new conflicts within states better? | +3.6% (−0.05% to +7.5%) | **Failed**, narrowly |
| HX004, coups | Do indicators beat coup history for new coup attempts? | −1.9% (−6.4% to +2.9%) | **Failed** |
| HX004, conflict | Does coup history improve the HX003 model? | −0.3% (−0.5% to −0.1%) | **Failed** |
| HX005 | Would recalibration fix the probabilities? | Started, found flawed, stopped | **No finding** |

Brier skill is the percentage reduction in probability error against the comparison model. Above
zero is better.

## What this means

1. **The indicators rank risk better than they measure it.** For new conflicts within states, the
   combined model separated risky from less risky countries better than ten years of conflict
   history (AUC 0.82 against 0.71). Its probabilities were not reliably more accurate.
2. **Much of that better ranking may be regional.** Adding one number, the share of other
   states in the same region that are in conflict, already lifts AUC to 0.78.
3. **The gain is weakest where it matters most.** HX003 showed no gain in Africa. Most of its
   gain came from Europe and from 2005–2020.
4. **Data before 1946 did not help.** Usable open data cover about 69 states and include no
   conflict series.

## Why HX005 stopped

HX005 was run twice, then discontinued at Med's direction. A check found that its code used
information a real forecaster would not yet have had. The corrected version never fitted a
model. Its numbers are kept as a record and are not evidence for or against recalibration.

## Recommendation

**Stop running new experiments on the 1990–2020 test period, and test ranking on the future
instead.** The HX003 forecasts for 2026–2030 are already frozen. Before any further set is
issued, GIL should fix the timing rule described in the report (§7) and write down one ranking
test against the simple regional model. This is slow: one five-year window with about 15
expected new conflicts cannot settle the question. No historical probability should be
published in the meantime.
