# Three-person collaboration plan

Use one shared GitHub repository. Each member should make real, understandable contributions under their own Git identity. Commit history and pull requests should reflect the work that happened; do not create empty commits or attribute generated files to work a teammate did not perform.

## Agree on ownership

| Member | Suggested responsibility | Review partner | Actual name |
| --- | --- | --- | --- |
| 1 | API retrieval, cleaning, source verification, and refresh demonstration | Member 2 | Add name |
| 2 | Scoring, KPI definitions, analysis checks, and business findings | Member 3 | Add name |
| 3 | Dashboard usability, documentation, and presentation coordination | Member 1 | Add name |

Everyone should run the dashboard and understand the full data flow. These assignments are a starting point; record what people actually change. Since the rubric describes pairs, confirm that a three-member submission is acceptable.

## Set up the shared repository

1. Choose the shared repository and make all three members collaborators through GitHub **Settings → Collaborators** or the equivalent organization access settings.
2. Give the instructors access using their correct GitHub accounts and submit the repository URL through the course's required channel.
3. Decide whether the repository contains only this project or keeps it in a `fantasy_basketball` subfolder. Keep that layout consistent across machines.
4. Check `.gitignore`; exclude virtual environments, secrets, local caches, and generated personal snapshots. Never commit API credentials if a different source is added later.

The current workspace already belongs to a Git repository. Do not run `git init` inside this project folder. Verify the destination with `git remote -v` before pushing. If the existing remote is not the team repository, clone the team repository separately and copy the project into that checkout.

## Make and review a contribution

Run Git commands from the repository root. Replace the example URL and branch names with the real values. Start from a clean checkout or preserve your existing work before switching branches.

For a new teammate's checkout:

```powershell
git clone https://github.com/YOUR-TEAM/YOUR-REPOSITORY.git
cd YOUR-REPOSITORY
git switch -c feature/scoring-analysis
```

For an existing checkout with no uncommitted changes:

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/scoring-analysis
```

Make one focused change. Run the checks from the application folder, then review the exact files before committing. For a project kept in the `fantasy_basketball` subfolder, an example from the repository root is:

```powershell
git status --short
git diff -- fantasy_basketball/analytics.py
git add fantasy_basketball/analytics.py fantasy_basketball/tests/test_analytics.py
git diff --cached
git commit -m "Explain fantasy scoring and check sample calculations"
git push -u origin feature/scoring-analysis
```

Adjust paths if the application is at the repository root. Stage only files you intend to share; avoid `git add .` in a repository containing unrelated course work.

Open a pull request on GitHub from the feature branch into `main`. Describe the user-visible change and its validation. A teammate reviews the calculations or behavior, leaves useful feedback, and approves the final change. Merge using the team's chosen method. Each member can then update a clean checkout:

```powershell
git switch main
git pull --ff-only origin main
```

If a merge conflict appears, discuss the intended result with the teammate who changed that section, resolve the file, run the checks, and review the resolved diff before committing. Do not discard another person's work to make the conflict disappear.

## Useful contributions to make yourselves

- Check several real player box scores against the normalized table and document the result.
- Add a useful validation case for an actual data issue encountered.
- Improve a chart label or filter after a teammate tries the dashboard.
- Explain a finding using a chosen date range and the actual calculated values.
- Rehearse the setup on a second machine and fix unclear instructions.

Each change should improve the project and be understandable to its author. Before submitting, all members should be comfortable answering questions about the code they present.

## Contribution log

Fill in links after the work is completed.

| Date | Member | Actual change | Commit or pull request | Reviewer | Validation |
| --- | --- | --- | --- | --- | --- |
| Add date | Add name | Describe work | Add link | Add name | Describe check |
| Add date | Add name | Describe work | Add link | Add name | Describe check |
| Add date | Add name | Describe work | Add link | Add name | Describe check |

## Submission checklist

- [ ] All three members have repository access and their real names appear in the project documentation.
- [ ] Instructor access is granted and the shared repository URL is submitted.
- [ ] Actual commits and reviewed pull requests show each member's contributions.
- [ ] The dashboard runs on a second team member's machine.
- [ ] Automated checks pass, and a teammate has checked the displayed numbers against sample box scores.
- [ ] The source, selected dates, and any missing-data warnings are clear in the presentation.
- [ ] Everyone can explain the API request, custom function, KPI, and one chart.
- [ ] The team has rehearsed together using the presentation guide.
