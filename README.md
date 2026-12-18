# Gemini Helium vs 3.5 Flash-Lite, Hydrogen and Neon: the test kit

The test kit and raw results from the Singularity Feed video
**"Gemini Helium Tested vs Hydrogen: Is It Worth It?"** (https://youtu.be/QGPxk-WTpqw).
The first four tests are the same as in the Gemini 4 Hydrogen video (https://github.com/gnana70/gemini-4-hydrogen-tests).

```bash
pip install requests
export GEMINI_API_KEY=...        # paid tier; the thinking tokens are billed as output
python helium_tests.py selftest  # checks the Sudoku and extraction checkers offline, no API calls
python helium_tests.py all --models helium,lite35,hydrogen,neon --tests sudoku,code,extract,logic,ledger,fiendish,route,pack,sched --runs 5
python helium_tests.py speed --models lite35,hydrogen,neon,helium --fresh
python helium_tests.py summary   # rebuilds results/compact.json from the saved runs
```

`summary` works offline: run it on this repo as it is and it rebuilds `results/compact.json` from the saved answers.

## The tests
Every answer is checked by code, never by eye. Same prompts for every model.

| Round | Test | What the model has to do | Thinking |
|---|---|---|---|
| Original four | `sudoku` | solve a fresh 24-clue Sudoku (seed 7) | high |
| | `code` | write a calculator with deliberately odd rules; 60 hidden test cases | high |
| | `extract` | 15 messy order notes to exact JSON, 105 fields | low |
| | `speed` | stream the same ~500-word answer: tokens per second and time to first token | low |
| Hard round, pass or fail (`hard_tests.py`) | `logic` | a 30-islander knights-and-knaves puzzle, exactly one answer | high |
| | `ledger` | 1,310 lines of card spending, 5 totals to the cent | high |
| | `fiendish` | a much harder Sudoku | high |
| Graded round (`graded_tests.py`) | `route` | shortest round trip through 30 cities, scored against the optimum | high |
| | `pack` | 40 items under one weight limit, most value, scored against the optimum | high |
| | `sched` | order 16 jobs on one machine for the smallest late penalty, scored against the optimum | high |

Model ids and prices are in `models.json`; costs are recomputed from the saved token counts. The code test runs the model's
Python in a separate process with a timeout. `graded_xl.py` and `xl/` hold an even harder graded round that was built but not
run for the video (too costly on Neon); `xl/` needs numpy and scipy.

## Results (18 Dec 2026, launch day)
- **Gemini Helium:** Sudoku 5/5 (median 1.0 min, $0.17 a try); code 5/5 clean runs (median 25 s, 8,006 thinking tokens, $0.068); extraction 5/5 perfect, 105/105 fields (median 6 s, $0.0163); speed 403 tokens/s, first token 5.0 s; hard round 100% (logic 30/30, ledger 5/5, fiendish Sudoku 5/5 solved); graded round 99.8% of the best answer (route 99.4%, pack 100%, schedule 100%)
- **Gemini 3.5 Flash-Lite:** Sudoku 0/5 (median 1.2 min, $0.08 a try); code 1/5 clean runs (median 36 s, 14,146 thinking tokens, $0.039); extraction 0/5 perfect, 103/105 fields on average (median 4 s, $0.0037); speed 468 tokens/s, first token 3.8 s; hard round 44% (logic 20/30, ledger 1.6/5, fiendish Sudoku 0/5 solved); graded round 90.1% (route 92.6%, pack 97.9%, schedule 79.7%)
- **Gemini 4 Hydrogen:** Sudoku 5/5 (median 2.3 min, $0.25 a try); code 5/5 clean runs (median 41 s, 7,859 thinking tokens, $0.067); extraction 5/5 perfect, 105/105 fields (median 15 s, $0.0234); speed 318 tokens/s, first token 7.9 s; hard round 93% (logic 30/30, ledger 5/5, fiendish Sudoku 4/5 solved: one try answered "no valid solution"); graded round 99.8% (route 99.4%, pack 100%, schedule 100%)
- **Gemini 4 Neon:** Sudoku 5/5 (median 2.8 min, $0.42 a try); code 5/5 clean runs (median 1.6 min, 14,058 thinking tokens, $0.227); extraction 5/5 perfect, 105/105 fields (median 19 s, $0.0488); speed 192 tokens/s, first token 17.7 s; hard round 100% (logic 30/30, ledger 5/5, fiendish Sudoku 5/5 solved); graded round 100% (route 100% from 1 try, pack 100%, schedule 100%)

One run of the six scored tests in the video's bill (Sudoku, code, extraction, route, pack, schedule; one try each, thinking tokens included): Helium $0.95 ($0.98 in the video, from 3 tries), Flash-Lite $0.20, Hydrogen $1.06, Neon $3.19.

## Notes
- **Update, 19 Dec 2026:** the video used 3 tries per test for Helium (to stay within my test budget) and 5 for the others.
  I ran Helium's tries 4 and 5 the night after launch, so every Helium test is now out of 5, like the others. Both new tries
  passed on every pass-or-fail test; on the graded round, route moved from 99.3% to 99.4% and the total stays 99.8%.
- Neon's route test has 1 try. Five tries per test is still a small sample: run it on your own workload.
- Hydrogen's Sudoku, code and extraction results are the 12 Nov 2026 run from the Hydrogen video (same prompts, same model id).
  Everything else, including the speed test for all four models, was run on 18 Dec 2026.
- Speed was measured from one machine over the public API, so your numbers will differ.
- Correction to the video: the pass-or-fail table at 3:08 leaves out Helium's row. It is logic 30/30, ledger 5/5,
  fiendish Sudoku 3/3 solved, 100% overall (3 tries each). It appears in the video only as the 100% at 3:55.
