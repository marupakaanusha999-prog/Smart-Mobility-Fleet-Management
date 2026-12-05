# Smart Mobility — Bicycle Rental Demand & Fleet Management

A five-screen FastAPI/Jinja2 application using the **uploaded, already trained** `model.pkl` RandomForest Pipeline and the UCI `hour.csv` dataset. No retraining occurs.

## Pages and navigation

1. `/` — executive dashboard with SQL-backed statistics
2. `/predict` — date, hour, role, weather and measured environmental inputs
3. `/result/{prediction_id}` — saved model result, similar historical mean and 24-hour scenario chart
4. `/history` — prediction CRUD and paginated historical records
5. `/architecture` — architecture explanation and viva guide

The form submits to `/predict` and redirects to a **different page** at `/result/{id}`. History is its own page.

## Important model limitations

- Model feature order: `season, yr, mnth, hr, holiday, weekday, workingday, weathersit, temp, atemp, hum, windspeed`.
- The saved artifact uses a scikit-learn `SimpleImputer` → `RandomForestRegressor` Pipeline. Tested loading and prediction with `scikit-learn==1.8.0`; this **does not verify the original training environment version**. Depend on compatible versions.
- UCI normalized input conventions: Celsius/41, feels-like Celsius/50, humidity percent/100, km/h wind/67.
- Season cutovers implemented as March 21, June 21, September 23 and December 21, matching the original dataset’s encoding.
- Only 2011–2012 are supported because `yr` was trained as 0/1. Historical 2011–2012 data is from **Washington, DC**. This app is not a validated live forecast for 2026 or any other place.
- The 24-hour curve holds entered weather constant across all hours. It is a **scenario**, not a real meteorological forecast.
- The original reported 0.985678 R² was computed on the full dataset and is **not an unseen test score**.
- The optional demo role switcher is **not a login/authentication system**. Keep the deployed demo free of personal information or add access control before using it for real users. As supplied, CRUD routes are intentionally unrestricted to support college demonstration.
- Exact station-specific rebalancing cannot be inferred from aggregate hourly rental demand; the Fleet Manager section gives qualitative advice only.
- Historical `hour.csv` observations are stored separately from generated predictions. Neither database nor CSV supplies the predicted value; only `model.predict` does.

## Windows setup

Download and install Python 3.13, Git and VS Code. Install a local MySQL server and MySQL Workbench (optional for queries). Extract the project and open the **inner** `Smart_Mobility_Fleet_Management` directory containing `requirements.txt`.

In a VS Code PowerShell terminal:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

You **do not need to activate** PowerShell scripts, which avoids execution-policy errors. Keep the `.env` file private and replace `change_this` with your real database password.

Log into local MySQL as an administrator and run:

```sql
CREATE DATABASE IF NOT EXISTS smart_mobility;
CREATE USER IF NOT EXISTS 'smart_user'@'localhost' IDENTIFIED BY 'REPLACE_WITH_A_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON smart_mobility.* TO 'smart_user'@'localhost';
```

If `smart_user` already exists, use `ALTER USER 'smart_user'@'localhost' IDENTIFIED BY 'YOUR_PASSWORD';` with your chosen password instead of creating it again. Set `MYSQL_PASSWORD` in `.env` to the same secret.

Next, from your project root:

```powershell
.\.venv\Scripts\python.exe seed_db.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/`, press **Start predicting**, submit a scenario, navigate to the new result URL, then press **View history**. Test updating an operator note and deleting a prediction. Check `http://127.0.0.1:8000/docs` for APIs.

Verify MySQL:

```sql
USE smart_mobility;
SELECT COUNT(*) FROM bike_dataset; -- 17379 after successful seed
SELECT COUNT(*) FROM stakeholders; -- at least two demo profiles after startup
SELECT COUNT(*) FROM predictions;  -- increases as you submit predictions
```

The seed script is safe to rerun: it skips historical `instant` IDs already in MySQL.

## Automated tests

`pytest -q` runs page, new input, invalid year/weather, result route, read/update/delete tests. It runs with an in-memory SQLite test database and a *fake* model to ensure no MySQL credentials or large model artifact are needed in GitHub Actions. The real `.pkl` inference must be verified separately locally; the fake model is **test-only**.

## GitHub setup and large model file

Your `model.pkl` is **127,649,594 bytes (~121.7 MiB)**, beyond GitHub's ordinary 100 MiB limit. Install **Git LFS** first (`git lfs version` should work). This repo includes a `.gitattributes` rule for `model.pkl`.

```powershell
git lfs install
git init
git lfs track "model.pkl"
git add .
git status
git commit -m "Initial modular Smart Mobility fleet management app"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/Smart-Mobility-Fleet-Management.git
git push -u origin main
```

Create the empty repository in GitHub before adding the remote. Replace `YOUR_USERNAME` with your own account name. **Never push `.env` or real MySQL credentials**. GitHub Actions runs `.github/workflows/test.yml` on every push/PR. Check the **Actions** tab and open failed logs to troubleshoot. The workflow checks out LFS files, so monitor LFS storage/bandwidth quotas.

## Cloud MySQL and one-time seeding

Create a MySQL-compatible cloud database, for example **TiDB Cloud Starter**, and obtain a hostname, port, username, password, and database name. Its connection generally requires **TLS**. Check the provider's connection instructions. Set `.env` locally with the cloud credentials, `MYSQL_SSL_MODE=required`, then run:

```powershell
.\.venv\Scripts\python.exe seed_db.py
```

This imports historical records from your computer to the external database. Don't run `seed_db.py` automatically on every web startup or every build. Query `SELECT COUNT(*) FROM bike_dataset;` to verify 17,379. Be aware that different MySQL-compatible providers may have SQL feature differences (e.g. constraints/ENUMs); test `seed_db.py` and all CRUD routes against your exact cloud provider before claiming deployment success.

## Render deployment

1. Push your code to GitHub and confirm GitHub Actions reports successful tests.
2. Verify the **full model bytes** are available after Git LFS checkout: `model.pkl` must **not** be just a small LFS pointer. A normal Render connected Git checkout may need additional LFS setup. If Render doesn't download LFS files, use a trusted artifact URL/storage provider and download the model securely during the build with checksum validation (not included by default). Do not proceed with a pointer file.
3. In Render, create a **Web Service** linked to the repository, select Python runtime, Free instance when available, and a **Python 3.13** runtime compatible with `scikit-learn==1.8.0`.
4. Configure environment variables: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DB`, and `MYSQL_SSL_MODE=required` if required by the database. Do not paste database secrets in GitHub source files.
5. Use build command: `pip install -r requirements.txt`
6. Use start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
7. Run one-time seeding **from your local computer** with credentials pointing to the cloud instance, as above.
8. Check Render logs: successful startup means SQLAlchemy could connect and create tables. Open the service's HTTPS URL and test every page and the note/delete operations.

**Important deployment caveats:** Render's free web services can spin down after inactivity. Your model is over 120 MiB; free instance RAM and build-time memory could limit successful startup. Your cloud database and LFS provider have separate quotas/availability. A stable HTTPS address does not mean guaranteed 24/7 uptime on free plans. If the full model cannot fit in the chosen free instance, switch to an appropriately sized plan/artifact—not a silently substituted fake model.

## Project modules

- `app/main.py`: app lifespan, static assets, routers and HTML errors
- `app/database.py`: environment-based database engine/pool and initialization
- `app/models_db.py`: three SQLAlchemy ORM tables, foreign key, ORM CRUD
- `app/schemas.py`: Pydantic bounds and date validation
- `app/ml_service.py`: true inference, historic calendar/normalization, 24-hour scenarios, terciles
- `app/routes/pages.py`: all five UI routes
- `app/routes/predictions.py`: prediction form, JSON create/read/update/delete APIs
- `app/routes/analytics.py`: SQL aggregate analytics API
- `seed_db.py`: idempotent CSV import
- `tests/test_app.py`: offline API tests and feature assertions

API docs at `/docs`. If server fails with MySQL 1045, fix MySQL user/password privileges. If server refuses connection, read the Uvicorn startup error first. If you see `No module named uvicorn`, install requirements using the **same** `.venv` Python executable from the inner project directory.
