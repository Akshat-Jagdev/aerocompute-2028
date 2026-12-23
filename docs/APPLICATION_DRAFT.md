# DRAFT: speculative application (not sent)

**Before sending:**
- [ ] Work through the study guide until you can explain the project without notes.
- [x] Public repository authorised for recruiter sharing; project link filled in below.
- [ ] Check Ferrari's careers page for a suitable role and its required route. I have not checked for openings.
- [ ] Fill in the bracketed fields.

---

**Subject:** Graduate software engineer: a small study of CFD computing under the 2028 power limit

Dear [name or Scuderia Ferrari HP recruitment team],

I am a computer science graduate from India (B.Tech, VIT Bhopal, 2026), and I would like to be considered for a junior software role
supporting engineering or simulation teams.

The published 2028 rules cap the rated power of CFD processors and allow GPUs. I built an independent prototype to ask when a GPU is
worth its share of such a budget, if accuracy must not drop. It uses only generic equations and public documents.

On my laptop, the GPU brought little. At full accuracy it was slower on smaller grids and only tied on the largest. With a looser
single-precision target it won two of five grids, by at most 17% in any session. A better algorithm on
the same CPU gave a 21-fold gain over a basic one. My first schedules were also up to 2.9 times too optimistic, until I timed jobs under
realistic load. The flow solver agrees with a published reference solution.

On a cloud Tesla T4 the picture changed: at the same accuracy and a 2047 by 2047 grid, the GPU was 8.8 times as fast as the best iterative CPU solver.
It lost on small grids, and I have not yet compared it with a multi-threaded version of the direct CPU solver. The commit, machine and commands are recorded.

It is a small 2D study, not production CFD. I built it with substantial help from AI tools. The
question, the constraints and the decision to report an unflattering result were mine, and I would welcome questions about any part.

Before this, I completed a short software internship at Bhilai Steel Plant, where I built a Java and MySQL records system. I have also
built full-stack and IoT projects in JavaScript.

I would need a work permit for Italy and am willing to relocate.

Project: https://github.com/Akshat-Jagdev/aerocompute-2028
Portfolio: akshat-jagdev.github.io

Kind regards,
Akshat Jagdev
[phone] · [email]
