# Contributing

## Branches

- `main` is protected: nobody pushes to it directly.
- Create a branch from an up-to-date `main` for each piece of work:

| Prefix | Use | Example |
|---|---|---|
| `feature/<short-name>` | New code, notebooks or models | `feature/fare-baseline` |
| `fix/<short-name>` | Bug fixes | `fix/negative-fares` |
| `docs/<short-name>` | Documentation only | `docs/data-readme` |

Use lowercase and hyphens in `<short-name>`.

- Merge into `main` through a **pull request with at least 1 approving review**.
- Delete the branch after the merge.

```bash
git switch main
git pull
git switch -c feature/fare-baseline
# ... work, commit ...
git push -u origin feature/fare-baseline
# then open a pull request on GitHub
```

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>: <what the commit does, imperative, max 72 characters>
```

| Type | When |
|---|---|
| `feat:` | New feature, model, notebook or script |
| `fix:` | Bug fix |
| `docs:` | Documentation only |
| `refactor:` | Code change that does not change behavior |
| `test:` | Adding or fixing tests |
| `chore:` | Maintenance: dependencies, config, folder structure |

Write in the imperative ("add", not "added"), keep the first line under 72 characters, and add a body after a blank line if more context helps.

Examples:

```
feat: add linear regression baseline for fare
fix: drop trips with negative fare_amount
docs: explain how to download 2022 TLC data
```

## Notebooks

- Name them `NN_initials_topic.ipynb`, for example `02_rl_fare_baseline.ipynb` (NN = order, initials = author, topic in snake_case).
- **Clear outputs before committing** (Jupyter: *Edit > Clear All Outputs*). Outputs make diffs and the repo heavy.
- Reusable code (cleaning, features, training) goes to `src/`, not only to notebooks.

## Data

Never commit data files. Put them in `data/raw/` or `data/processed/`; `.gitignore` already excludes them. See [data/README.md](data/README.md).

## Tests

Run `pytest` from the repo root before opening a pull request.
