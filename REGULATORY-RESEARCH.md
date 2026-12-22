# Regulatory research (read 22 December 2026)

## Sources
1. FIA 2027 Formula 1 Regulations, Section F [Operational], **Issue 02**, dated and WMSC-approved **10 December 2026**, status PUBLISHED.
   <https://www.fia.com/system/files/documents/fia_2027_f1_regulations_-_section_f_operational_-_iss_02_-_2026-12-10.pdf>
   Local copy (not committed): `docs/regulation/`, SHA-256 `c0192c067f7f5b47dc37e3c1de28598f93151487a73cdfaf4dadc73342d97ed8`.
2. FIA announcement, World Motor Sport Council:
   <https://www.fia.com/news/rally-super-licences-and-new-era-v8s-formula-1-confirmed-final-fia-world-motor-sport-council>
   Says the revised Aerodynamic Testing Restrictions take effect in 2028 and permit GPU as well as CPU computing for CFD.

Page numbers below are PDF pages of source 1. Appendix F2 (from p.47) **replaces Article F4 entirely for 2028**, so the same article number means different things in the 2027 body and in the appendix.

## Findings

| Ref | Where | What it says (paraphrased) | Status | Feature it motivated |
|---|---|---|---|---|
| 2027 body, F4.4 RCFD rules (closing paragraph before F4.4.2) | p.13 | Solver operations run only on declared, homogeneous CPU cores and may not be offloaded. Regulation allowing GPU cores is to be introduced from 1 Jan 2028 | Approved, 2027 rule | CPU baseline is a first-class, useful mode |
| 2027 body, F4.4.4 | p.14 | 2027 compute is metered in core-hours scaled by clock (MAUh) | Approved, 2027 rule | Not implemented |
| App. F2 F4.7.1-2 | p.58-59 | Computation using a geometrically resolved representation for aerodynamic development is restricted (RDAD) and must run on the Nominated Compute Resource | Approved for 2028 | Context only |
| App. F2 F4.7.3 | p.59 | The same limits apply to such work done by associated entities whose results reach the team | Approved for 2028 | Stated boundary: this project offers no route around limits |
| App. F2 F4.7.4 | p.59-60 | "Execution" includes AI, ML, reduced-order and surrogate aerodynamic predictors; Cat. 1 (physics) and Cat. 2 (abstract), hybrids count as Cat. 1 | Approved for 2028 | Not used; no surrogate is built |
| App. F2 F4.7.5 | p.60-61 | Exemptions include software and workflow development that is not itself an Execution | Approved for 2028 | Read as context. No claim that this project is exempt: that is for teams and the FIA |
| App. F2, green note by F4.7.5 | p.61 | A proposed exemption for general-purpose large language models was left out, "to be further revised and subsequently approved". Green text is non-binding | **Unresolved** | None |
| App. F2 F4.9.1-3 | p.64-65 | The Nominated Compute Resource covers compute, storage and networking; DPUs include CPUs and GPUs; declarations need counts and datasheets | Approved for 2028 | Hardware inventory with kind, count, memory, TDP |
| App. F2 F4.10.7 | p.68 | The FIA issues a TDP List each period; only listed processors may be used | Approved for 2028; **the list itself is not in this document** | Inventory entries are hypothetical and labelled so |
| App. F2 F4.10.8 | p.68-69 | TTDP = sum(TDP CPU) + Y x sum(TDP non-CPU) <= X, over installed hardware; X = 125 kW, Y = 1.0 for 2028 and 2030 | Approved for 2028 | Optimiser constraint, with `cap_w` and `y` configurable |

## What this means, and what it does not
* The limit is on **nameplate thermal design power of installed processors**, not on measured electricity, and not on how long they run.
* It is not the only limit: F4.10.1 separately limits the number of geometries, and F4.7/F4.9 impose classification, declaration and reporting duties. 125 kW is not an unlimited CFD allowance.
* The FIA can amend the rules (F4.10.6). Check the current issue before relying on anything here.
* This project uses the **shape** of the F4.10.8 inequality as an engineering constraint. It is not FIA-approved, not a compliance tool, and no result here says anything about what any team may or may not do.

## Not verified
* Later issues or FIA documents (FIA-F1-DOC, TDP List) referenced by the regulation were not obtained.
* Only the articles above were read closely, not the whole 71-page section.
