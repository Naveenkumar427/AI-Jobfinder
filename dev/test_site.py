# End-to-end test of the website in a real browser, against dev/mock-server.mjs.
# The site keeps everything in the browser (localStorage), so the checks read saved data from there.
#   1) node dev/mock-server.mjs          (set MOCK_SITE_PORT if 8080 is taken)
#   2) pip install playwright            (uses your installed Chrome; no browser download)
#   3) python dev/test_site.py           (SITE_URL=http://localhost:<port>/ if you changed the port)
import asyncio, json, os, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SITE = os.environ.get('SITE_URL', 'http://localhost:8080/'); API = os.environ.get('MOCK_API_URL', 'http://localhost:54321')
RES = []; ERR = []; REQS = []
def check(name, cond, detail=''):
    RES.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  -> {str(detail)[:400]}'))
def state(): return json.load(urllib.request.urlopen(API + '/__state'))
def post(p, b): urllib.request.urlopen(urllib.request.Request(API + p, data=json.dumps(b).encode(), headers={'Content-Type': 'application/json'}, method='POST')).read()
BASE_CONFIG = json.loads(urllib.request.urlopen(SITE + 'config.js').read().decode().split('=', 1)[1].rstrip().rstrip(';'))
def config(): return 'window.APP_CONFIG = ' + json.dumps(BASE_CONFIG) + ';'
GEM = {'mode': 'ok'}
async def route_gemini(route):
    if GEM['mode'] == '429': return await route.fulfill(status=429, body='{}', headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json')
    body = json.loads(route.request.post_data or '{}'); prompt = body['contents'][-1]['parts'][0]['text']
    out = json.dumps({'job_titles': ['Python Developer'], 'skills': ['Python'], 'locations': ['Hyderabad'], 'work_modes': [], 'experience': {'min_years': 0, 'max_years': 2}, 'salary': {'min': 400000, 'max': 700000}, 'employment_type': ['full_time'], 'company_types': [], 'industries': [], 'other_requirements': '', 'ambiguities': []}) if 'job-search request' in prompt else 'OK'
    await route.fulfill(status=200, body=json.dumps({'candidates': [{'content': {'parts': [{'text': out}]}, 'finishReason': 'STOP'}]}), headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json')
QUIET = ['favicon', 'incognito', '400 (Bad Request)', '404 (Not Found)', '429', 'push service', 'registration failed']
async def page_for(b, width=1300, height=900, quiet_extra=(), **kw):
    ctx = await b.new_context(viewport={'width': width, 'height': height}, accept_downloads=True, **kw); page = await ctx.new_page()
    page.on('pageerror', lambda e: ERR.append('PAGEERROR ' + str(e)))
    page.on('request', lambda r: REQS.append(r.url))
    page.on('console', lambda m: ERR.append('CONSOLE ' + m.text) if m.type == 'error' and not any(q in m.text.lower() for q in [x.lower() for x in QUIET + list(quiet_extra)]) else None)
    await page.route('https://generativelanguage.googleapis.com/**', route_gemini)
    await page.route(SITE + 'config.js', lambda r: r.fulfill(body=config(), content_type='application/javascript'))
    return ctx, page
ev = lambda p, js: p.evaluate(js)
async def settle(p): await p.wait_for_function("typeof S!=='undefined' && S.mode!=='loading'", timeout=20000); await p.wait_for_timeout(300)
async def nav(p, h, w=250): await p.evaluate(f"location.hash='{h}'"); await p.wait_for_timeout(w)
async def toast(p): return await ev(p, "[...document.querySelectorAll('.toast')].map(t=>t.textContent).slice(-1)[0]||''")
async def content(p): return await ev(p, "document.querySelector('.content').innerText")
async def lsj(p, key): return await ev(p, f"JSON.parse(localStorage.getItem('aca:{key}') || 'null')")
async def ls_count(p, coll): return await ev(p, f"Object.keys(localStorage).filter(k => k.startsWith('aca:{coll}/')).length")
async def search(p):
    await p.click('.content [data-act=find-jobs]'); await p.wait_for_function("!S.ui.searching", timeout=30000); await p.wait_for_timeout(500)
RESUME = """Asha Verma
asha.verma@example.com | +91 98765 43210 | Hyderabad
linkedin.com/in/ashaverma | github.com/ashaverma

SUMMARY
Computer science graduate who builds web applications with Python and Django.

SKILLS
Python, Django, REST APIs, MySQL, SQL, Git, JavaScript, React, HTML, CSS

PROJECTS
Placement Portal | Django, MySQL
- Built a placement portal with Django and MySQL used by 300 students.
- Designed REST APIs for job listings.

EXPERIENCE
Python Developer Intern, Brightleaf Software (Jan 2026 - Jun 2026)
- Built REST APIs with Django REST Framework.

EDUCATION
B.Tech in Computer Science, JNTU Hyderabad, 2026, 8.1 CGPA"""

async def main():
    urllib.request.urlopen(API + '/__reset').read()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL', 'chrome'))
        ctx, p = await page_for(b)
        await p.goto(SITE); await settle(p)
        check('Opens straight into the site, saved in this browser, with no sign-in page', await ev(p, 'S.mode') == 'local' and await ev(p, "!document.querySelector('.auth-card') && !!document.querySelector('.rail')") and 'Saved in this browser only' in await ev(p, "document.querySelector('.rail-foot').innerText"))
        check('A first visit starts empty, with one clear “upload your resume” card and no sample data', await ev(p, 'Object.keys(S.jobs).length') == 0 and await ev(p, '!S.profile') and await ev(p, "!!document.querySelector('.hero-start #drop') && !document.querySelector('.setup')") and await ls_count(p, 'jobs') == 0)
        check('The page never contacts a database or sign-in server', not [r for r in REQS if '/rest/v1' in r or '/auth/v1' in r or 'supabase' in r], [r for r in REQS if 'supabase' in r][:3])
        check('Service worker registers', await ev(p, "navigator.serviceWorker.getRegistration().then(r=>!!r)"))
        man = json.load(urllib.request.urlopen(SITE + 'manifest.webmanifest'))
        check('Web app manifest and icons are valid (installable)', man['display'] == 'standalone' and all(urllib.request.urlopen(SITE + i['src']).status == 200 for i in man['icons']))
        check('A first-time visitor sees one action and a plain-words explanation', 'Start here: upload your resume' in await content(p) and await ev(p, "document.querySelectorAll('.hero-start .what-next li').length") == 3 and await ev(p, "!document.querySelector('[data-act=find-jobs]')"))
        check('The welcome card gives the time it takes in its own words, with no label above the heading', 'about a minute' in await content(p) and await ev(p, "!document.querySelector('.eyebrow')"))
        check('Help and Ask AI are named in the header, not just drawn', await ev(p, "[...document.querySelectorAll('.top .icon-btn.labeled')].map(a => a.innerText.trim()).join('|')") == 'Help|Ask AI' and await ev(p, "document.querySelector('.top .icon-btn.labeled').offsetWidth") > 50)
        # ---- resume and preferences
        await ev(p, "document.querySelector('.hero-start details').open = true")
        await p.fill('form[data-form=paste-resume] textarea', RESUME); await p.click('form[data-form=paste-resume] button[type=submit]')
        await p.wait_for_function("S.profile && S.prefs && S.meta && S.meta.search && !S.ui.searching && !document.querySelector('.flow')", timeout=40000); await p.wait_for_timeout(900)
        check('After one upload there is no review step: the profile is saved on its own', await ev(p, "!document.querySelector('[data-act=profile-apply]')") and await ev(p, "location.hash") in ('', '#dashboard'))
        prof = await lsj(p, 'profile')
        check('Resume text becomes a profile saved in this browser', prof['name'] == 'Asha Verma' and 'Django' in prof['skills'] and prof['education'][0]['degree'].startswith('B.Tech') and await ls_count(p, 'resumes') == 1, prof)
        auto = await lsj(p, 'prefs')
        check('Job titles, city and experience range are chosen from the resume', 'Python Developer' in auto['titles'] and 'Full Stack Developer' in auto['titles'] and auto['locations'] == ['Hyderabad', 'Remote'] and auto['expMax'] == 2 and auto['engine'] == 'resume', auto)
        check('Jobs are searched automatically and shown on Home, with a summary of you and resume tips', await ev(p, "Object.keys(S.jobs).length") > 0 and await ev(p, "document.querySelectorAll('.job-card').length") >= 1 and await ev(p, "!!document.querySelector('.you') && /Asha Verma/.test(document.querySelector('.you').innerText)") and 'Make your resume stronger' in await content(p))
        check('The resume check page lists what to improve, with a score and downloads', (await nav(p, 'resumecheck', 400)) is None and await ev(p, "!!document.querySelector('.score.lg') && document.querySelectorAll('.tip').length") >= 1 and await ev(p, "!!document.querySelector('[data-act=dl-my-pdf]') && !!document.querySelector('[data-act=dl-my-docx]')"), (await content(p))[:300])
        # a draft summary is offered when the profile has none, and using it saves it
        await ev(p, "S.profile.summary=''; save.profile()"); await nav(p, 'dashboard', 200); await nav(p, 'resumecheck', 400)
        check('A missing summary gets a draft written only from the profile facts', await ev(p, "!!document.querySelector('.draft')") and 'Asha' not in await ev(p, "document.querySelector('.draft').innerText") and 'Python' in await ev(p, "document.querySelector('.draft').innerText"))
        await p.click('[data-act=apply-summary]'); await p.wait_for_timeout(700)
        check('“Use this summary” saves it to the profile', 'Python' in (await lsj(p, 'profile'))['summary'] and await ev(p, "!document.querySelector('.draft')"))
        # uploading a different resume while a profile exists still asks first
        await nav(p, 'resumes'); await p.set_input_files('#resume-file', files=[{'name': 'second.txt', 'mimeType': 'text/plain', 'buffer': (RESUME.replace('Asha Verma', 'Asha V Verma') + ' Also built a chat app.').encode()}])
        await p.wait_for_selector('[data-act=profile-apply]', timeout=15000)
        check('Uploading again asks whether to add to or replace the existing profile', await ev(p, "!!document.querySelector('[data-act=profile-apply][data-mode=merge]') && !!document.querySelector('[data-act=profile-apply][data-mode=replace]')") and 'already have a profile' in await ev(p, "document.querySelector('.modal').innerText"))
        await p.click('[data-act=dlg-no]'); await p.wait_for_timeout(300)
        # clear the automatically found jobs so the manual-search checks below start from nothing
        await ev(p, "Object.keys(S.jobs).forEach(id => { delete S.jobs[id]; Store.put('jobs/' + id, null); }); S.meta.search = null; S.meta.remoteAt = {}; save.meta();"); await p.wait_for_timeout(900)
        await nav(p, 'preferences'); await p.fill('#prefs-text', 'Find entry-level Python Developer and Full Stack Developer jobs in Hyderabad, Bengaluru and Chennai or remote. 0-2 years, 4-8 LPA')
        await p.click('form[data-form=prefs-nl] button[type=submit]'); await p.wait_for_timeout(500); await p.click('[data-act=prefs-confirm]'); await p.wait_for_timeout(800)
        prefs = await lsj(p, 'prefs')
        check('Plain-language preferences are understood and saved', 'Python Developer' in prefs['titles'] and set(['Hyderabad', 'Bengaluru', 'Chennai', 'Remote']) <= set(prefs['locations']) and prefs['expMax'] == 2, prefs)
        # ---- live search
        await nav(p, 'jobs'); await search(p)
        jobs = await ev(p, "Object.values(S.jobs).map(j=>({src:j.source,title:j.title,loc:j.location,score:j.match.score,url:j.applyUrl,rel:!!j.relatedMatch,ext:j.externalId,board:j.board||'',req:j.requiredSkills}))")
        srcs = set(j['src'] for j in jobs)
        check('Search reads live boards and adds open roles from every source', srcs == {'greenhouse', 'lever', 'ashby', 'smartrecruiters', 'remotive', 'remoteok'} and len(jobs) == 7, [(j['src'], j['title']) for j in jobs])
        check('Senior, unrelated, other-country, unlisted and US-only roles are left out', not any('Senior' in j['title'] or 'Account' in j['title'] or 'Indianapolis' in j['loc'] or j['ext'] in ('ash-2', 'rok-2', '902') for j in jobs), [j['title'] + '@' + j['loc'] for j in jobs])
        check('A general software role is kept only when its skills fit', any(j['title'] == 'Software Engineer I, Backend' and j['rel'] for j in jobs) and not any('iOS' in j['title'] for j in jobs))
        check('Every job links to the employer’s own application page', all(j['url'].startswith('https://') for j in jobs) and any(j['url'].endswith('/apply') for j in jobs if j['src'] == 'lever') and any('job-boards.greenhouse.io/acme/jobs/5551' in j['url'] for j in jobs))
        best = max(jobs, key=lambda j: j['score'])
        check('Jobs are scored against the profile (best match first)', best['title'] == 'Python Developer - Payments' and best['score'] >= 80 and all(0 <= j['score'] <= 100 for j in jobs), [(j['title'], j['score']) for j in jobs])
        txt = await content(p)
        check('The search reports what it read, and which career page failed', '7 new' in txt and '1 career page could not be read' in txt and 'Posted today' in txt, txt[:400])
        await p.wait_for_timeout(1200)
        check('Found jobs are saved in this browser', await ls_count(p, 'jobs') == 7)
        await nav(p, 'dashboard')
        check('Dashboard: the start card is gone; totals and top matches are shown', not await ev(p, "!!document.querySelector('.hero-start')") and await ev(p, "document.querySelectorAll('.stat').length") == 4 and await ev(p, "document.querySelectorAll('.job-card').length") >= 3)
        check('Navigation is six plain sections', await ev(p, "[...document.querySelectorAll('.nav a')].map(a => a.querySelector('span').textContent).join('|')") == 'Home|Find jobs|Applications|My profile|Progress|Settings')
        await nav(p, 'help', 300); ht = await content(p)
        check('A Help page explains the steps, answers common questions and defines the jargon', 'How this site works' in ht and 'Common questions' in ht and 'Words used on this site' in ht and await ev(p, "document.querySelectorAll('.faq').length") >= 6 and await ev(p, "!!document.querySelector('.icon-btn[href=\"#help\"]')"))
        await nav(p, 'jobs', 300)
        check('Every page says in one plain sentence what it is for', await ev(p, "!!document.querySelector('.page-help') && document.querySelector('.page-help').innerText.length > 30") and await ev(p, "[...document.querySelectorAll('.page-tabs a')].map(a => a.textContent.trim()).join('|')") == 'Jobs for you|Add more jobs')
        await nav(p, 'resumes', 300)
        check('My profile tabs use plain words', await ev(p, "[...document.querySelectorAll('.page-tabs a')].map(a => a.textContent.trim()).join('|')") == 'Resume|Resume check|My details|What job I want')
        await nav(p, 'preferences', 300)
        check('Job titles that fit the resume can be added with one click', await ev(p, "[...document.querySelectorAll('[data-act=add-title]')].some(b => /Backend Developer/.test(b.textContent))"))
        await p.click('[data-act=add-title]'); await p.wait_for_timeout(700)
        check('…and the choice is saved', len((await lsj(p, 'prefs'))['titles']) >= 5)
        await ev(p, "S.prefs.titles.pop(); save.prefs(); rescoreAll()"); await p.wait_for_timeout(500)  # put the saved search back as it was for the checks below
        SECTION_OF = {'dashboard': 'Home', 'discover': 'Find jobs', 'jobs': 'Find jobs', 'tracker': 'Applications', 'approvals': 'Applications', 'interviews': 'Applications', 'offers': 'Applications', 'resumes': 'My profile', 'resumecheck': 'My profile', 'profile': 'My profile', 'preferences': 'My profile', 'analytics': 'Progress', 'shortlisting': 'Progress', 'rejections': 'Progress', 'config': 'Settings', 'activity': 'Settings'}
        bad = []
        for h, sec in SECTION_OF.items():
            await nav(p, h, 150)
            got = await ev(p, "({nav: document.querySelector('.nav a.on')?.querySelector('span').textContent, h1: document.querySelector('h1').textContent, tab: document.querySelector('.page-tabs a.on')?.textContent.trim() || '', body: document.querySelector('.content').innerText.length})")
            if got['nav'] != sec or got['h1'] != sec or got['body'] < 40 or (h != 'dashboard' and not got['tab']): bad.append((h, got))
        check('Every page is reachable from its section, with the right tab selected (old links still work)', not bad, bad[:3])
        await nav(p, 'chat', 150)
        check('Ask AI is one click from the header and highlights no section', await ev(p, "document.querySelector('h1').textContent") == 'Ask AI' and await ev(p, "!document.querySelector('.nav a.on')") and await ev(p, "!!document.querySelector('.top a[href=\"#chat\"]')"))
        await nav(p, 'jobs', 200)
        sug = await ev(p, "(() => { S.jobs.zzpast = { id: 'zzpast', stage: 'Applied', history: [], app: { interviews: [{ id: 'i', at: '2020-01-01T10:00:00Z' }] } }; const h = V.chat(); delete S.jobs.zzpast; return h.includes('upcoming interview'); })()")
        check('Ask AI does not suggest preparing for an interview that is already in the past', sug is False)
        txt = await ev(p, "document.querySelector('.job-card').innerText")
        check('Job cards show the match, not internal pipeline words', 'match' in txt.lower() and 'Analyzed' not in txt and 'not stated' not in txt.lower(), txt)
        check('The list explains the green and red skill chips', await ev(p, "!!document.querySelector('.legend .chip.match') && !!document.querySelector('.legend .chip.miss')") and 'Refresh scores' in await content(p))
        await nav(p, 'dashboard', 200)
        check('Home stays short: you, search, four totals, best matches and resume tips only', await ev(p, "!document.querySelector('form[data-form=quick-chat]')") and await ev(p, "document.querySelectorAll('.content > section.card, .content > .stats').length") <= 5)
        await nav(p, 'analytics', 300)
        check('Progress says its numbers fill in once you apply, instead of showing 0%', 'These numbers fill in as you apply' in await content(p) and await ev(p, "[...document.querySelectorAll('.grid.g4 .card b')].map(b => b.innerText).join('')") == '————')
        await nav(p, 'help', 300)
        check('Help maps the six sections and explains deleting your data and moving to another device', 'Where to find things' in await content(p) and 'How do I delete my data?' in await content(p) and 'another device' in await content(p))
        await p.reload(); await settle(p)
        check('Data survives a reload', await ev(p, 'S.mode') == 'local' and await ev(p, 'Object.keys(S.jobs).length') == 7)
        await nav(p, 'jobs'); await search(p)
        check('Searching again adds nothing twice', await ev(p, 'Object.keys(S.jobs).length') == 7 and 'No new matches' in await toast(p), await toast(p))
        # ---- closed roles
        jid = await ev(p, "Object.values(S.jobs).find(j=>j.externalId==='5551').id")
        post('/__gone', {'ids': [5551]}); await p.reload(); await settle(p); await nav(p, 'jobs'); await search(p)
        check('A role the employer took down is flagged closed', await ev(p, f"S.jobs['{jid}'].closed") is True and (await lsj(p, 'jobs/' + jid)).get('closed') is True)
        await nav(p, 'job-' + jid, 400)
        check('A closed role says so and cannot be prepared', 'This role has closed' in await content(p) and await ev(p, "document.querySelector('[data-act=run-workflow]').disabled"))
        await nav(p, 'jobs'); n_open = await ev(p, "document.querySelectorAll('.job-card').length")
        check('Recommended Jobs hides closed roles by default', n_open == 6, n_open)
        post('/__gone', {'ids': []}); await nav(p, 'job-' + jid, 300); await p.click('[data-act=verify-open]'); await p.wait_for_timeout(900)
        check('“Check again” reopens a role that is listed again', await ev(p, f"S.jobs['{jid}'].closed") is False and 'Still open' in await toast(p), await toast(p))
        # ---- companies
        await nav(p, 'discover'); n_boards = await ev(p, "document.querySelectorAll('.board').length")
        await p.fill('#bd-in', 'https://jobs.lever.co/nosuchcompany'); await p.click('form[data-form=board-add] button[type=submit]'); await p.wait_for_timeout(900)
        check('Adding a company checks that its board exists', 'No public Lever board' in await toast(p), await toast(p))
        await p.fill('#bd-in', 'https://boards.greenhouse.io/acme'); await p.click('form[data-form=board-add] button[type=submit]'); await p.wait_for_timeout(500)
        check('…and refuses duplicates', 'already on your list' in await toast(p), await toast(p))
        await p.click('.board-x[data-token=missing-board]'); await p.wait_for_timeout(700)
        nrow = await lsj(p, 'notify')
        check('Removing a company is saved', await ev(p, "document.querySelectorAll('.board').length") == n_boards - 1 and 'greenhouse:missing-board' in nrow['boardsOff'], nrow.get('boardsOff'))
        # ---- prepare, approve, apply
        await nav(p, 'job-' + jid, 300)
        check('A job explains what “Prepare application” does before you press it', 'Nothing is sent to the employer until you approve it' in await content(p))
        await p.click('[data-act=run-workflow]'); await p.wait_for_function(f"S.jobs['{jid}'].stage==='AwaitingApproval'", timeout=20000); await p.wait_for_timeout(500)
        v = await ev(p, f"(()=>{{const j=S.jobs['{jid}'];const v=S.versions[j.app.versionId];return {{cov:v.coverage,skills:v.content.skills,guard:v.content.guard.length,need:j.app.answers.filter(a=>a.needsInput&&!a.a).map(a=>a.key),hash:location.hash}}}})()")
        check('Prepare application: tailored resume from profile facts only, then it stops for approval', v['hash'] == '#approvals' and v['cov'] >= 80 and set(v['skills']) <= set(prof['skills']) and 'notice' in v['need'], v)
        check('A disabled “Approve and lock” says why, step by step', 'Before you can approve' in await content(p) and 'Save answers' in await ev(p, "document.querySelector('.stripe.warn')?.innerText || ''"))
        check('Approval stays locked while required answers are missing', await ev(p, f"document.querySelector('[data-act=approve][data-id=\"{jid}\"]').disabled") and await ev(p, f"S.jobs['{jid}'].stage") == 'AwaitingApproval')
        need = await ev(p, f"S.jobs['{jid}'].app.answers.filter(a=>a.needsInput&&!a.a).map(a=>[a.id,a.key])")
        fill = {'notice': 'Immediate', 'relocate': 'Yes', 'workAuth': 'Yes'}
        for aid, key in need: await p.fill('#ans-' + aid, fill.get(key, 'Yes'))
        await p.click(f'form[data-form=answers][data-id="{jid}"] button[type=submit]'); await p.wait_for_timeout(500)
        await p.click(f'[data-act=approve][data-id="{jid}"]'); await p.wait_for_selector('[data-act=dlg-yes]'); await p.click('[data-act=dlg-yes]'); await p.wait_for_function(f"S.jobs['{jid}'].stage==='Approved'", timeout=10000)
        await p.wait_for_timeout(400); await p.click(f'[data-act=submit][data-id="{jid}"]'); await p.wait_for_selector('form[data-form=submit-result]')
        modal = await ev(p, "document.querySelector('.modal').innerText")
        check('Submit opens the official application page link with your approved answers', 'job-boards.greenhouse.io/acme/jobs/5551' in await ev(p, "[...document.querySelectorAll('.modal a')].map(a=>a.href).join(' ')") and 'Immediate' in modal, modal[:300])
        await p.click('form[data-form=submit-result] button[type=submit]'); await p.wait_for_timeout(300)
        check('An application is not marked applied without a confirmation', await ev(p, f"S.jobs['{jid}'].stage") != 'Applied')
        await p.fill('#sr-ref', 'GH-7781'); await p.click('form[data-form=submit-result] button[type=submit]'); await p.wait_for_timeout(900)
        check('With a reference number it becomes Applied, and that is saved', (await lsj(p, 'jobs/' + jid))['stage'] == 'Applied')
        vid = await ev(p, f"S.jobs['{jid}'].app.versionId"); await nav(p, 'job-' + jid); await ev(p, f"S.ui.tab['{jid}']='resume'; render()")
        async with p.expect_download() as d: await p.click(f'button[data-act=dl-pdf][data-id="{vid}"]')
        dl = await d.value
        async with p.expect_download() as d2: await p.click(f'button[data-act=dl-docx][data-id="{vid}"]')
        dl2 = await d2.value
        check('Tailored resume downloads as PDF and DOCX', dl.suggested_filename.endswith('.pdf') and dl2.suggested_filename.endswith('.docx'), (dl.suggested_filename, dl2.suggested_filename))
        await p.click('.seg [data-theme=dark]'); await p.wait_for_timeout(800)
        check('Theme choice is saved', (await lsj(p, 'settings')).get('theme') == 'dark')
        # ---- another device: download a backup here, restore it in a fresh browser
        await nav(p, 'config', 300)
        async with p.expect_download() as dx: await p.click('[data-act=export]')
        backup = await (await dx.value).path()
        ctx2, p2 = await page_for(b); await p2.goto(SITE); await settle(p2); await nav(p2, 'config', 300)
        await p2.set_input_files('#backup-file', backup); await p2.wait_for_selector('[data-act=dlg-yes]'); await p2.click('[data-act=dlg-yes]'); await p2.wait_for_timeout(1200)
        check('A backup restores everything in another browser', await ev(p2, f"S.jobs['{jid}'] && S.jobs['{jid}'].stage") == 'Applied' and await ev(p2, 'Object.keys(S.jobs).length') == 7 and await ev(p2, 'S.profile.name') == 'Asha Verma' and await ls_count(p2, 'jobs') == 7 and 'greenhouse:missing-board' in (await lsj(p2, 'notify'))['boardsOff'])
        await p2.reload(); await settle(p2)
        check('…and it is still there after a reload', await ev(p2, 'Object.keys(S.jobs).length') == 7 and await ev(p2, "document.documentElement.getAttribute('data-app-theme')") == 'dark')
        await nav(p2, 'config', 300); await p2.set_input_files('#backup-file', files=[{'name': 'x.json', 'mimeType': 'application/json', 'buffer': b'{"hello": 1}'}]); await p2.wait_for_timeout(400)
        check('A file that is not a backup is refused and changes nothing', 'not a backup' in await toast(p2) and await ev(p2, 'Object.keys(S.jobs).length') == 7, await toast(p2))
        await ctx2.close()
        await nav(p, 'alerts', 300)
        check('The old Notifications address opens Settings', await ev(p, "document.querySelector('h1').textContent") == 'Settings')
        await nav(p, 'discover'); await ev(p, "document.querySelectorAll('.content details').forEach(d => d.open = true)"); dt = await content(p)
        check('Companies & import lists every source with its status, and no server-only source', 'Where jobs come from' in dt and 'Connected' in dt and 'Scheduled search' not in dt and 'Adzuna' not in dt, dt[-600:])
        # ---- motion
        await p.set_viewport_size({'width': 1300, 'height': 520}); await nav(p, 'dashboard'); await nav(p, 'jobs', 500)
        mv = await ev(p, "({hidden:document.querySelectorAll('.rv:not(.rv-in)').length, still:document.getElementById('app').classList.contains('still')})")
        await ev(p, "document.getElementById('main').scrollTo(0, 99999)"); await p.wait_for_timeout(900)
        mv2 = await ev(p, "({hidden:document.querySelectorAll('.rv:not(.rv-in)').length, shown:document.querySelectorAll('.rv.rv-in').length, prog:getComputedStyle(document.getElementById('scroll-prog')).transform, scrolled:document.getElementById('top').classList.contains('scrolled')})")
        check('Scroll animations: cards below the fold rise in as you reach them; the header tracks progress', mv['hidden'] >= 1 and not mv['still'] and mv2['hidden'] == 0 and mv2['shown'] >= 1 and mv2['scrolled'] and mv2['prog'] not in ('none', 'matrix(0, 0, 0, 1, 0, 0)'), (mv, mv2))
        await ev(p, "render()"); await p.wait_for_timeout(200)
        check('Redrawing the same page does not replay animations or hide anything', await ev(p, "document.getElementById('app').classList.contains('still') && document.querySelectorAll('.rv').length === 0"))
        await p.set_viewport_size({'width': 1300, 'height': 900})
        ctxr, pr = await page_for(b, reduced_motion='reduce'); await pr.goto(SITE); await settle(pr); await nav(pr, 'config', 300); await pr.set_input_files('#backup-file', backup); await pr.wait_for_selector('[data-act=dlg-yes]'); await pr.click('[data-act=dlg-yes]'); await pr.wait_for_timeout(1000); await nav(pr, 'jobs', 400)
        check('With “reduce motion” on, nothing is hidden or animated in', await ev(pr, "document.querySelectorAll('.rv').length") == 0 and await ev(pr, "document.querySelectorAll('.job-card').length") >= 5)
        await ctxr.close()
        # ---- phone layout
        # a phone is its own browser, so give it the same data the way a person would: restore the backup
        ctxm, pm = await page_for(b, width=375, height=812); await pm.goto(SITE); await settle(pm)
        wide = [('first visit', await ev(pm, "document.documentElement.scrollWidth - innerWidth"))]
        await nav(pm, 'config', 300); await pm.set_input_files('#backup-file', backup); await pm.wait_for_selector('[data-act=dlg-yes]'); await pm.click('[data-act=dlg-yes]'); await pm.wait_for_timeout(1200)
        for h in ['dashboard', 'discover', 'jobs', 'job-' + jid, 'approvals', 'tracker', 'config', 'profile']:
            await nav(pm, h, 300); wide.append((h, await ev(pm, "Math.max(document.documentElement.scrollWidth - innerWidth, document.getElementById('main').scrollWidth - document.getElementById('main').clientWidth)")))
        check('Phone width (375px): no page scrolls sideways', all(w <= 1 for _, w in wide), wide)
        check('Phone: Help and Ask AI shrink to icons so the header does not crowd', await ev(pm, "getComputedStyle(document.querySelector('.top .icon-btn.labeled span')).display") == 'none')
        await pm.click('.menu-btn'); await pm.wait_for_timeout(300)
        check('Phone: the menu opens over a backdrop and closes when you tap outside', await ev(pm, "document.getElementById('rail').classList.contains('open') && getComputedStyle(document.querySelector('.rail-shade')).display === 'block'"))
        await pm.mouse.click(350, 400); await pm.wait_for_timeout(300)
        check('…and closes', not await ev(pm, "document.getElementById('rail').classList.contains('open')"))
        await ctxm.close()
        # ---- Gemini (optional AI)
        await nav(p, 'config'); await ev(p, "document.getElementById('ai-card').open = true"); await p.fill('#cfg-aikey', 'AIza-test'); await p.check('#cfg-public'); await p.click('form[data-form=settings-ai] button[type=submit]'); await p.wait_for_timeout(300)
        await nav(p, 'preferences'); await p.fill('#prefs-text', 'Python developer roles in Hyderabad, 4-7 LPA'); await p.click('form[data-form=prefs-nl] button[type=submit]'); await p.wait_for_timeout(800)
        check('Optional Gemini key powers AI features', await ev(p, "S.ui.prefDraft && S.ui.prefDraft.engine") == 'ai')
        await p.click('[data-act=prefs-discard]'); GEM['mode'] = '429'
        await p.click('form[data-form=prefs-nl] button[type=submit]'); await p.wait_for_timeout(800)
        check('If Gemini hits its free limit, the local engine takes over', await ev(p, "S.ui.prefDraft && S.ui.prefDraft.engine") == 'local' and 'limit' in (await toast(p)).lower())
        GEM['mode'] = 'ok'; await p.click('[data-act=prefs-discard]')
        check('Configuration no longer offers sample data', 'sample' not in (await ev(p, "(location.hash='config', render(), document.querySelector('.content').innerText)")).lower())
        await nav(p, 'config', 300)
        async with p.expect_download() as dx: await p.click('[data-act=export]')
        dlx = await dx.value; raw = open(await dlx.path(), encoding='utf-8').read(); ex = json.loads(raw)
        check('The data export holds everything stored for you, and leaves the AI key out', all(k in ex for k in ('sourceSettings', 'chat', 'notifications', 'jobs', 'originalResumes', 'profile', 'preferences')) and 'AIza-test' not in raw, list(ex.keys()))
        # ---- delete my data
        await nav(p, 'config', 300)
        check('Settings says the data stays in this browser and offers backup, restore and delete', 'Stored in this browser only' in await content(p) and await ev(p, "!!document.querySelector('[data-act=export]') && !!document.querySelector('#backup-file') && !!document.querySelector('[data-act=delete-all]') && !document.querySelector('.danger-zone')"))
        await p.click('[data-act=delete-all]'); await p.fill('#dlg-input', 'DELETE'); await p.click('[data-act=dlg-yes]'); await p.wait_for_timeout(800)
        left = await ev(p, "Object.keys(localStorage).filter(k => k.startsWith('aca:') && k !== 'aca:theme')")
        check('Delete my data clears this browser, keeping only the light/dark choice', await ev(p, 'Object.keys(S.jobs).length') == 0 and await ev(p, '!S.profile') and not [k for k in left if not k.startswith('aca:logs') and not k.startswith('aca:notifs')], left)
        await ctx.close()
        await b.close()
    failed = sum(1 for r in RES if not r[1])
    print(f"\n==== site: {len(RES) - failed} passed, {failed} failed, {len(ERR)} page errors ====")
    for e in ERR[:12]: print(e)
    raise SystemExit(1 if failed or ERR else 0)
asyncio.run(main())
