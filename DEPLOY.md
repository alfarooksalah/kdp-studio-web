# Deploying KDP Studio Web

This is the handoff note for running the app somewhere other than the
machine it was built on. It describes what has actually been run and
checked, and what has not.

## What it is, and what it is not

A single Flask app around a Python engine that reviews KDP print files
against KDP's written rules. Seven tools, no accounts, no database, no
payment. Uploads go to `jobs/` and are deleted one hour later.

It is not a publisher. A PASS means the file matches the rules as written;
Amazon's own review is still the final word, and the KDP Previewer is the
last check before submitting.

## Running it locally (verified)

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python app.py            # http://127.0.0.1:5000
```

`requirements.txt` is pinned to the versions the checks below were run on
(Python 3.10, 8 Dec 2026). Leave it pinned; PyMuPDF changes its API
between minor releases and `import fitz` already warns that it is on the
way out.

## Environment variables

| Variable | Default | What it does |
|---|---|---|
| `PORT` | 5000 | Port the dev server and gunicorn bind to. Hosts set it. |
| `KDP_MAX_UPLOAD_MB` | 200 | Upload cap in MB. Set it lower on a small host: one 200 MB upload fills a 512 MB disk quota. 40 is a safe start. |

## Deploy paths

### Render (Blueprint)

`render.yaml` in the repo root is a Render Blueprint. In Render: New →
Blueprint → pick this repo. The file was corrected on 8 Dec 2026 to use
`runtime: python`, which is the key Render reads now; the old `env: python`
key is rejected.

Free plan: the service sleeps after 15 minutes idle and the first request
after that takes roughly 50 seconds. A 110-page review takes about 2
seconds of CPU, but a bleed fix on a large book can exceed the proxy
timeout, which is why the start command keeps `--timeout 300`.

### PythonAnywhere

`PYTHONANYWHERE.md` and `wsgi_pythonanywhere.py` cover this path. Free
accounts there need no payment card. Limits on the free tier change; check
the plan page rather than trusting a number written here. The two that
matter for this app are disk quota and the daily CPU-second allowance.

### Anything else

Any host that can run `gunicorn app:app` works. One worker is enough and
safer than two on a small instance, because PyMuPDF loads a whole book into
memory.

## Smoke test after deploying

With the site up, these two must return the numbers shown:

```bash
curl -s -F "price=9.99" -F "pages=110" -F "ink=black" -F "trim=8.5x11" \
  https://YOUR-HOST/royalty | grep -o 'Printing cost[^<]*\|Royalty per copy[^<]*'

curl -s -F "trim=8.5x11" -F "pages=110" -F "ink=color" -F "paper=white" \
  https://YOUR-HOST/cover-calc | grep -o 'Spine width[^<]*\|Color mode[^<]*'
```

Expected, on code that includes the printing-cost and color-spine fixes:
`Printing cost: $2.84` and `Royalty per copy: $3.15`; `Spine width: 0.2477"`
and `Color mode: standard`. If you see `$2.83` or a spine of `0.2582"` for
standard color, the fix branch is not merged.

## Known limits and gaps

Read these before letting anyone else use the deployed copy.

- **No auth and no rate limit.** Anyone with the URL can upload a PDF and
  spend your CPU. The upload cap is the only brake. Put it behind a host
  password or keep the URL private until that changes.
- **The cover review is thin on covers built as one image.** If the cover
  has no text layer, the spine-text and safe-zone checks have nothing to
  read and pass without checking anything. Only the size check is real.
- **Margin failures can be false positives.** The interior check measures
  the bounding box of an image, not its ink, so a full-page image with
  white margins is reported as a margin violation.
- **`fix-bleed` rasterises.** It renders every page to JPEG at 300 DPI.
  That is right for image-only PDFs and wrong for a vector interior, where
  it destroys text and line art. It is also the slowest path in the app.
- **Color printing cost still uses the large-trim rate** for every trim
  size, so a standard-color 6x9 book is priced too high.
- **The tests live in `tests/`** and run with `python -m pytest` (see
  `requirements-dev.txt`). No workflow runs them automatically yet; until one
  does, run the suite by hand before merging. Some tests are marked `xfail`,
  and each of those is a known defect waiting for its fix.

## What is not done

The app has never been deployed by its author. The Render route was tried
and the card was refused twice; PythonAnywhere was chosen for that reason.
The first real deploy is the moment to re-read the two smoke tests above
and the gap list, because both are the things that bite on a fresh host.
