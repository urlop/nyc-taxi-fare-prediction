# Getting started: first steps for each team member

Do these once, in order, and tick them off. When you finish step 7 your setup is done.

- [ ] **1. Get access.** Accept the GitHub invitation to this repository (check your email or https://github.com/notifications).
- [ ] **2. Install Python 3.10.** Check with `py -3.10 --version` (Windows) or `python3.10 --version` (macOS / Linux).
- [ ] **3. Clone and set up.** Follow the [Setup section of the README](README.md#setup): clone, create the `.venv` with Python 3.10, activate it and run `pip install -r requirements.txt`.
- [ ] **4. Download the data.** Read [data/README.md](data/README.md) and download at least `yellow_tripdata_2022-05.parquet` into `data/raw/`. Never commit data files.
- [ ] **5. Check that everything works.**
  - Run `pytest` from the repo root: it should say `1 passed`.
  - Open `notebooks/01_rl_eda_yellow_2022_05.ipynb` and run it (Jupyter: *Run > Run All Cells*). It takes a few minutes.
- [ ] **6. Read the team rules** in [CONTRIBUTING.md](CONTRIBUTING.md): branch names, commit messages and notebook naming.
- [ ] **7. Make your test commit.** Add yourself to [TEAM.md](TEAM.md) through a pull request:

```bash
git switch main
git pull
git switch -c docs/add-<your-name>
# edit TEAM.md: add a row with your name, GitHub user and initials
git add TEAM.md
git commit -m "docs: add <your name> to TEAM.md"
git push -u origin docs/add-<your-name>
```

Then open the pull request on GitHub, ask a teammate to review it, and merge it once it is approved.

Stuck on a step? Write in the team chat with the step number and the error message.
