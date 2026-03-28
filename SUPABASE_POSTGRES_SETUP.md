# Supabase PostgreSQL Setup

This project now reads its database settings from environment variables and is ready to use Supabase PostgreSQL.

## 1. Install PostgreSQL driver

Install the Django PostgreSQL driver in your virtual environment:

```powershell
pip install psycopg[binary]
```

## 2. Create your env file

Copy `.env.example` to `.env` and replace the placeholder `DATABASE_URL` with your real Supabase connection string.

Example Supabase values:

- Host: `db.<project-ref>.supabase.co`
- Database: `postgres`
- User: `postgres`
- Port: `5432` or pooled `6543`
- SSL mode: `require`

## 3. Apply Django schema to Supabase

Run:

```powershell
python manage.py migrate
```

This creates all Django tables in PostgreSQL.

## 4. Move existing data into PostgreSQL

If your current data is in SQLite or MySQL, export it first:

```powershell
python manage.py dumpdata --exclude auth.permission --exclude contenttypes --indent 2 > data.json
```

Then load it into Supabase PostgreSQL:

```powershell
python manage.py loaddata data.json
```

## 5. Create an admin user

If needed:

```powershell
python manage.py createsuperuser
```

## Notes

- Django migrations will create PostgreSQL tables automatically, so you usually do not need to hand-write SQL.
- If you want to keep using local SQLite for a short time, set `USE_SQLITE=True`.
- Supabase works best with SSL enabled, so the project uses `sslmode=require` for PostgreSQL connections.
