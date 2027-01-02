# The Jobs API skills

Search millions of active job postings from employer career sites. Find remote jobs you can do from your location, compare advertised salaries and go straight to the employer’s application page.

## What can you ask?

- **Job search** — Which remote engineering jobs let me work from Ontario? Show me the exact location requirements and application links.
- **Salary research** — What do Toronto employers offer for senior data analyst roles? Compare annual salary ranges and show how many postings leave pay out.
- **Hiring trends** — Which employers are hiring nurses in Berlin? Group openings by employer and link to the original postings.

[Connect your account](#connect-your-account) to search the full job database in the countries your plan covers, one country at a time. You can also analyze your own postings locally or try 500 US jobs free without a key. The free preview refreshes daily.

[The Jobs API](https://thejobsapi.com/) · [Search reference](https://thejobsapi.com/docs/jobs) · [MCP server](https://thejobsapi.com/docs/mcp) · [Questions about choosing a jobs API](QUESTIONS.md)

## Try a job search without an API key

<a href="https://suedeai.directory/thejobsapi/skills/thejobsapi/"><img src="https://suedeai.directory/thejobsapi/skills/thejobsapi/badge.svg" width="96" height="105" alt="Suede Skill Check for the job search skill"></a>

[Suede’s structural review of the search skill](https://suedeai.directory/thejobsapi/skills/thejobsapi/) covers its instructions and package layout. [View all 16 individual reports](https://suedeai.directory/thejobsapi/skills/).

Run these commands from a local copy of this repository. No account or dependencies beyond Python 3.10+ are required for the sample.

```sh
python3 skills/thejobsapi/scripts/search.py --remote --limit 5
python3 skills/thejobsapi/scripts/search.py --pages 5 --limit 100 > jobs.json
python3 skills/salary-research/scripts/pay.py < jobs.json
```

Check the refresh time and completeness before comparing results. The sample rotates daily. Each job links back to its employer. A sample can test a workflow but cannot establish local supply.

## Try a local comparison

From the repository root, use Python 3.10+ to check a fictional comparison or run the offline tests.

```sh
python3 skills/job-location-compare/scripts/analyze.py < skills/job-location-compare/assets/example.json
python3 -m unittest discover -s tests
```

The example returns two located ads, including one shared by Ottawa and Toronto. See the [workflow](skills/job-location-compare/references/workflow.md) for the input format. Each skill has its own `references/workflow.md` and `assets/`. The local analysis scripts take reviewed facts, so map the relevant evidence before running them. See the [changelog](CHANGELOG.md).

## Choose a skill

| Skill | When to use it |
|---|---|
| [thejobsapi](skills/thejobsapi) | Search by city, occupation, company, skill or contract type. |
| [remote-jobs](skills/remote-jobs) | Find remote jobs and check residency, time zone, travel and office requirements from the posting. |
| [salary-research](skills/salary-research) | Compare employer pay ranges by role, currency and pay period. Use for salary benchmarks or pay transparency audits. |
| [resume-job-match](skills/resume-job-match) | Compare a job seeker's own résumé with real listings locally, explain fit and identify missing evidence. |
| [hiring-intelligence](skills/hiring-intelligence) | Identify employers advertising a particular role and break down current openings by location and job family. |
| [job-market-trends](skills/job-market-trends) | Measure changes in job posting volume or skill share over comparable periods and flag coverage gaps. |
| [job-alerts](skills/job-alerts) | Build a saved search that reports newly seen openings without repeating old links or treating a sample rotation as a closure. |
| [competitor-hiring](skills/competitor-hiring) | Compare named employers' public job listings by department, location and seniority using matched search conditions. |
| [internship-finder](skills/internship-finder) | Find internships, placements, co-ops or working student roles by term, enrollment rules and application deadline. |
| [job-board-builder](skills/job-board-builder) | Design a jobs API import, search index, incremental updates and closure handling for a job board. |
| [part-time-jobs](skills/part-time-jobs) | Find part-time, per diem and temporary shifts that fit specific days, hours and availability. |
| [contract-jobs](skills/contract-jobs) | Compare contract, freelance and fixed-term openings by duration, rate basis and working conditions. |
| [entry-level-jobs](skills/entry-level-jobs) | Find entry-level jobs, graduate programmes and apprenticeships with realistic experience requirements. |
| [job-location-compare](skills/job-location-compare) | Compare the same occupation across cities or countries while preserving location precision, currencies and local title variants. |
| [job-skill-gap](skills/job-skill-gap) | Build a study plan by comparing a syllabus or personal skill inventory with recurring requirements in job descriptions. |
| [jobs-api-evaluation](skills/jobs-api-evaluation) | Select and test a jobs API for coverage, freshness, salary quality, integration cost and data completeness. |

## Install

### Skills CLI

```sh
npx skills add thejobsapi/skills --skill thejobsapi --skill salary-research
```

Choose another name from the table for a different task. Install the base search skill as well for JSON exports. See each folder for its example, filters and limitations.

### Claude Code

```text
/plugin marketplace add thejobsapi/skills
/plugin install thejobsapi@thejobsapi-skills
```

Try “Use my job postings to compare advertised salaries for registered nurses. Separate hourly rates from annual salaries and tell me how many jobs omit pay.”

### Cursor

To install in a Cursor project, run this from the project root and choose the skills to use.

```sh
npx skills add thejobsapi/skills --agent cursor --skill thejobsapi --skill job-board-builder
```

Try “Use the job board skill to design an import that survives duplicate closure events. Test the card mapping against the free US sample.”

### Google Antigravity with Gemini 4 Neon

Install the search and remote work skills from your project root.

```sh
npx skills add thejobsapi/skills --agent antigravity --skill thejobsapi --skill remote-jobs --copy
```

Open the project in [Google Antigravity](https://codelabs.developers.google.com/getting-started-google-antigravity). Select [Gemini 4 Neon](https://aistudio.google.com/models/neon) if your plan includes it, then start a new conversation.

> Use thejobsapi and remote-jobs to find three remote openings in the free US sample. For each one, link the employer posting and quote any state or time zone restriction. Mark eligibility unknown when the posting is silent.

To check the installation without a model session, run this from the same project.

```sh
python3 .agents/skills/thejobsapi/scripts/search.py --remote --limit 5 --text
```

The two skills live in the workspace. Selecting Neon in AI Studio alone does not install them. The demo covers US postings only. For an account search, choose a country and set THEJOBSAPI_KEY locally.

### Gemini CLI

Install the extension and check that the `thejobsapi` skill is enabled.

```sh
gemini extensions install https://github.com/thejobsapi/skills
gemini skills list
```

Start a new Gemini CLI session. With a [connected account](#connect-your-account), try this.

> Use thejobsapi with my account to find remote software engineering jobs in Canada. Which ones allow me to work from Toronto? Quote the location requirements, show any listed salary and link to each employer’s posting.

To try it without a key, ask for three remote jobs from the free US preview and check which states each employer accepts.

To remove the extension, run `gemini extensions uninstall thejobsapi`.

### Codex

From a terminal on macOS or Linux, clone the repository and copy the skill into your Codex skills directory.

```sh
git clone https://github.com/thejobsapi/skills.git thejobsapi-skills
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
test ! -e "$skills_dir/thejobsapi" && cp -R thejobsapi-skills/skills/thejobsapi "$skills_dir/"
```

If the folder already exists the command leaves it unchanged. Start a new Codex session and try one of these prompts.

> Use $thejobsapi with my connected account to find engineering jobs in San Diego that list a salary. Show the employer, pay range and application link.

> Use $thejobsapi to find engineering jobs in the free US preview. Show the employer, location and any advertised pay.

You can also run the same search directly.

```sh
python3 "$skills_dir/thejobsapi/scripts/search.py" --title engineer --limit 5
```

The sample covers a rotating subset of US postings. An empty result only tells you about that subset.

To add a specialty in Codex, copy its folder under the same skills directory, for example `cp -R thejobsapi-skills/skills/remote-jobs "$skills_dir/"` on a new installation.

## Connect your account

For a direct terminal search, set `THEJOBSAPI_KEY` in your local environment and review the filters and page limit before typing `yes`. Automated callers should use the [host session](skills/thejobsapi/README.md#host-approval). Keep the key out of prompts and source files. Authenticated searches use your [plan allowance](https://thejobsapi.com/pricing).

To run an account search directly from the terminal after following the Codex setup above, use the same shell session.

```sh
python3 "$skills_dir/thejobsapi/scripts/search.py" --account --country US --city "San Diego" --limit 5
```

The script sends one request to `api.thejobsapi.com` per page. Without `--account` it always uses the free sample and omits credentials. Use `--pages` for automatic pagination. Sample listings and counts allow up to ten pages. The CLI shows `has_more` for listings and keeps cursor values out of its output. Only public sample listings accept `--cursor-stdin`. For account continuations, keep `next_cursor` private and resume in the same approved host session. See the [search documentation](https://thejobsapi.com/docs/jobs) for details.

## Test

From the repository root, run `python3 -m unittest discover -s tests`. Tests use simulated responses and need no credentials.

## License

The [MIT License](LICENSE) covers the skills, scripts and documentation in this repository. Include the copyright and license notice when redistributing copies or substantial portions. Each skill folder includes a copy for standalone installation.

The license does not grant access to the hosted API or rights to redistribute job listings. See The [Jobs API](https://thejobsapi.com/) for service terms.
