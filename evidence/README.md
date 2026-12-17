# Evidence

This folder holds the screenshots and logs that show the CI/CD workflow working.
Build numbers refer to the Jenkins job `clinic-booking-pipeline`.

## The story in fifteen builds

| Build | Result | What happened |
|-------|--------|---------------|
| #1 | Passed | First full pipeline run. Release `1.0.0` archived. |
| #2 | Failed | New tests for the weekend rule (CR-01) failed at Unit Tests, so every later stage was skipped and no release was made. |
| #3 | Passed | Weekend rule added. All 68 tests passed. |
| #4 | Passed | Pull request #1 merged. Release `1.1.0` archived with 75 tests passing. |
| #5 | Passed | Small pipeline fix: the release now records the Git commit it was built from. |
| #6 | Passed | 10 new tests for the release script (85 tests in total). Jenkins now checks GitHub every 5 minutes and builds new commits automatically. |
| #7 | Passed | Started automatically by Jenkins after a push to GitHub ("Started by an SCM change"). |
| #8 | Passed | More edge-case tests (month end, year end, leap day, hidden characters in IDs). |
| #9 | Failed | New tests found a real bug: a date that also had a time crashed the app with a `TypeError`. The build stopped at Unit Tests (1 failed, 83 passed) and no release was made. |
| #10 | Passed | Bug fixed: a date with a time is now rejected with a clear reason. 107 tests passed. Started automatically. |
| #11 | Passed | Version raised to `1.1.1` for the fix. Release `clinic-booking-1.1.1.zip` and Docker tag `1.1.1` made automatically. |
| #12 | Passed | Evidence for builds #9 to #11 added. Started automatically. |
| #13 | Passed | The Docker container now uses UK time, so "today" is the clinic's date in summer too. 2 new tests (109 in total). Release `1.1.2` made automatically. |
| #14 | Passed | Evidence for build #13 added. Started automatically. |
| #15 | Passed | 3 new tests for the demo (112 in total). Code coverage reached 100%. |

## Screenshots

| File | What it shows |
|------|---------------|
| 01-jenkins-build-1-stage-graph.png | Build #1: all 9 stages green |
| 02-jenkins-build-1-artifacts-1.0.0.png | Build #1: archived `clinic-booking-1.0.0.zip` and its checksum |
| 03-jenkins-build-2-failed-stage-graph.png | Build #2: Unit Tests failed, later stages skipped |
| 04-jenkins-build-2-console-saturday-failure.png | Build #2 log: Saturday booking was not rejected |
| 05-jenkins-build-2-console-sunday-failure.png | Build #2 log: Sunday booking was not rejected |
| 06-jenkins-build-2-summary-and-skipped-stages.png | Build #2 log: 2 failed, 55 passed, and the skipped stages |
| 07-jenkins-build-2-test-results-2-failed.png | Build #2 Tests page listing the 2 failed tests |
| 08-jenkins-build-2-no-release-archived.png | Build #2: no release ZIP was archived, so a broken version could not be shipped |
| 09-jenkins-build-3-fixed-stage-graph.png | Build #3: weekend rule added, all stages green again |
| 10-jenkins-build-3-test-results-68-passed.png | Build #3: 68 tests passed |
| 11-github-pull-request-open.png | Pull request #1 from `feature/booking-summary-metrics` with its description |
| 12-github-pull-request-commits-and-files.png | The pull request's 2 commits and 6 changed files |
| 13-github-pull-request-code-diff.png | Part of the code change reviewed in the pull request |
| 14-github-pull-request-merged.png | Pull request merged into `main` as merge commit `54f320b` |
| 15-jenkins-build-4-stage-graph.png | Build #4: all stages green for version 1.1.0 |
| 16-jenkins-build-4-artifacts-1.1.0.png | Build #4: archived `clinic-booking-1.1.0.zip`, checksum and test reports |
| 17-jenkins-build-4-test-results-75-passed.png | Build #4: 75 tests passed (57 unit, 18 integration) |
| 18-jenkins-coverage-gate-97-percent.png | Coverage Gate: 97.09% against a 90% minimum |
| 19-jenkins-security-scan-no-issues.png | Security Scan (Bandit): no issues found |
| 20-docker-container-tests-passing.png | All tests passing inside the Docker container |
| 21-docker-image-tags-and-success.png | Docker images tagged by version (`1.1.0`) and by build (`build-4`) |
| 22-jenkins-stages-builds-1-to-4.png | Stages view comparing builds #1 to #4: pass, fail, pass, pass |
| 23-monitoring-demo-log-and-alert.png | Demo run: every decision logged, summary metrics and the ALERT line |
| 24-release-checksum-before-commit-fix.png | Build #4 release: checksum OK, but the Git commit was recorded as `unknown` |
| 25-release-checksum-after-commit-fix.png | Build #5 release: checksum OK and Git commit `7a3475c` recorded |
| 26-jenkins-build-6-test-results-85-passed.png | Build #6: 85 tests passed, including 10 new tests for the release script |
| 27-jenkins-test-trend-and-git-polling.png | Test trend for builds #1 to #6 (the dip is failed build #2) and the Git Polling Log that starts builds automatically |
| 28-rollback-drill.png | Rollback drill: 1.1.0 running, roll back to the 1.0.0 image (68 tests pass, archived ZIP unchanged), then roll forward |
| 29-jenkins-build-7-started-automatically.png | Build #7: "Started by an SCM change", built automatically after a push to GitHub |
| 30-jenkins-stages-builds-1-to-7.png | Stages view for all builds: one deliberate failure (#2), then six passing builds |
| 31-jenkins-build-9-test-results-1-failed.png | Build #9 Tests page: the one failed test for a date with a time |
| 32-jenkins-build-9-console-datetime-crash.png | Build #9 log: the `TypeError` crash the new test found |
| 33-jenkins-build-10-fix-started-automatically.png | Build #10: started automatically by the fix commit `44c8e55` |
| 34-jenkins-build-10-test-results-107-passed.png | Build #10: all 107 tests passed |
| 35-jenkins-build-11-artifacts-1.1.1.png | Build #11: archived `clinic-booking-1.1.1.zip` and its checksum, started automatically |
| 36-jenkins-stages-builds-2-to-11.png | Stages view: two red builds (#2 and #9), each followed by a green fix |
| 37-jenkins-build-13-artifacts-1.1.2-uk-time.png | Build #13: archived `clinic-booking-1.1.2.zip` after the UK time fix, started automatically |
| 38-jenkins-stages-builds-4-to-13.png | Stages view for builds #4 to #13: only #9 failed, and every build since has passed |
| 39-jenkins-build-15-test-results-112-passed.png | Build #15: all 112 tests passed (86 unit, 26 integration) |
| 40-jenkins-build-15-all-stages-passed.png | Build #15: every stage passed, started automatically |
| 41-jenkins-coverage-gate-100-percent.png | Coverage Gate in build #15: 100% of the code in `src` tested (minimum 90%) |

## Logs

| File | What it shows |
|------|---------------|
| jenkins-build-2-console.txt | Full console log of the failed build #2 |
| jenkins-build-5-console.txt | Full console log of the successful build #5 |
| jenkins-build-9-console.txt | Full console log of the failed build #9 (the date-and-time crash) |
| booking.log | Log file written by the demo (`python -m src.booking_demo`) |
| git-commit-history.txt | Commit history, including the feature branch and the merge |
