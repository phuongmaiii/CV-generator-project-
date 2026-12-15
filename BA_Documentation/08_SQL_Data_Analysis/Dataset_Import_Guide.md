# Dataset Import Guide (reproducible)

All steps below were executed on 2026-12-15 on Windows 11 with Docker Desktop 29.7.2, Java 23, Python 3.12, Node 24.

## 1. Prerequisites
- Docker Desktop running. If launched from a script, keep the Docker Desktop process alive (it stopped when started from a short-lived shell session during this work).
- Python packages: `fastapi`, `pdfplumber`, `scikit-learn`, `joblib`, `requests`, `psycopg[binary]`.
- Built backend jar (`backend-service/target/*.jar`). `.mvn/` is git-ignored, so `mvnw` does not work from a fresh clone; a cached/installed Maven was used: `mvn -DskipTests package`.

## 2. Start the local stack
```powershell
# 1) Database (separate container + volume; password from env var, host port 5433)
$env:POSTGRES_PASSWORD = "<choose-a-local-password>"
cd CV-generator-project--main
docker compose -f docker-compose.yml -f docker-compose.localtest.yml up -d postgres

# 2) Backend (application.properties is copied from application.properties.example and reads env vars)
$env:SPRING_DATASOURCE_URL      = "jdbc:postgresql://localhost:5433/cv_recruitment_db"
$env:SPRING_DATASOURCE_USERNAME = "postgres"
$env:SPRING_DATASOURCE_PASSWORD = $env:POSTGRES_PASSWORD
$env:SPRING_JPA_HIBERNATE_DDL_AUTO = "update"     # empty DB -> Hibernate creates the 5 tables
$env:FASTAPI_SERVICE_BASE_URL   = "http://localhost:8000"
java "-Duser.timezone=Asia/Ho_Chi_Minh" -jar backend-service/target/cv-recruitment-service-0.0.1-SNAPSHOT.jar

# 3) AI service
cd ai-service; python -m uvicorn main:app --host 127.0.0.1 --port 8000

# 4) Frontend (optional, for UAT)
cd frontend; npm ci; npx vite --port 5173
```

> [!WARNING]
> **ENV-01:** without `-Duser.timezone=Asia/Ho_Chi_Minh`, the JVM on this Windows machine reports `Asia/Saigon`, which PostgreSQL 15 rejects (`FATAL: invalid value for parameter "TimeZone": "Asia/Saigon"`) and the backend fails to start.

> [!NOTE]
> Running the override recreated the *stopped* legacy container `cv_postgres` under the new name `cv_postgres_localtest` (same compose service). Its data volume `cv-generator-project--main_pgdata` was **not** deleted and is not used by the test container. To return to the original setup, run `docker compose up -d postgres` without the override file.

## 3. Import the dataset
```powershell
$env:POSTGRES_PASSWORD = "<same password>"
cd BA_Documentation/08_SQL_Data_Analysis/scripts
python import_dataset.py            # creates schema eval.* and loads GT + research + live /parse-cv results
python upload_dataset_via_api.py    # uploads the 180 PDFs through POST /api/candidates/upload-cv (needs backend + AI service)
```
`import_dataset.py` is idempotent: it only deletes/reloads rows inside `eval.*`.

## 4. Run the analysis
```powershell
cd BA_Documentation/08_SQL_Data_Analysis
Get-Content SQL_Analysis.sql -Raw -Encoding UTF8 | docker exec -i cv_postgres_localtest psql -U postgres -d cv_recruitment_db -f -
```

## 5. Clean-up (optional)
```powershell
docker compose -f docker-compose.yml -f docker-compose.localtest.yml down     # keeps the volume
docker volume rm cv-generator-project--main_pgdata_localtest                  # removes ONLY the test data
```
