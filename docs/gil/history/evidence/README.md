# Evidence register

Everything needed to check the numbers in [../RESEARCH_REPORT.md](../RESEARCH_REPORT.md).

* `results/`: the results printed by each completed run, one JSON file per run.
* `logs/`: the original GitHub Actions job logs, compressed. They include failed runs.
* `archives/`: the original output archive of HX003 run 50742442419, with unpacked copies.
* `SHA256SUMS.txt`: checksums of every file in these folders.
* `verify.py`: checks the checksums, that results match their logs, that repeated runs agree, and
  that all runs used the same input files. Run `python docs/gil/history/evidence/verify.py`.

Repeated runs show that a calculation reproduces. They are not independent validation on new
data; the only such test is the [prospective check](../prospective/HX003_PROSPECTIVE.md).

## Runs behind the results

All on Python 3.12.16, numpy 2.5.5, pandas 3.0.5, scikit-learn 1.10.0, scipy 1.18.1 and
xgboost 3.4.1. The last column identifies the full output archive on GitHub.

| Run | Experiment | Commit | Archive ID and SHA-256 |
| --- | --- | --- | --- |
| 50319295357 | HX001 run 2 | 7e32457 | 17237920088, `07043b3c8ca44da81bff8684038894f60caaa73b69f95763e0bfd48c5de59093` |
| 50317443761 | HX001 run 1 | f9da920 | 17236241440, `e2209a402b22db7ebfc42367c96047381eb62a10224829fc821e8ebfd694fee0` |
| 50324118406 | HX002 run 1 | d54071d | 17238966721, `ea007825751adc757825732ccf532746cb72a72ceb6b55c7dd9675ffae95fca3` |
| 50324160923 | HX002 run 2 | d54071d | 17237389772, `6fab50d937f3efbe176ab4f6d63bd4ead2dfb71a6af73d62d80d7c4707bd9459` |
| 50325941742 | HX002 run 3 (extra tables) | 582a03a | 17240186636, `f3c1e880a89da1f0a31b8831994b78522ae348fd2c269c82712497b161a3ae7c` |
| 50742428866 | HX003 run 1 | c7b96ce | 17412358331, `1b67af6a400f7c7efc7643cb318a52b671001e83ef4e85ac9def8e5764bc55d8` |
| 50742442419 | HX003 run 2 | c7b96ce | 17413241109, `5e470f0bf467b8965bb4bb82f98f39a80fd94fa940c268a67d89820220111e60` |
| 50774671550 | HX003 prospective | 2824e5d | 17427105242, `374656b94f4473512cc7c91d649454d174061e4c42fc399191706d250ea325ba` |
| 50890310200 | HX004 run 1 | d1ad23a | 17476469426, `3f333ed22e1e9ad1ad457f794c4b758b0b77da8084d17b5d14263f7968252257` |
| 50891733242 | HX004 run 2 | d1ad23a | 17475864977, `d540fab5dbaf6029653155de45da50af2814822138af2e85a10863cdefea282d` |
| 50894244314 | HX005 v1.0 run 1 (flawed) | 04acf52 | 17477349065, `5d07453f9c98e2d2e1a9a412178e1fb0a7c8d01840f5ec6aa06931414028a294` |
| 50894263103 | HX005 v1.0 run 2 (flawed) | 04acf52 | 17479625743, `dfe8ca33e07ee747feb6d09b9ae9957365bdff007598459c3295643abda62c95` |

**The GitHub archives expire** on 18 March 2027 (HX001 and HX002) and 21 March 2027 (the rest).
Only the HX003 archive described below was copied here. The
logs and results above were copied and do not expire.

For HX003, the archives also hold the individual forecasts for every state and year, which are
**not** in the logs.

**The original archive of run 50742428866 is no longer on GitHub.** That run was started a second
time on 21 December 2026 at 21:12 UTC, which replaced its archive. The table shows the original's
ID and checksum. The replacement (ID 17479544833,
`2ede646a53ef598bc3c893cb799da471cb9e965482d516b084868ecb10f19f79`) comes from the second
attempt and must not be cited as the original. The original log of the first attempt is stored in
`logs/`. The other original HX003 run,
[50742442419](https://github.com/hamadacheahmed-svg/geopolitical-intelligence-lab/actions/runs/50742442419),
reported identical results. Its original archive was downloaded by Med on 21 December 2026 and is
now stored here (next section). Avoid re-running any run listed above: GitHub replaces its archive.

## The original HX003 archive

`archives/hx003-run-50742442419-lab-history-results.zip` is the file GitHub produced, unchanged. Its
SHA-256 equals the one printed in that run's own log:
`5e470f0bf467b8965bb4bb82f98f39a80fd94fa940c268a67d89820220111e60`. All 468 values in the log match
the results inside it. The folder `archives/hx003-run-50742442419/` holds unpacked copies.

| File | Contents | SHA-256 |
| --- | --- | --- |
| `hx003_oos_h5.csv` | 5,293 test forecasts, five years ahead | `6c8339428503af6cfe92e7fd87250833a364bdbf4568268a210d3b1839b5c7e4` |
| `hx003_oos_h1.csv` | 5,995 test forecasts, one year ahead | `571ac6509c874a5e2fd523f5da1fd96e291ac0cc4ef07d4e25681c5a1af2cfdb` |
| `hx003_results.json` | Full results | `93093411753197d478cb00abd4def35531d2f9f78aab0bbd432c42a38c85fb8f` |
| `provenance.jsonl` | Source files used | `bd5232e242a3388f01de39e681310e3436d4caa876dfb700beee82092496e41d` |

These are test forecasts for past years from a model that **failed** its protocol. They are research
evidence, not GIL forecasts, and are not for publication. They are separate from the frozen
2026–2030 forecasts, which were not touched. They include data derived from V-Dem (CC BY-SA 4.0).

The 21:12 UTC re-run of run 50742428866 gave the same verdict. Its state-by-state forecasts differ
from this archive by less than 1e-10, and its summary figures by at most 9.4e-6, which is above the
protocol's 1e-6 tolerance. It is not one of the two protocol runs.

## Other runs kept in `logs/`

| Runs | What happened |
| --- | --- |
| 50318297138 | HX001 stopped: the state-list host returned a web page |
| 50322017274, 50322093019, 50323252360, 50323327780 | HX002 stopped: regime categories were read wrongly, then caught by the missing-data check. Interim verdicts from the first are in the HX002 protocol §9 |
| 50740334200, 50740983704, 50742430862, 50890281319, 50894233616 | Input checks only; no model fitted |
| 50740982573, 50740994778 | HX003 stopped: state-list host |
| 50774666148 | Input check stopped: Maddison host |
| 50890290175 | HX004 stopped: Maddison host |
| 50325732867, 50890175408, 50890181685, 50890200387 | Cancelled. The last left no usable log, so it is not stored |
| 50896305973, 50896309315, 50896322440 | HX005 v1.1 stopped before modelling: state-list host |
