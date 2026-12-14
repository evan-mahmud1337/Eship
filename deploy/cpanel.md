# Deploying the backend on cPanel shared hosting

The API runs as a cPanel **Python App** (Phusion Passenger) with a **MySQL** database. There is no Docker, Nginx or Gunicorn: Passenger runs the WSGI app and WhiteNoise serves static files.

## Requirements on the host

- **Setup Python App** in cPanel, with **Python 3.10 or newer**. Django 5.2 needs it, and 3.11 is what CI tests.
- **MySQL 8.0.11+ or MariaDB 10.5+.** Check the version under cPanel → *MySQL Databases* / phpMyAdmin.
- **SSH or the cPanel Terminal**, to run `migrate`. Without it, ask the host to enable it.
- **SSL** on the API subdomain (AutoSSL, free on most hosts).

## One-time setup

1. **Database.** Go to cPanel → *MySQL Databases*. Create a database (e.g. `cpuser_dms`) and a user, and give the user *All privileges* on the database. Under *Manage My Databases*, set the collation to `utf8mb4_unicode_ci`, which Bengali text needs.
2. **Subdomain.** Create e.g. `api.yourdomain.com`.
3. **Code.** Upload or `git clone` the repo to e.g. `~/dms`. The app root is `~/dms/backend`.
4. **Python app.** Go to cPanel → *Setup Python App* → *Create Application*:
   - Python version: highest 3.10+ offered
   - Application root: `dms/backend`
   - Application URL: `api.yourdomain.com`
   - Application startup file: `passenger_wsgi.py`
   - Application entry point: `application`
   - Environment variables: everything in [`.env.example`](../.env.example), with `DJANGO_DEBUG=0`
5. **Install and initialise.** Copy the `source …/activate` command shown at the top of the app page, then in SSH/Terminal run:
   ```bash
   source /home/cpuser/virtualenv/dms/backend/3.11/bin/activate && cd ~/dms/backend
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser   # platform staff account, for /admin/
   ```
6. Click **Restart** on the app page. Then check `https://api.yourdomain.com/api/health/`, which should return `{"status": "ok"}`.

The commands in step 5 need the environment variables too. If your host's Terminal doesn't load them, `export` them first or put them in `~/.bashrc`.

## Every deploy

```bash
source /home/cpuser/virtualenv/dms/backend/3.11/bin/activate && cd ~/dms/backend
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
touch tmp/restart.txt   # or press Restart in Setup Python App
```

## Shared-hosting limits to design around

- **No long-running processes:** no Celery, Redis, websockets or background workers. Use **cPanel Cron Jobs** with `manage.py` commands for scheduled work (aging snapshots, reminders), and polling instead of push for the live SR map.
- **Passenger may run several processes** and can stop idle ones. Don't keep state in memory. The login throttle uses the per-process cache, so it is approximate.
- **Database driver:** `mysqlclient` is used if the host can build it, otherwise pure-Python **PyMySQL** (in `requirements.txt`). PyMySQL always installs.
- **Uploads:** keep files small (photos of shops or bills later). Disk quotas are tight.
