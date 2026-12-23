# AI Career Agent: your own free job-search website

A personal web app that keeps your career profile, **searches live company career boards for roles that are open right now**, scores them against your resume, tailors your resume, waits for your approval before any application, and tracks every application.

It is a **static website with no server and no database**. Everything you enter is saved in your own browser, and GitHub Pages hosts the site for free. There are no accounts, keys or secrets to set up.

There is no sample data: the site starts empty and fills with real openings as soon as you add your resume, say what job you want and press **Search open roles**.

| Piece | Free service | What it does |
|---|---|---|
| Website | **GitHub Pages** | Hosts the site at **https://naveenkumar427.github.io/AI-Jobfinder/**. Installable on your phone. |
| Your data | **Your browser** (localStorage) | Profile, resumes, jobs and applications stay on your device. **Download my data** / **Restore from a backup** move them to another device. |
| Checks | **GitHub Actions** | Builds the site and runs the tests on every push (`.github/workflows/ci.yml`). |
| Job search | **Greenhouse**, **Lever**, **Ashby**, **SmartRecruiters** career boards, **Remotive** and **Remote OK** | Public job APIs that list only open roles, read straight from your browser. LinkedIn/Naukri are never scraped. |
| AI (optional) | **Google Gemini** free tier | AI-written tailoring and analyses. Without it, the built-in local engine does everything. |

**Live site: https://naveenkumar427.github.io/AI-Jobfinder/** (code: https://github.com/Naveenkumar427/AI-Jobfinder)

## How the site is organised

Six sections in the left menu; related pages are tabs inside each one.

| Section | What's in it |
|---|---|
| **Home** | A first-time visitor sees one box: **upload your resume**. After that, Home shows what we found in the resume, your search button, the best matches, and the top resume tips. |
| **Find jobs** | **Jobs for you** (search, filter, every job with its score) and **Add more jobs** (the career pages searched, remote feeds, import a posting from another site). |
| **Applications** | **My applications**, **Waiting for my OK**, **Interviews**, **Offers**. |
| **My profile** | **Resume** (upload), **Resume check** (what to improve), **My details** (your profile), **What job I want**. |
| **Progress** | **Overview** numbers and charts, plus what shortlists and rejections teach you. |
| **Settings** | **Data & AI** (download a backup, restore one, delete your data, an optional Gemini key) and **Activity log**. |

**Help** (top bar) explains how the site works in plain words, shows where everything is, answers common questions and defines the jargon. Every page also has a one-line note saying what it is for.

**Ask AI** (top bar) takes plain-language commands such as "search now". Older page addresses such as `#approvals` or `#config` still open the right tab.

### What happens when you upload a resume

1. The file is read in your browser (PDF, DOCX or TXT; scans and photos have no text, so paste the text instead). The original text is stored once and never changed.
2. The profile (contact details, skills, projects, experience, education) is extracted and saved automatically. If you already have a profile, a second upload asks whether to **add to** or **replace** it, so nothing is overwritten silently.
3. Job titles, your city and an experience range are chosen from the resume (`suggestTitles` / `suggestPrefs` in `src/02b-guide.js`). They appear on **What job I want**, where you can change or add to them.
4. The live job search runs once, so Home already shows matches.
5. **Resume check** lists what to improve: missing contact details, a generic objective, weak verbs, lines without numbers, personal details that should be removed, length, and skills that several of your matched jobs ask for but your resume does not show. It runs entirely in the browser, needs no AI key, and only reads what the resume says; it never invents skills or experience. A missing summary gets a draft built only from your own profile facts, and a clean PDF or Word copy can be downloaded from your saved profile.

## Setup

The site is already live. To publish changes from this folder:

```bash
bash tools/build.sh      # regenerates index.html from src/
git add -A
git commit -m "Describe the change"
git push
```

GitHub Pages deploys the `main` branch (folder `/ (root)`), so every push updates the site within a minute or two. The **CI** workflow in the Actions tab builds the site and runs the tests on every push; it fails if `index.html` was not rebuilt after a change in `src/`.

> Uploading through the GitHub web page can skip the hidden `.github` folder. Use the commands above.

**To run your own copy:** fork or copy the repository, then GitHub → **Settings → Pages** → *Deploy from a branch* → `main` / `(root)`. Nothing else is needed.

**To run it on your computer:** any static file server works, for example `npx serve .` or `python -m http.server`, then open the address it prints. (Opening `index.html` straight from disk also works, but the offline/install feature needs `http://`.)

Then open the site and, on **Home**, upload your resume (PDF, Word or text). That is the only step: the site reads it, builds your profile, chooses job titles and a city from it, searches open jobs and checks the resume for improvements. Change the job titles any time under **My profile → What job I want**.

## Finding jobs that are open to apply

**Find jobs → Search open roles** reads the live listings of the company career boards on your list (62 suggested companies with open roles in India, checked on 10 Nov 2026) plus the Remotive and Remote OK feeds, straight from your browser. It needs no keys and no server setup.

- **Only open roles.** These boards list a job only while the employer accepts applications. Each job keeps the employer's own application link.
- **Closed roles are flagged.** Every search re-checks the jobs you saved. If the employer has taken one down it is marked **Closed**, hidden from the default list and can't be prepared or submitted. On a job page, **Check now** re-checks that one posting.
- **What is kept.** A role must match one of your job titles (or be a general software role whose required skills fit your profile), your seniority, and your cities. Roles in other countries, roles far above or below your experience, and duplicates are dropped.
- **Your companies.** Remove any suggested company, or add one by pasting its careers link (`boards.greenhouse.io/…`, `jobs.lever.co/…`, `jobs.ashbyhq.com/…`, `jobs.smartrecruiters.com/…`). The link is checked before it is added.
- **Other sites.** LinkedIn, Naukri, Indeed and similar sites don't allow automated access. Use the ready-made search links, then **Import a job** by pasting the posting.

Applying is always yours to approve: **Prepare application** builds the tailored resume and the answers, the **Waiting for my OK** tab (under Applications) locks the exact version you approve, and **Submit** opens the employer's application page with your answers ready to paste. The site never submits anything by itself.

## Optional — AI with a free Gemini key

**Settings → Data & AI** → open **AI assistant (optional)** → paste a key from aistudio.google.com/apikey → tick **Use Gemini** → **Save AI settings**. The site asks before sending your resume or profile. On Google's free tier, prompts may be used to improve Google's products. If you'd rather keep everything private, leave it off: the local engine handles every feature.

## Where your data lives

- Everything is stored in **this browser on this device** (localStorage). Nothing is uploaded to a server. The optional Gemini AI is the only thing that sends text elsewhere, and only after you turn it on.
- **Another device or browser:** Settings → **Download my data** saves a JSON backup. On the other device open Settings → **Restore from a backup** and pick that file. A restore replaces what that browser holds; the AI key saved there is kept, and the backup never contains your AI key.
- **Back up now and then.** Clearing the browser's site data, or using a private window, erases what the site saved.
- **Delete my data** (Settings) clears everything from this browser, keeping only the light/dark choice.
- Browsers give a site a few megabytes. If storage is ever full, the site says so: delete old jobs or tailored resumes you no longer need.
- Interview reminders appear in the bell icon inside the site. There are no email, Telegram or push alerts, since those need a server.


## Troubleshooting

| Symptom | Fix |
|---|---|
| My data is gone | The browser's site data was cleared, or you opened the site in a private window or another browser. Restore your last backup in Settings. |
| "Storage is unavailable" banner | The browser blocks saving for this site (private mode or strict privacy settings). Use a normal window. |
| "Browser storage is full" | Delete old jobs or tailored resumes you no longer need, after downloading a backup. |
| "That file is not a backup" | Pick a file saved with **Download my data**. |
| Search finds nothing new | Use broader job titles or more cities in My profile → What job I want, add companies under Add more jobs, or import a posting you found elsewhere. |
| A career page "could not be read" | The company moved its careers site. Remove it under Find jobs → Add more jobs, or add its new careers link. |
| The CI check fails on "index.html is up to date" | Run `bash tools/build.sh` and commit the new `index.html`. |


## For developers

- `src/` is the source of the website (vanilla JS, no build tooling needed beyond `bash tools/build.sh`, which regenerates `index.html` and `dev/engine.mjs`). `src/02a-feeds.js` is the job search; `src/02b-guide.js` holds the resume check and job-title suggestions; `src/04a-motion.js` holds the scroll animations. `index.html` is generated but committed, because GitHub Pages serves it directly.
- Storage is `Store` in `src/01-core.js`: one localStorage key per item, `aca:<kind>` for single items (`profile, prefs, settings, notify, meta, logs, notifs, chat, reports`) and `aca:<kind>/<id>` for collections (`jobs, versions, resumes`). `notify` holds the job-source choices (companies removed or added, remote feeds on or off); the name is kept so older saved data still loads.
- `dev/mock-server.mjs` mocks the job APIs and serves the site with a test `config.js` that points the search at the mock (set `MOCK_REAL_CONFIG=1` to serve the real one).
- Tests (the CI workflow runs all of them):
  - `bash tools/build.sh`, then `node dev/test-engine.mjs` — title, seniority and location filters, posting extraction, scoring, resume check. No server needed.
  - `node dev/mock-server.mjs` in one terminal (set `MOCK_SITE_PORT` / `MOCK_API_PORT` if 8080 / 54321 are taken), then `pip install playwright` and `python dev/test_site.py` for the website in a real browser (`SITE_URL=http://localhost:<port>/` and `MOCK_API_URL=http://localhost:<port>` if you changed the ports; `BROWSER_CHANNEL` picks the browser, default `chrome`).
