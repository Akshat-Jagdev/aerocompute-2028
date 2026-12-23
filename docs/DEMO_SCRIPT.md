# Two-minute demo

Before you start: run `.venv/bin/streamlit run app.py`, select Apple M1 results, open the first tab, and close other apps. The main demo below uses the M1 log; the optional NVIDIA segment follows.

**0:00, title.**
"From 2028, Formula 1 teams may use GPUs for aerodynamic simulation, but the rated power of their installed processors is capped at
125 kilowatts. I wanted to know when a GPU is worth its share of that budget, if the answer has to stay just as accurate. This is an
independent project on generic equations, built with a lot of AI help."

**0:20, *CPU against GPU*.**
"Every solver here must reach the same accuracy before I time it. On my laptop the GPU loses on small grids and only ties on the
largest. The green line is a direct CPU solver, and it beats both, though it only works on simple boxes. These failures
are single precision running out of digits. Correcting it in double precision fixes them. With a looser target in single precision only, the GPU wins two of five grids, by 17% at most."

**0:50, *Accuracy*.**
"This is a real flow solver, for a box of fluid with a moving lid. The line is mine and the circles are published values. When I refine
the grid, my results converge to a published high-accuracy solution."

**1:10, *Schedules run on this machine*.**
"Here I ran the schedules for real. Orange is the prediction and blue is what happened. My first plans were almost three times too
optimistic, because I had timed jobs one at a time. The lower chart suggests why: large jobs compete for the same memory."

**1:35, *125 kW planner*.**
"This part is a model, with invented hardware. An accelerator rated at 700 watts must be more than 1.75 times faster than a 400 watt
CPU to break even in a large fleet. The gain drops quickly if some work has to stay on CPUs."

**1:50, *Audit trail*.**
"Handled Python failures are logged too. A separate GTX 960 log is now included, with its missing source provenance disclosed."

## Likely questions

* *So the GPU was useless?* On this machine, nearly: at full accuracy it never clearly won, and in single precision it won by 17% at most. A data-centre GPU has double precision and its own memory, and I
  have not tested one.
* *Did you write this?* "AI wrote most of the code. I set the question and the rules, and I can take you through any part you choose."
  **Only say the last part once it is true.** Use the [study guide](STUDY_GUIDE.md).
* *How does this help us?* "It may not directly. I know nothing about your systems. It shows how I approach a constrained problem and
  report a result I did not hope for."

## Optional NVIDIA comparison

Switch “Results measured on” to NVIDIA GTX 960. At 2047², point out both the 8.82× gain over iterative CPU
and the faster direct CPU DST result (493.38 versus 711.85 ms). Explain that an algorithm can matter more than
processor choice. This log has no reference-validation study or live scheduling measurements, so return to M1
for those tabs. The exact GTX source commit and CPU product name are missing; the next run should record both.
See [benchmark provenance](BENCHMARK_PROVENANCE.md).
