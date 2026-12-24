# Two-minute engineering demonstration

Terminal only, in the project folder. Run it once beforehand. No live timing: a busy laptop would make it meaningless.

**0:00, the question.** "When is a GPU the right choice, if every answer has to be equally accurate? This is an independent project on generic equations, built with a lot of AI help."

**0:15, evidence first.** `.venv/bin/python -m aerocompute claims`
"These 25 headline numbers are recomputed from tamper-evident logs. Some are failures. A finish-time range that aimed to hold 18 times in 20 held only 10."

**0:40, algorithm before processor.** Open `reports/m1-v1b/report.md`, section *Workloads*.
"Same 3D problem, same accuracy. Count the set-up, and a simple CPU method wins. Leave it out, and PETSc's multigrid wins, which matters if you can reuse the set-up. My laptop's GPU wins neither."

**1:05, precision.** Section *thermal1*.
"This is a published heat-conduction matrix. My single-precision solver misses the target by a factor of 17, so it is logged as failed and never ranked."

**1:20, planning real work.** `.venv/bin/python -m aerocompute --log results/m1-v1b.jsonl plan configs/batch_example.json`
"It places jobs using times measured under load and compares with the proven optimum. It gives a range, and right below it says how often that range held in testing: 10 times out of 20. So I would trust the placement, not the range."

**1:50, limits.** "One laptop, small problems, and no GPU multigrid. The next NVIDIA run has to test the threaded direct solver, which may well beat the T4."

## Likely questions

* *Did you write this?* "AI wrote most of the code. I set the question and the rules, and I can take you through any part you choose." **Only say the last part once it is true.** Use the [study guide](STUDY_GUIDE.md).
* *Does it help us?* "I can't know; I have no knowledge of your systems. The method transfers: fix accuracy, use a strong baseline, time under load, and test predictions on unseen work."
* *Why PETSc?* "It is an established solver I did not write, so it checks my answers and stops me comparing against a weak baseline."
* *Why not a GPU multigrid?* "Not done. It is the most important missing comparison."

The dashboard (`.venv/bin/streamlit run app.py`) shows the earlier 2D and flow results.
