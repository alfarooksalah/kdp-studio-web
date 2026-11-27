# Deploy KDP Studio Web on PythonAnywhere (free, no card)

PythonAnywhere's free "Beginner" account needs no payment card at all —
that is why this host was chosen after Render refused two cards.
The app runs under WSGI here (not gunicorn); `app.py` already exposes
the module-level `app` object, so only the WSGI file below is new.

## 1. Account

Create a free Beginner account at https://www.pythonanywhere.com
(username, email, password; confirm the email). The site address will be
`https://<username>.pythonanywhere.com`.

## 2. Get the code (Bash console on the dashboard)

```bash
git clone https://github.com/alfarooksalah/kdp-studio-web.git
cd kdp-studio-web
python3 -m venv venv
./venv/bin/pip install --no-cache-dir -r requirements.txt
```

## 3. Create the web app (Web tab)

- "Add a new web app" → Manual configuration → Python 3.11 or newer.
- Source code: `/home/<username>/kdp-studio-web`
- Working directory: `/home/<username>/kdp-studio-web`
- Virtualenv: `/home/<username>/kdp-studio-web/venv`
- WSGI configuration file: open
  `/var/www/<username>_pythonanywhere_com_wsgi.py` and replace its
  contents with `wsgi_pythonanywhere.py` from this repo, with
  `<username>` replaced by the real username.
- Static files (optional): URL `/static/` →
  directory `/home/<username>/kdp-studio-web/static`.

## 4. Reload and verify

Press Reload on the Web tab, then open
`https://<username>.pythonanywhere.com` — the home page must show
"KDP Studio" and the seven tools. Test one light tool (Cover calculator:
8.5x11, 110 pages, color → spine 0.2582", cover 1260.6x810 pt).

## Free-tier limits to know

- Disk quota is 512 MB total (code + virtualenv + uploads). Uploads are
  auto-deleted one hour after they arrive (the app cleans `jobs/` on
  every request), so the quota is workable — do not store books on the
  server.
- Free accounts have a daily CPU-seconds allowance. A big bleed fix
  (a 35-page book at 300 DPI) uses real CPU time; if the allowance runs
  out, the site shows an error page until it resets the next day.
- Unlike Render free, the site does not sleep after 15 minutes idle.
- Only one web app per free account; no custom domain on the free tier.
