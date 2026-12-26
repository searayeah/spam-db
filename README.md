# spam-db

Weekly +7 blocklists for SpamBlocker, built from OlegLOM’s Yet Another Call Blocker database.

| Download | Inclusion rule |
| --- | --- |
| [spam.csv](https://github.com/searayeah/spam-db/releases/latest/download/spam.csv) | Negative votes exceed positive and neutral votes combined. |
| [spam_strict.csv](https://github.com/searayeah/spam-db/releases/latest/download/spam_strict.csv) | Same rule, with at least three negative votes. |

Both lists contain unique 11-digit numbers starting with `7`. Conflicting records are excluded.

## SpamBlocker

Choose one link. For fewer blocks based on one or two reports, use the strict list.
Schedule a weekly HTTP GET for Tuesday evening, then use **Parse CSV** to map
`Number` to `pattern` and **Import to Spam Database** to save the numbers.
Imports leave older entries in place. Clearing the database also removes manual
blocks and saved website results.

## Build

Set `FORK_SOURCE` to the full database ZIP URL as a GitHub Actions secret.
The workflow runs on Mondays at 06:15 UTC and keeps the three latest published releases.
To build locally, set the same environment variable and run

```sh
uv run python spam_db/create_database.py "$FORK_SOURCE" sia_fork fork.csv
```

The full `fork.csv` and its sample stay local. Only the two blocklists are published.
