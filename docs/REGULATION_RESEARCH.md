# Regulation and source research

Read on 22 December 2026. Page numbers are PDF pages. Paraphrased unless in quotation marks.

## Primary sources

| # | Document | Status |
|---|---|---|
| R1 | [FIA 2027 F1 Regulations, Section F (Operational), Issue 02](https://www.fia.com/system/files/documents/fia_2027_f1_regulations_-_section_f_operational_-_iss_02_-_2026-12-10.pdf), 10 December 2026, 71 pages, "PUBLISHED", approved by the World Motor Sport Council the same day | Read. SHA-256 `c0192c06…d97ed8`. Not redistributed here |
| R2 | [FIA regulations listing](https://www.fia.com/regulation/category/110) | Checked 22 December 2026: Issue 02 is the newest 2027 Section F. No separate 2028 Section F is listed |
| R3 | [FIA World Motor Sport Council announcement](https://www.fia.com/news/rally-super-licences-and-new-era-v8s-formula-1-confirmed-final-fia-world-motor-sport-council) | Read. "revised Aerodynamic Testing Restrictions, which take effect in 2028. They permit Graphics Processing Unit (GPU) as well as Central Processing Unit (CPU) computing", and early approval "gives teams sufficient lead time to plan their hardware investment" |

R1 holds two versions of Article F4. The **body** applies in 2027. **Appendix F2** (from p. 47) says "Article F4 will be entirely replaced" for 2028. The same number can mean different things: F4.4 is CFD in the 2027 body and wind-tunnel testing in the 2028 text.

## The two claims to verify

**"GPUs are allowed from 1 January 2028": confirmed.**
2027 body, F4.4.1, p. 13: solver operations must run only on declared CPU cores, and "From 1 January 2028 onwards, regulation will be introduced that will allow the use of GPU cores." The 2028 text delivers this: F4.9.2 (p. 64) defines Digital Processing Units as "including but not limited to CPUs and GPUs". F4.10.3 (p. 67) also treats 1 January 2028 as the changeover.

**"125 kW combined rated TDP": confirmed, with conditions.**
F4.10.8, p. 68-69: TTDP = Σ TDP(CPU) + Y · Σ TDP(non-CPU) ≤ X, with X = 125 kW and Y = 1.0. The table has rows for 2028 and 2030 only. There is no 2029 row, and the "Changes for 2029" section says "None", so I read 2029 as carrying on from 2028. That is my reading, not a quoted rule.

* It counts processors **installed** in the Nominated Compute Resource. The formula has no term for use, so an idle device counts
  the same as a busy one. `check_inventory` in `scheduler.py` tests this.
* Values come from an FIA list issued each period, and only listed processors may be used (F4.10.7, p. 68). I did not find that list published.
* The other hardware in the resource (storage, network) is declared but is not in the sum.

## What changes for an engineer

| | 2027 body | 2028 text (Appendix F2) |
|---|---|---|
| Processors | CPU cores only, "homogeneous processing units" (F4.4.1, p. 13) | Any listed CPU, GPU or other processor (F4.9.2, F4.10.7). The word "homogeneous" does not appear |
| Compute limit | Metered use: 6 million allocation-unit hours per period at C = 100% (F4.4.4 p. 14, F4.6.1 p. 17) | Installed rating: 125 kW (F4.10.8). I found no core-hour, kWh or measured-power limit in the 2028 text |
| Scaled by championship position | Yes, coefficient C from 70% to 115% | C scales wind-tunnel and geometry limits (F4.10.1, p. 67). No scaling of the 125 kW is stated |
| New geometries per period | 2000 × C | 2000 × C (F4.10.1) |
| Changing the hardware | New declaration within a month (F4.4.3) | At most one change of nominated processors in any three months, with exceptions (F4.9.5, p. 65) |

**My inference, which motivates this project:** under a core-hour meter, the aim is to spend fewer core-hours per result. Under an installed-rating cap, idle hardware costs as much budget as busy hardware. The questions become which processors to nominate, a decision that is slow to reverse, and how to keep them productively busy. Hence two separate decisions in the scheduler: inventory and dispatch.

## Four quantities that must not be confused

| Quantity | Meaning | In this project |
|---|---|---|
| Rated TDP | Datasheet thermal design figure, in watts | The scheduler's budget, on invented devices |
| Measured power | What the machine draws, in watts | **Unavailable**: no validated instrument here |
| Energy | Power over time, in joules | **Unavailable**, and never derived from TDP |
| Compute allocation | Metered use such as 2027's core-hours | Not modelled |

## Other restrictions that apply in 2028

125 kW is one limit among several. This list is not complete.

* **Geometry count.** Every new restricted geometry used in an Execution counts, however little compute it needs (F4.10.1-2).
* **AI and surrogates are inside the rules.** "Execution" covers machine learning, reduced-order and surrogate predictors (F4.7.4, p. 59-60). Mixed physics and data methods count as physics.
* **Work by associated entities counts** as if the team did it (F4.7.3, p. 59).
* **Hardware must be commercially available** to all teams (F4.9.1, p. 64) and run within published specifications (F4.9.3d, p. 65).
* **Audit and sanction.** The team must demonstrate compliance (F4.11.5), and overshooting a limit costs at least ten times the excess (F4.11.6, p. 70).
* **Open item.** A proposed exemption for general-purpose large language models was left out pending revision (note on p. 61).

F4.7.5 (p. 60-61) exempts some software development and two-dimensional work. I note it because my benchmarks are two-dimensional. I draw no conclusion about what any team may do: that is for the FIA and the teams.

## Limits of this reading

* I am a software engineer, not a regulatory adviser. This is a reading of one issue; the FIA can amend it (F4.10.6).
* Several cross-references in the PDF appear as "0" because of a formatting fault, so some links between articles are inferred.
* The separate FIA documents (FIA-F1-DOC, TDP List) were not obtained.
* The scheduler borrows only the *form* of the F4.10.8 inequality. It is not a compliance tool.

## Numerical and computing sources

| Topic | Source | How checked |
|---|---|---|
| Cavity flow, primary reference at Re = 100 | Botella & Peyret (1998), [doi:10.1016/S0045-7930(98)00002-4](https://doi.org/10.1016/S0045-7930(98)00002-4) | Values read from Table 1 of [Khalid et al. (2025)](https://journal.ump.edu.my/jmes/article/download/11550/3632/50165), not from the 1998 paper |
| Cavity flow, classic tables | Ghia, Ghia & Shin (1982), [doi:10.1016/0021-9991(82)90058-4](https://doi.org/10.1016/0021-9991(82)90058-4) | Values read from [two](https://gist.github.com/ivan-pi/3e9326d18a366ffe6a8e5bfda6353219) [public transcriptions](https://gist.github.com/ivan-pi/caa6c6737d36a9140fbcf2ea59c78b3c), not from the paper |
| Grid convergence index, safety factor 1.25 on three grids | [NASA Glenn tutorial](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) | Page read |
| GPU timing needs synchronisation | [PyTorch CUDA notes](https://docs.pytorch.org/docs/2.16/notes/cuda.html): "time measurements without synchronizations are not accurate"; [torch.mps.synchronize](https://docs.pytorch.org/docs/2.16/generated/torch.mps.synchronize.html) | Pages read |
| Multigrid theory | Briggs, Henson & McCormick, *A Multigrid Tutorial*, 2nd ed., SIAM (2000) | **Not opened.** The rate is measured here, not quoted |
| Benchmark reporting | Hoefler & Belli (2015), [doi:10.1145/2807591.2807644](https://doi.org/10.1145/2807591.2807644) | **Abstract only** |

### A point about the 1982 tables
At Re = 100, my results move *away* from Ghia's u-velocity minimum (−0.21090) as the grid is refined and towards the spectral value (−0.21404). I therefore use the spectral extrema as the reference and Ghia's tables as a secondary check. Ghia's v-velocity entry at x = 0.9063 for Re = 400 is marked "probably wrong" in the transcription and is left out.

## Who did what
Two Claude Haiku agents searched for sources. Claude Opus re-read the FIA text and re-checked every source marked as read. The agents missed R3 and could not confirm several numerical sources; those were found or dropped afterwards.
