# Run on Windows 11 — exact commands

No Docker. You need Python 3.10 or newer installed from python.org
(tick **"Add python.exe to PATH"** during install).

## Step 0 — Extract the zip (important)

1. If you already have an old `marketing-campaign-roi` folder from a
   previous extract, **delete that old folder first**. Extracting over the
   top mixes old and new files and causes confusing errors.
2. Right-click `marketing-campaign-roi.zip` → **Extract All…** → extract
   to e.g. `C:\CV_projects\`.
3. You should now have `C:\CV_projects\marketing-campaign-roi\` containing
   `analysis.py`, `README.md`, `data\`, `outputs\`, `images\`, etc.

## Step 1 — Open PowerShell in the project folder

Open the `marketing-campaign-roi` folder in File Explorer, click the
address bar, type `powershell`, press Enter. Then verify you are in the
right place:

```powershell
dir
```

You must see `analysis.py` and `requirements.txt` in the list. If not,
you are in the wrong folder — fix that before continuing.

## Step 2 — Create and activate a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Your prompt should now start with `(.venv)`.

If PowerShell blocks the activation script with an execution-policy error,
run this once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.venv\Scripts\Activate.ps1
```

## Step 3 — Install dependencies

```powershell
pip install -r requirements.txt
```

## Step 4 — Run the analysis

```powershell
python analysis.py
```

Expected output ends with the headline results (R-squared 0.5613,
Instagram 7.04, newspaper flagged unreliable) and
`Outputs written to outputs/ and images/. Done.`

## Step 5 — Verify the outputs regenerated

```powershell
dir outputs
dir images
type outputs\kpi_summary.json
```

You should see 9 CSVs + `kpi_summary.json` in `outputs\` and 5 PNG charts
in `images\`, with today's timestamp.

## Troubleshooting

| Problem | Fix |
|---|---|
| `py` is not recognised | Python isn't installed or not on PATH. Reinstall from python.org and tick "Add python.exe to PATH", then reopen PowerShell. |
| `Activate.ps1` blocked | Run the `Set-ExecutionPolicy` command in Step 2. |
| `ModuleNotFoundError: pandas` | The venv isn't active (no `(.venv)` in prompt) or Step 3 was skipped. Activate, then re-run `pip install -r requirements.txt`. |
| Old results / weird errors | You extracted over an old folder. Delete the folder, re-extract the zip fresh (Step 0), redo Steps 1–4. |
