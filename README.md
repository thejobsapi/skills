# The Jobs API for Codex and Gemini CLI

Search job titles, filter by city or remote status and follow links to the original listings. Start with the free US sample from The [Jobs API](https://thejobsapi.com/). The sample refreshes daily and works without a login or key.

## Install

The search script needs Python 3.10 or newer and uses only the standard library. Tested with Python 3.13, Codex CLI 0.153.2 and Gemini CLI 0.74.1.

### Gemini CLI

Install the extension and check that the `thejobsapi` skill is enabled.

```sh
gemini extensions install https://github.com/thejobsapi/skills
gemini skills list
```

Start a new Gemini CLI session and try this prompt.

> Use thejobsapi to find three jobs in San Diego from the free US sample. Include the original links.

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

> Use $thejobsapi to show three jobs from the free US sample with their original links.

> Use $thejobsapi to find sample engineering jobs and show the employer, location and any advertised pay.

You can also run the same search directly.

```sh
python3 "$skills_dir/thejobsapi/scripts/search.py" --title engineer --limit 5
```

The sample covers a rotating subset of US postings. An empty result only tells you about that subset.

## Connect your account

For full searches in either CLI, set `THEJOBSAPI_KEY` in your local environment and explicitly request account search. Keep the key out of prompts and source files. Authenticated searches use your [plan allowance](https://thejobsapi.com/pricing).

To run an account search directly from the terminal after following the Codex setup above, use the same shell session.

```sh
python3 "$skills_dir/thejobsapi/scripts/search.py" --account --country US --city "San Diego" --limit 5
```

The script sends one request to `api.thejobsapi.com` per page. Without `--account` it always uses the free sample and omits credentials. To continue a search, repeat the filters with `--cursor` and the returned `next_cursor`. See the [search documentation](https://thejobsapi.com/docs/jobs) for details.

## Test

From the repository root, run `python3 -m unittest discover -s tests`. Tests use simulated responses and need no credentials.
