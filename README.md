# ZeaLearn Performance Framework V21.2 Enterprise Stable

This version is designed for execution across different colleague machines where network speed, CPU, RAM and browser startup time may vary.

## Major improvements

* Adaptive `networkidle` waits with safe fallback
* 4 login attempts
* 4 course-open attempts
* Staggered browser login
* Staggered course search
* Stronger waits for slow My Courses page
* Smart video completion fallback
* Screenshots on failure
* Playwright trace on failure
* Executive dashboard
* Allure support

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
playwright install chromium
```

## Run single user first

```powershell
python -m pytest tests/test\_single\_user\_next\_driven\_performance.py -v -s --alluredir=allure-results
```

## Run 10 users

```powershell
python -m pytest tests/test\_10\_parallel\_users\_next\_driven\_performance.py -n 10 -v -s --alluredir=allure-results
```

## Clean run with report

Double-click:

```text
run\_scripts/run\_10\_users\_clean.bat
```

```

