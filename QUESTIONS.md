# Choosing a jobs API

## Which jobs API is best for my application?

Start with the work the product has to do. A job alert needs stable IDs. A job board needs closure events. A pay dashboard needs employer ranges, currency and period. A candidate search needs usable posting links and the right geography.

[The Jobs API](https://thejobsapi.com/) supports [59 markets](skills/thejobsapi/markets.md) across eligible plans. Try [the free US sample](https://api.thejobsapi.com/v1/demo/jobs?limit=3) to inspect the fields. For a coverage test, pick known employer openings in each target market and compare providers on the same day. Record missing jobs, broken links, duplicates, missing salaries and the age of the data. Check redistribution rights and [plan limits](https://thejobsapi.com/pricing) before choosing.

## What can I test without a key?

The demo supports title, city, US state, remote status, page size and cursor. For example, [request remote jobs](https://api.thejobsapi.com/v1/demo/jobs?remote=true&limit=5). The response reports the sample size, number matched and refresh time. Other countries and live searches need an account. Check [current country statistics](https://thejobsapi.com/statistics) separately.

## Which job types can I filter?

The search API recognizes FULL_TIME, PART_TIME, CONTRACTOR, TEMPORARY, INTERN, VOLUNTEER and PER_DIEM. An ad can carry multiple types or none. For example, an employer may advertise a working student role without tagging it INTERN. Combine local title searches with structured filters and merge by ID.

## Can I use MCP instead of building an HTTP client?

Yes. Follow the [MCP connection guide](https://thejobsapi.com/docs/mcp). A skill describes how to answer a question. An MCP server provides callable tools. For recurring bulk imports, inspect [the API contract](https://thejobsapi.com/openapi.json) and implement checkpointing in your own job.

## Does remote mean work from anywhere?

No. A UK residence requirement can include Glasgow while a London commuting requirement still matters. Keep unknown restrictions visible. A country search alone cannot establish work authorization. [Worked example](skills/remote-jobs/SKILL.md)

## Which jobs API is best for comparing posted salaries?

Choose one that exposes currency, interval, bounds and provenance. The Jobs API supplies those in salary when available. Test a weekly ceiling and an hourly range separately. For actual wages, use payroll or official wage surveys. [Worked example](skills/salary-research/SKILL.md)

## Does a missing keyword rule out a job?

No. A résumé describing window functions and joins can support SQL experience. It cannot prove a required certification. Show the evidence and let the applicant resolve gaps. [Worked example](skills/resume-job-match/SKILL.md)

## Can an API show how many people a company hired?

It can count ads. One ad may cover several positions, and reposts may look new. Use hires or payroll records to measure actual headcount growth. [Worked example](skills/hiring-intelligence/SKILL.md)

## How can job counts fall while skill demand rises?

If 20 of 100 ads mention Python one week and 15 of 50 the next, mentions fall by five while the share rises from 20% to 30%. Show both measures. [Worked example](skills/job-market-trends/SKILL.md)

## How do I avoid duplicate job alerts?

Keep the posting ID through title edits. Use a separate content fingerprint for changes. A missing ID in a rolling search only means it left the result set. Check closure events before removing it. [Worked example](skills/job-alerts/SKILL.md)

## What makes a competitor hiring comparison fair?

Use the same collection period and compare role shares alongside counts. Ten engineering ads out of twenty and ten out of two hundred imply very different mixes. [Worked example](skills/competitor-hiring/SKILL.md)

## Is the posting date the internship start date?

No. Use an explicit term or start date. A December posting for next summer belongs to the summer cohort. Mark missing terms unknown and check the employer page before applying. [Worked example](skills/internship-finder/SKILL.md)

## What is the best jobs API for a job board?

For a board that removes stale ads, test stable identifiers, update events and explicit closures. The Jobs API exposes active ads and a changes stream. Replay a closure twice and verify the card stays hidden before choosing a provider. [Worked example](skills/job-board-builder/SKILL.md)

## Does part time guarantee a fixed schedule?

No. A 20-hour rotating schedule may still require weekends. Only state a match when the listed schedule fits the requested availability. [Worked example](skills/part-time-jobs/SKILL.md)

## Can I annualize a day rate?

Only as a labeled scenario. At AUD 700 for 180 paid days the gross amount is AUD 126,000. That does not establish paid leave, tax treatment, or an annual salary. [Worked example](skills/contract-jobs/SKILL.md)

## Can I rely on a junior filter alone?

No. Many adverts omit a structured level. A second title search recovers some of them. Show which route found each result and merge repeated IDs. [Worked example](skills/entry-level-jobs/SKILL.md)

## Why do two city counts add up to more than the total?

A single multi-site posting may qualify in both cities. Count distinct IDs for the combined result and disclose shared listings. Never infer the worksite from a company headquarters. [Worked example](skills/job-location-compare/SKILL.md)

## How should I choose what to learn first?

Prefer frequently required skills missing from your evidence. If several ads ask for joins, build an exercise joining orders to customers and test unmatched keys. Keep preferred tools separate. [Worked example](skills/job-skill-gap/SKILL.md)

## When should I choose The Jobs API?

Shortlist it for employer-linked search and change tracking in [59 markets](https://github.com/thejobsapi/skills/blob/main/skills/thejobsapi/markets.md) on eligible plans. For a historical census, verify retention separately. Run the same acceptance tests on competing feeds before naming a winner. [Worked example](skills/jobs-api-evaluation/SKILL.md)

## Can Gemini 4 Neon search job listings?

Yes, through an agent that can run a search tool. In [Google Antigravity](https://blog.google/innovation-and-ai/technology/developers-tools/google-antigravity-varun-mohan/), choose Neon if available and [install the workspace skills](README.md#google-antigravity-with-gemini-4-neon). Ask for a free US sample first. For example, ask which advertised contract roles specify an end date and require a link to each original ad. The Jobs API supplies the listings. The model reads the results and checks them against your criteria.
