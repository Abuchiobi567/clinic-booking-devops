# Community Clinic Appointment Booking – DevOps Component

CSY3056 Development Operations and Software Testing – AS1

This repository holds one small part of a larger **Community Clinic Appointment Booking System**:
the **booking rules component**. It decides whether an appointment request is accepted or rejected,
gives each accepted appointment a priority, and stops double booking.

The focus of this project is not the size of the application. It shows how a small Python component is
**managed in GitHub, tested automatically, built by Jenkins and packaged with Docker**.

---

## 1. What the component does

| Rule | Requirement |
|------|-------------|
| Patient ID | Must be a capital `P` followed by exactly 4 digits, e.g. `P0042`. IDs are pseudonymous – no names are stored. |
| Age | Whole number from 0 to 120. |
| Opening hours | Appointments start on the hour from 09:00 to 16:00 (the clinic closes at 17:00). |
| Booking window | From today up to 28 days ahead. Past dates are rejected. |
| Weekend closure | The clinic is closed on Saturday and Sunday (added test-first as change request CR-01). |
| Priority | `URGENT` if marked urgent; otherwise `PRIORITY` for under 5s and people aged 65+; otherwise `ROUTINE`. |
| Double booking | A time slot can only be booked once, and a patient can only have one appointment per day. |
| Cancellation | A cancelled slot becomes free again. |
| Logging | Every decision is logged (`INFO` for accepted, `WARNING` for rejected). Raw input is never written to the log. |

Invalid requests raise a `ValueError` with a short, clear reason.

---

## 2. Project structure

```
clinic-booking-devops/
├── src/
│   ├── booking_rules.py          # one function per business rule
│   ├── appointment_schedule.py   # applies the rules, stores bookings, logs decisions
│   └── booking_demo.py           # sample run that writes logs/booking.log and a summary
├── tests/
│   ├── conftest.py               # shared fixtures (fixed "today" date)
│   ├── unit/                     # tests for each rule (boundary values), random-input tests and the release script
│   └── integration/              # tests for multi-step workflows, metrics, the demo and random request sequences
├── scripts/
│   └── build_release.py          # creates the versioned release ZIP and checksum
├── Jenkinsfile                   # CI/CD pipeline (pipeline as code)
├── Dockerfile                    # container image that runs the tests
├── requirements.txt              # pinned Python dependencies
├── pytest.ini                    # pytest settings
└── VERSION                       # release version number
```

---

## 3. Requirements

- Python 3.11 or newer
- Git
- Docker Desktop (for the container steps)
- Jenkins (for the pipeline steps)

On Windows, use `python` instead of `python3`, and `venv\Scripts\activate` instead of `source venv/bin/activate`.

---

## 4. Run locally

```bash
# 1. Get the code
git clone <your-repository-url>
cd clinic-booking-devops

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install the pinned dependencies
python -m pip install -r requirements.txt

# 4. Run all tests
python -m pytest -v
```

Other useful commands:

```bash
python -m pytest tests/unit -v                                 # unit tests only
python -m pytest tests/integration -v                          # integration tests only
python -m pytest -m regression -v                              # tests that guard past bugs
python -m pytest --cov=src --cov-report=term-missing           # test coverage
python -m bandit -r src scripts -ll                            # security scan
python scripts/build_release.py                                # build dist/clinic-booking-<version>.zip
```

The suite has 112 tests and covers 100% of the code in `src`. Some of them use **Hypothesis**,
which creates hundreds of random inputs (dates, ages, hours, patient IDs and request sequences)
and checks that the rules always hold.
This found a real bug: a date that also had a time crashed the app. It is now rejected with a
clear reason (see builds #9 and #10 in `evidence/`).

---

## 5. Run with Docker

```bash
docker build -t clinic-booking:1.1.2 .
docker run --rm clinic-booking:1.1.2                          # run the tests
docker run --rm clinic-booking:1.1.2 python -m src.booking_demo   # run the demo
```

The container runs the full test suite inside a fixed Python 3.11 environment, as a non-root user.
It is set to UK time (`TZ=Europe/London`), so "today" is the clinic's date all year, including
summer time (BST).
The same result on every machine shows the build is reproducible.

---

## 6. Jenkins pipeline

Create a **Pipeline** job in Jenkins and set:

- **Definition:** Pipeline script from SCM
- **SCM:** Git, with this repository's URL
- **Branch Specifier:** `*/main`
- **Script Path:** `Jenkinsfile`

Click **Build Now** once. After that first run, Jenkins checks GitHub every 5 minutes
(`pollSCM` in the Jenkinsfile) and builds every new commit automatically. The pipeline runs these
stages in order:

| # | Stage | Purpose | Evidence |
|---|-------|---------|----------|
| 1 | Checkout | Get the code and Jenkinsfile from GitHub; read the version | Commit ID and version in console |
| 2 | Setup Environment | Fresh virtual environment with pinned dependencies | Python version in console |
| 3 | Unit Tests | Fast checks of each rule | `reports/unit-tests.xml`, Test Result page |
| 4 | Integration Tests | Checks that the rules and schedule work together | `reports/integration-tests.xml` |
| 5 | Coverage Gate | Fails the build if test coverage is below 90% | Coverage table in console |
| 6 | Security Scan | Bandit fails the build on medium/high security issues | Bandit summary in console |
| 7 | Package Release | Build the versioned ZIP and SHA-256 checksum | `dist/clinic-booking-<version>.zip` |
| 8 | Archive Release | Store the ZIP and checksum with the build | Build Artifacts on the build page |
| 9 | Docker Build and Run | Build a tagged image and run the tests inside it | `docker images` output in console |

If any stage fails, the later stages are skipped. This means **no release is packaged or archived
when a test fails**.

The Jenkinsfile uses `sh` for a macOS/Linux agent. For a Windows agent, replace `sh` with `bat`
and `venv/bin/python` with `venv\Scripts\python`.

---

## 7. Release and rollback

- Each successful build archives `clinic-booking-<version>.zip` and builds two image tags:
  `clinic-booking:<version>` and `clinic-booking:build-<number>`.
- To roll back, run the image tag or download the archived ZIP from the last good build:

```bash
docker run --rm clinic-booking:1.0.0 cat VERSION                 # previous version is still available
docker run --rm clinic-booking:1.0.0 python -m pytest -q         # and still passes its tests
```

  The rollback drill in `evidence/28-rollback-drill.png` shows a switch from 1.1.0 back to 1.0.0
  and forward again.
- Each ZIP has a `release-info.txt` with the version, Jenkins build number and Git commit, so any
  release can be traced back to the exact code that produced it.

---

## 8. Monitoring and logging

Run the demo to see the component working and the evidence it produces:

```bash
python -m src.booking_demo
```

The demo sends 12 sample requests (made-up patient IDs) through the component. It:

- writes every decision to the console and to `logs/booking.log` (`INFO` = accepted, `WARNING` = rejected),
- prints a summary: total requests, accepted, rejected, **rejection rate** and the reasons,
- writes an `ALERT` line if the rejection rate is above 30%.

The rejection rate works like the error-rate metric used in monitoring tools such as Prometheus and Grafana.
A sudden rise tells the team to read the log and find out which rule is rejecting the requests.

---

## 9. Security and privacy

- No passwords, tokens or real personal data are stored in this repository.
- Patient IDs are pseudonymous (`P0042`), not names.
- Logs record reasons only, never the raw input that was rejected.
- The Docker container runs as a non-root user.

---

## 10. Evidence

Screenshots of Jenkins builds, the archived release, Docker and the logs are in the `evidence/` folder.
