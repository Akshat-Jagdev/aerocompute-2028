# Run the Kaggle GPU benchmark

You need a Kaggle account that can use a GPU and the internet (Kaggle may ask for phone verification). No keys, no payment.

1. On kaggle.com: **Create → New Notebook → File → Import Notebook**, and upload `notebooks/aerocompute_kaggle.ipynb`.
2. In the right-hand panel set **Accelerator** to a GPU (choose **T4** if offered) and **Internet** to **On**. Check your remaining GPU quota there.
3. Click **Save Version → Save & Run All (Commit)**. This runs without the browser open. *Run All* in the editor also works, but the page must stay open.
4. When it finishes, open that version, read the summary at the bottom, and download `aerocompute_kaggle_results.zip` from **Output**.
5. Give Claude the ZIP, or import it yourself:

```bash
.venv/bin/python scripts/import_kaggle.py ~/Downloads/aerocompute_kaggle_results.zip
.venv/bin/streamlit run app.py
```

**Time.** The notebook stops starting work after `MAX_HOURS = 5`. The same grid benchmarks took about 40 minutes on the GTX 960 PC; Kaggle has not been timed.
To use less quota, set `MAX_HOURS = 2`, `EXTRA_SIZES = []` or `RUN_LIVE = False` in the first code cell. Leave `PIN`, `SIZES` and `REPEATS` alone.

**No internet?** Create the offline copy, upload it as a private Dataset, and attach it with **Add Input**. The notebook finds it and checks the same commit.
Missing packages cannot be installed offline, so dashboard tests may fail; that is reported and does not block timing.

```bash
git bundle create notebooks/aerocompute-989f07d.bundle main      # already made on this Mac; must contain commit 989f07d
```

**Second session.** If quota remains, click *Save & Run All* again later. Each version has its own log and ZIP. Rename the first download before fetching the second.

**What to expect.** The GPU may lose. If a correctness check fails, timing is blocked on purpose and the ZIP explains why. On a Tesla P100 the
supplied PyTorch may not work; the notebook then tries a build that supports it and records both attempts.
