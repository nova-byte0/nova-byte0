<p><img src="assets/banner.svg" width="100%" alt="Nova Perry. Production support, moving into software engineering."></p>

Coding feels like solving a puzzle to me, and the best part is when I finally get to see my logic work. I also have a personal rule that if I have to do a task more than 3 times, it should be automated in some way. I work in production support, so that comes up a lot.

I'm moving into software engineering, and I'm working on my B.S. and M.S. at WGU with a concentration in domain-driven design.

## Projects

### [Swale](https://github.com/nova-byte0/Swale)

A suite of tools for building and checking D365 import files. It's my way of showing off all the hard work I put into the tools I built for work, without exposing company data or practices. The company is made up and so is the data.

A weekly workbook is what inspired it. The mapping was repetitive, patterned work that seemed like it could be automated well without much risk or failure.

<p><img src="assets/suite.svg" width="100%" alt="Swale's tools: weekly updates, status transfers, barcode swaps, vendor images, active SKUs and undo."></p>

I wanted the repo to look representative of how the actual coding went back and forth with Claude Code, so it has individual [PRs](https://github.com/nova-byte0/Swale/pulls?q=is%3Apr), [releases](https://github.com/nova-byte0/Swale/releases), versions and [issues](https://github.com/nova-byte0/Swale/issues?q=is%3Aissue).

<!-- releases:start -->
| Release | What shipped | What changed after |
| --- | --- | --- |
| [v0.11](https://github.com/nova-byte0/Swale/releases/tag/v0.11.0)<br>**Barcode swap** | Barcode swap tab that builds the files to move a barcode to the right SKU<br>Safety check that reads the swap files back and blocks on any failure | [v0.11.1](https://github.com/nova-byte0/Swale/releases/tag/v0.11.1) A barcode can no longer scan at two sizes of one SKU |
| [v0.10](https://github.com/nova-byte0/Swale/releases/tag/v0.10.0)<br>**Active SKUs** | Active SKUs tab that finds SKUs missing from the active list and builds the file for them |  |
| [v0.9](https://github.com/nova-byte0/Swale/releases/tag/v0.9.0)<br>**Undo and verify** | Rollback snapshot of current values<br>On-hand baseline before a transfer |  |

<!-- releases:end -->

### [Weekly birds](birds/rotate.py)

The script that changes the birds on this page every Monday. If a bird is missing its photo or credit, it gets skipped.

## What I work with

<p><img src="assets/skills.svg" width="100%" alt="Python, SQL and PowerShell first, then Dynamics 365 F&amp;O, Azure Data Factory, Azure, Docker, Linux, Azure DevOps Pipelines, Git, JavaScript, TypeScript and Java."></p>

## This week at the feeder

I love way too many birds to pick a favorite, so three new ones show up here every Monday.

<!-- birds:start -->
<table>
<tr>
<td align="center" width="33%"><img src="birds/photos/common-raven.jpg" width="240" alt="Common Raven"></td>
<td align="center" width="33%"><img src="birds/photos/lilac-breasted-roller.jpg" width="240" alt="Lilac-breasted Roller"></td>
<td align="center" width="33%"><img src="birds/photos/long-eared-owl.jpg" width="240" alt="Long-eared Owl"></td>
</tr>
<tr>
<td align="center"><b>Common Raven</b><br><sub>Photo by <a href="https://www.inaturalist.org/observations/257775413">cello caruso-turiello</a>, CC BY 4.0</sub></td>
<td align="center"><b>Lilac-breasted Roller</b><br><sub>Photo by <a href="https://www.inaturalist.org/observations/171954676">Tony Eales</a>, CC BY-SA 4.0</sub></td>
<td align="center"><b>Long-eared Owl</b><br><sub>Photo by <a href="https://www.inaturalist.org/observations/35819512">Dean Hester</a>, CC BY 4.0</sub></td>
</tr>
</table>
<!-- birds:end -->

## How I work with AI

I use AI as a tool. It should not replace human orchestration or decision making, only inform and produce results I can verify.

<p><img src="assets/workflow.svg" width="100%" alt="A request becomes an FDD that I work out with Claude, then issues with clear gates. Claude Code builds each one on a branch, GitHub Actions runs the tests, I test it in a sandbox, then merge and tag it. Anything that fails goes back to Claude Code."></p>

- **The design comes first.** Claude and I go back and forth until we have a full FDD, broken into smaller blocks with clear acceptance gates. I think it helps avoid slop and spaghetti code.
- **I test it myself.** I pull each PR to my local PC and test it in a sandbox against known good inputs and outputs for each job the code touches.
- **Sometimes we both miss something.** There's a D365 job that posts without an error even if you run it backwards, and we didn't protect against that early enough. We went back and hardened the code together, and now [Swale writes out the exact settings](https://github.com/nova-byte0/Swale/blob/main/src/jobs/transfers/status_change.py) before you run it.

<sub>[LinkedIn](https://www.linkedin.com/in/nova-byte)</sub>
