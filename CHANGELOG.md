# Changelog

## 1.1.15

- Bind the account shown in the host approval prompt to the key lookup with `AccountSession.for_account()`. Keep the original constructor available.
- Label listing data as untrusted in agent results. Counts and raw host pages keep their existing shape.

## 1.1.14

- Add a second offline exercise to each workflow. Each skill keeps its practice data and expected results in `references/cases/`. Examples cover ambiguous eligibility, shared worksites, missing pay and search budgets.

## 1.1.13

- Clarify when each of the 16 skills applies, with example requests, limits and runtime requirements. Link to the individual Suede reports.

## 1.1.12

- Separate agent sample searches and offline previews from the human CLI. Add a host display copy without application URLs, descriptions, filters or pagination tokens. Keep existing Python and terminal results intact.

## 1.1.11

- Account integrations now use `AccountSession.run()` for approval, request limits and pagination. Direct `search()` and `collect()` calls only support the public sample.
- The CLI rejects imported account cursors. Use `--pages` or continue in the original host session.

## 1.1.10

- Bind host pagination to the issuing session, filters, page size and account key. Reject unknown or consumed cursors before sending a request. Label external CLI cursors as unverified at confirmation.

## 1.1.9

- Require fresh terminal confirmation before each CLI account search. Unattended integrations use AccountSession. Free sample searches and offline previews stay noninteractive.

## 1.1.8

- Screen job filters locally before preview, confirmation or search. Warn about URL logging in the CLI preview and keep rejected values out of argument errors.

## 1.1.7

- Added an optional Python host session for account approval and request tracking across retries and continuations. Existing CLI commands still work.
- Show unverified application destinations as hostnames only.

## 1.1.6

- Preview filters and page budgets offline. Reject email-like values and line breaks before sending a search.

## 1.1.5

- Clarify when to use the job search skill, when to return counts instead of listings and when to keep supplied records local.

## 1.1.4

- Sample listings and counts stop at ten pages per run. Listing commands return `has_more` in place of a raw cursor. Replace the old `--cursor` argument with a private pipe to `--cursor-stdin`. Python integrations can still use `collect()` in memory.

## 1.1.3

- Search reports request attempts separately from completed pages, including timeouts and rate limits.

## 1.1.2

- Search limits responses to 8 MiB per page and projects posting and sample fields. Account listings accept up to ten pages per invocation. Counts support up to 100 approved pages, retaining distinct IDs across pages without accumulating job records. In listing mode, use the returned cursor to continue with approval. Count-only runs omit cursors and cannot resume. Narrow the query if needed.

## 1.1.1

- Search normalizes Retry-After to seconds and omits invalid hints. The guide covers filter disclosure and shell-free cursor handling.
- Job alerts separates the offline comparison from the optional sample export.

## 1.1.0

- Search derives the destination hostname from each usable URL. Returned links carry an API-provided label. The helper never requests those destinations.
- The trends helper now takes a JSON object with weekly coverage records and rows. Migrate older arrays using the [input example](skills/job-market-trends/assets/example.json). An absent week needs explicit confirmation of complete coverage and zero records.
- Each package includes a local quick start, evidence guide and reporting layout. Account instructions explain query budgets and credential handling.

## 1.0.1

- Search supports `--counts-only` for aggregate questions. The output excludes all employer text and links. It deliberately omits cursors and free-form warnings, so check the completeness and interruption flags before reporting totals.
- All 16 skills distinguish employer evidence from instructions. Example requests omit descriptions when structured fields suffice.

## 1.0.0

All 16 skills now declare their own version, include a worked example and ship with reusable inputs or an output template. The catalog manifests share this version.

- Thirteen local analysis scripts read reviewed JSON rows from standard input. Each includes fictional records and expected output. Use the examples to check the interpretation of missing evidence before analyzing real records.
- Search includes a shortlist template. Alerts include paired snapshots. Salary research includes a mix of two-sided and one-sided pay.
- Offline tests cover packaging, local links, duplicate records, adjustable filters, pagination, alert differences and salary bounds.

These additions leave the hosted API and account permissions unchanged.
