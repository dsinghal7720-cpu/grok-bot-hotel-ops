# How I run a team of AI assistants for hotel operations work

*Every figure and hotel name in this document is sample data.*

**Deepak Singhal** · Dubai · Hotel operator and independent advisor
PMP · PMI-RMP · Lean Six Sigma Black Belt · AHLEI CHA · AWS Certified AI Practitioner

## The short version

I run a team of specialist AI assistants, built on Grok Bot, that help with the routine side of hotel management: daily and weekly reports, revenue briefs, project tracking, finance packs and research. Each assistant has its own job and its own written playbook. A coordinator passes work between them. Plain scripts do the checking and arithmetic. Anything that goes out does so only under an approval I have given.

The idea is simple. Let the assistants do the collecting, checking and first draft, and keep my time for the decisions.

## Who does what

| Role | Job |
|---|---|
| Coordinator | Takes my request, decides which specialist owns it, and reports back to me in a few lines. |
| Revenue specialist | Pulls the day's or week's reports, checks them, and drafts the revenue brief with its workings. |
| Review step | A second pass, and sometimes a second model, reads the draft against the source reports and lists anything that does not match. |
| IT and scripts | Looks after the machines, the scheduled jobs and the small scripts that do repeat checks. |
| Other specialists | Finance, projects, marketing, research and study support, each with its own playbook. |

The playbooks matter as much as the assistants. When I correct something, the correction goes into the playbook, so the assistants follow it next time.

## Four rules the team works by

**1. Scripts and cheaper models do the routine work.**
Counting files, adding up columns, comparing totals and reformatting are jobs for a script, not for an AI model. Light jobs can go to a smaller or local model. The stronger models are kept for the reading and judgement that needs them, such as reviewing a draft brief against its sources.

**2. Stop when an input is missing.**
Before any brief is drafted, the team checks the list of required reports. If even one is missing, the run stops and I am told which one. Nothing is drafted, reviewed or queued to send on partial data, unless I say myself that it can go ahead without that report. Another assistant passing on a message does not count as my approval.

**3. Check the numbers against each other.**
Totals from different reports are tied out: occupancy against rooms sold, ADR against revenue, segment totals against the daily total. A mismatch holds the work instead of letting it through.

**4. I decide what is allowed to go out.**
Recurring reports go only to recipients I have approved in advance. Anything new waits for my own yes. If a review step fails or only partly runs, the work is held and I am told.

## A worked example (sample data)

*Sample Seaside Hotel is made up. The figures below are sample data.*

Monday morning. I ask for the weekly revenue brief.

1. **Collect.** The revenue specialist gathers the required reports for business date 28 Dec 2026: the manager flash, the segment mix and the pickup report.
2. **Completeness gate.** A small script checks the list.

   | Required report | Found |
   |---|---|
   | Manager flash | Yes |
   | Segment mix | Yes |
   | Pickup | **No** |

   Result: **HOLD**. The pickup report is missing. No draft is started, and I get one line saying which report is missing.
3. **Fix.** The report is downloaded again and the gate runs a second time. All 3 required reports are present.
4. **Tie-out.** The script checks the figures.

   | Check | Manager flash | Calculated or summed | Result |
   |---|---|---|---|
   | Occupancy | 75.00% | 90 rooms sold / 120 available = 75.00% | OK |
   | ADR | 120.00 | 10,800 revenue / 90 rooms sold = 120.00 | OK |
   | RevPAR | 90.00 | 10,800 revenue / 120 available = 90.00 | OK |
   | Segment rooms | 90 | 25 + 40 + 15 + 10 = 90 | OK |
   | Segment revenue | 10,800 | 3,100 + 4,600 + 1,900 + 1,200 = 10,800 | OK |

   Result: **READY FOR REVIEW**.
5. **Draft and review.** The revenue specialist drafts the brief with its workings. The review step reads the draft against the source reports and flags anything that does not match.
6. **Delivery.** The finished brief goes into the ready-to-send folder and is delivered only to the people I approved for this report.

If step 4 had found that the segments added up to 88 rooms instead of 90, the result would have been HOLD, and the brief would have waited until the difference was explained.

## The small tool in this showcase

The completeness gate and tie-out check from the example is included as a small, standalone Python script with sample data and tests: [`tool/`](tool/README.md). It uses only the Python standard library, sends nothing anywhere, and ends with either READY FOR REVIEW or HOLD.
