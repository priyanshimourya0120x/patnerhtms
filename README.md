# Panther TMS

The existing public website pages and visual theme are retained. This package adds a separate administrator sign-in at `/admin` and a database-backed records workspace.

## Project structure
Open the inner `panther-tms-redesign` folder in VS Code. The Flask entry point is `app.py`.

## Local setup (Windows PowerShell)
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `.env` with your MySQL connection values and a long random `SECRET_KEY`. Run `schema.sql` in MySQL Workbench, then start:
```powershell
py app.py
```
Open `http://127.0.0.1:5000`. The existing root behavior continues to open the client login. The public marketing website is at `/index.html`.

## Create the first admin account
Run this from the project folder after configuring `.env` and creating the database:
```powershell
py app.py create-admin "Panther Admin" admin@yourcompany.com "Use-A-Strong-Password-Here"
```
Use your own email and a unique password of at least 12 characters. No production admin password is hardcoded or shown on the login page.

## Admin panel
- Open `/admin` or use the **Admin Panel** link in the public website footer.
- Admin login is separate from the client login.
- Dashboard counts are calculated from MySQL records.
- Trips, Vehicles, Drivers and Finance modules support add, edit, delete, date, year, month and week filters.
- Records are stored in `tms_records`; changes are saved to MySQL and reflected after refresh.
- Website enquiries and user accounts remain accessible in their existing admin sections.
- A separate demo account remains read-only for client/demo login:
  - Username: `demo@panthertms.local`
  - Password: `PantherDemo2026!`

## Important production notes
- The Admin Panel's forgot-password page currently explains the support-based recovery process. Automated email reset is not enabled because no SMTP/email provider credentials were supplied.
- The current Flask + MySQL app is suitable for local/server hosting. The supplied Vercel URL currently resolves to the client login page; this source package does not establish that the Flask/MySQL backend is deployed or connected to that Vercel site. A Vercel deployment needs a compatible serverless backend and managed persistent database configuration.
- Configure HTTPS and set `COOKIE_SECURE=true` in production. Use a least-privilege MySQL account. Do not commit `.env`.
- This iteration provides a common record model for the four management sections. It is not yet a full dispatch/vehicle/driver schema with GPS, document upload, external integrations, scheduled backups or restore. Those require additional database fields, provider credentials and deployment infrastructure.
