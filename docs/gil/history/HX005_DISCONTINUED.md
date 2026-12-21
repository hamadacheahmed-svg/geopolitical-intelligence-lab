# HX005 record: discontinued, no finding

Status: **discontinued on 21 December 2026 at Med's direction.** Do not cite any HX005 number as
evidence that recalibration works or does not work.

## What happened (21 December 2026, UTC)

| Time | Event |
| --- | --- |
| 20:35 | Med chose "HX005 recalibration test" after HX004 |
| 20:40 | Protocol v1.0 and code frozen (commit 04acf52); two runs started |
| By 20:50 | Runs 50894244314 and 50894263103 finished with identical results |
| 20:51 | Timing flaw found on review; corrected protocol v1.1 frozen (commit e0bbc44), after the v1.0 results had been seen; two runs started |
| By 20:59 | Runs 50896305973 and 50896322440 stopped before modelling: the state-list website returned a holding page |
| 21:04 | Med directed consolidation instead; the planned retry was cancelled |

## The flaw in v1.0

The recalibration step used a flag for "no conflict in this year or last year" (for coups, "none
in five years"), taken at the forecast year itself. The programme's rule is that conflict and
coup inputs are known only to the year before. The step therefore had information a forecaster
would not have had. The size and direction of the effect are unknown.

The v1.0 protocol also had three wording errors, listed in [HX005_PROTOCOL.md](HX005_PROTOCOL.md)
§9.

## What v1.0 printed (record only, not a result)

| Target | Skill against the better comparison model | Two-way interval | Verdict under its own rules |
| --- | --- | --- | --- |
| New intrastate conflict | +5.1% (+2.2% to +7.4%) | +0.3% to +8.7% | SUPPORTED-ROBUST, **void because of the flaw** |
| New coup attempt | +0.3% (−2.3% to +2.9%) | −4.2% to +4.1% | FAILED, also void |

Even in this output, the effect of recalibration alone on the conflict model was uncertain
(+2.5%, −1.0% to +6.2%).

## Why it was not pursued

* Med's direction: establish what has been learned, and stop adding experiments until one
  gives a favourable result.
* It reused the 1990–2020 test years that had suggested it, so a pass would still have needed
  new data to confirm it.

## If anyone returns to this

The v1.1 code remains on the branch and has never been run to completion. `hx005` is also still
the preselected option in the manual lab workflow, so choose the experiment deliberately. A
fresh question should be tested on future outcomes, not by restarting v1.1. Original logs and
output: [evidence/](evidence/README.md).
