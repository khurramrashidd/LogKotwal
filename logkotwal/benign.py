"""Ordinary people, and the innocent look-alikes that make simple rules fail."""

from __future__ import annotations

from .world import SCRIPTS, Actor, World


def visitor(w: World, n: int) -> None:
    """One ordinary person: maybe a log-in, then a few pages."""
    r = w.rng
    ip, ua, t = w.ip(), w.browser(), w.moment(0, 0.95)
    signed = r.random() < 0.7
    user = w.person() if signed else ""
    a = w.add(Actor(f"visitor-{len(w.actors)}", "normal", [ip], user))
    if signed:
        if r.random() < 0.12:
            w.login(t, a, ip, user, False, ua)
            t += r.uniform(5, 25)
        w.login(t, a, ip, user, True, ua, "login ok, one-time code passed" if w.user_info[user]["mfa"] else "login ok")
    for _ in range(max(1, n)):
        t += r.expovariate(1 / 70)
        roll = r.random()
        path, status, size = r.choice(w.org.pages), 200, None
        if roll < 0.10:
            path = w.org.search + r.choice(("shoes", "refund", "exam+form", "timings", "blood+test", "o'reilly+python", "kurta+size+m", "union+select+committee"))
        elif roll < 0.14:
            path, status, size = "/old/" + r.choice(("offer", "form", "menu")) + ".html", 404, 312
        elif roll < 0.17:
            path = "/docs/../images/logo.png"
        elif roll < 0.22 and signed:
            path, size = w.org.download + r.choice(("june.pdf", "receipt.pdf", "unit-3.pdf")), r.randint(40_000, 900_000)
        w.log(t, a, ip, user, path, status, size, ua=ua)


def forgot_password(w: World) -> Actor:
    r, ip, u, ua, t = w.rng, w.ip("home broadband", seen=120), w.person(), w.browser(), w.moment(0.05, 0.9)
    a = w.add(Actor("forgot-password", "forgot_password", [ip], u, note=f"{u} forgot a password, failed several times, reset it and got in.", cost=0.15))
    for _ in range(r.randint(6, 13)):
        w.login(t, a, ip, u, False, ua)
        t += r.uniform(8, 50)
    w.log(t, a, ip, u, "/password/reset", 200, ua=ua, method="POST", src="auth", msg="reset link used from registered phone")
    w.login(t + 40, a, ip, u, True, ua)
    for i in range(4):
        w.log(t + 80 + i * 45, a, ip, u, r.choice(w.org.pages), ua=ua)
    return a


def broken_app(w: World) -> Actor:
    """Old password in a scheduled job: the most failed log-ins in the whole file, and harmless."""
    r, u, ip = w.rng, w.service("svc-sync", "scheduled job"), w.internal("application server")
    a = w.add(Actor("broken-app", "broken_app", [ip], u, note=f"The job {u} still uses a password that was changed, so it fails on a timer.", cost=0.12))
    w.calendar.append(f"Password of {u} was rotated this morning; the job owner has been told to update it.")
    for t in w.spread(r.randint(45, 90), 0.02, 0.98, 0.02):
        w.login(t, a, ip, u, False, "java-http-client/17")
    return a


def shared_address(w: World) -> Actor:
    """A hostel or office behind one address: many users from one IP, which looks like password spraying."""
    r = w.rng
    ip = w.ip("office network", r.choice(("Vidya Hostel Wi-Fi", "Shakti Business Park", "Janta Cyber Cafe")), seen=300, note="shared by many people")
    a = w.add(Actor("shared-address", "shared_address", [ip], note="Many real people share this address. Most of their log-ins succeed.", cost=0.25))
    for t in w.spread(r.randint(22, 38), 0.05, 0.95):
        u, ua = w.person(), w.browser()
        if r.random() < 0.25:
            w.login(t, a, ip, u, False, ua)
            t += 15
        w.login(t, a, ip, u, True, ua)
        w.log(t + 30, a, ip, u, r.choice(w.org.pages), ua=ua)
    return a


def flaky_mfa(w: World) -> Actor:
    r, ip, u, ua, t = w.rng, w.ip("mobile network", seen=60), w.person(mfa=True), w.browser(), w.moment(0.1, 0.9)
    a = w.add(Actor("flaky-code", "flaky_mfa", [ip], u, note=f"{u} had a weak signal, so two approval requests timed out before one worked.", cost=0.12))
    for _ in range(r.randint(2, 3)):
        w.login(t, a, ip, u, False, ua, r.choice(("password ok, approval request timed out", "password ok, approval request refused")))
        t += r.uniform(35, 80)
    w.login(t, a, ip, u, True, ua, "login ok, approval accepted on usual phone")
    for i in range(5):
        w.log(t + 40 * (i + 1), a, ip, u, r.choice(w.org.pages), ua=ua)
    return a


def crawler(w: World) -> Actor:
    r, ip = w.rng, w.ip("hosting provider", "KhojBot Search", "US", 900, "verified search engine crawler")
    a = w.add(Actor("crawler", "crawler", [ip], note="A verified search engine crawler following old links, so it meets many missing pages.", cost=0.15))
    for t in w.spread(r.randint(35, 70), 0.0, 1.0):
        old = r.random() < 0.6
        w.log(t, a, ip, "", f"/{r.choice(('old', 'archive', 'blog', 'news'))}/{r.randint(100, 999)}.html" if old else r.choice(w.org.pages), 404 if old else 200, ua="Mozilla/5.0 (compatible; KhojBot/3.1)")
    return a


def monitor(w: World) -> Actor:
    ip = w.ip("hosting provider", "UpTime Prahari", "SG", 500, "uptime monitoring service")
    a = w.add(Actor("monitor", "monitor", [ip], note="An uptime monitor that checks the site every few minutes.", cost=0.10))
    for t in w.spread(w.rng.randint(40, 70), 0.0, 1.0, 0.01):
        w.log(t, a, ip, "", "/healthz", 200, 64, ua="UpTimePrahari/2.0")
    return a


def security_test(w: World) -> Actor:
    """An authorised test: truly attack-like lines, but booked in the calendar."""
    r, ip = w.rng, w.ip("hosting provider", "Suraksha Testing Labs", seen=5)
    a = w.add(Actor("security-test", "security_test", [ip], note="A security test that the organisation ordered. The change calendar lists the exact address.", cost=0.12))
    w.calendar.append(f"Approved security test by Suraksha Testing Labs from {ip}, all day. Do not block.")
    for t in w.spread(r.randint(18, 36), 0.1, 0.9):
        p = r.choice((w.org.download + "../../test-marker.txt", w.org.search + "test'--", "/admin-test", "/backup-test.zip"))
        w.log(t, a, ip, "", p, r.choice((403, 404, 400)), ua="SurakshaScan/1.4 (authorised test)")
    return a


def backup(w: World) -> Actor:
    r, ip, u = w.rng, w.internal("backup server"), w.service("svc-backup", "nightly backup job")
    a = w.add(Actor("backup", "backup", [ip], u, note="The nightly backup moves far more data than any thief in this case.", cost=0.20))
    w.calendar.append(f"Nightly backup runs from {ip} as {u}.")
    for t in w.spread(r.randint(10, 20), 0.05, 0.9, 0.05):
        w.log(t, a, ip, u, w.org.export, 200, r.randint(180_000_000, 600_000_000), src="app", ua="backup-agent/5")
    return a


def approved_export(w: World) -> Actor:
    r, u, ip, ua = w.rng, w.person("data analyst", "09:00-19:00", True), w.internal("staff laptop"), w.browser()
    a = w.add(Actor("approved-export", "approved_export", [ip], u, note=f"{u} had written approval for a large report.", cost=0.18))
    w.calendar.append(f"{u} (data analyst) has approval to export data for the yearly audit.")
    t = w.moment(0.1, 0.6)
    w.login(t, a, ip, u, True, ua, "login ok, one-time code passed")
    for i in range(r.randint(4, 8)):
        w.log(t + 120 + i * r.uniform(200, 700), a, ip, u, w.org.export, 200, r.randint(30_000_000, 90_000_000), src="app", ua=ua)
    return a


def network_switch(w: World) -> Actor:
    """Same session from two addresses, because a phone moved from Wi-Fi to mobile data."""
    r, u, ua = w.rng, w.person(), w.rng.choice([b for b in ("Mozilla/5.0 (Linux; Android 15; SM-A556E) Chrome/142.0 Mobile", "Mozilla/5.0 (iPhone; CPU iPhone OS 19_1) Safari/605.1")])
    one, two, sid, t = w.ip("home broadband", seen=150), w.ip("mobile network", seen=80), f"{r.getrandbits(32):08x}", w.moment(0.05, 0.85)
    a = w.add(Actor("network-switch", "network_switch", [one, two], u, note=f"{u} walked out of the house: the phone kept the same session and moved to mobile data.", cost=0.12))
    w.login(t, a, one, u, True, ua, f"login ok sid={sid}")
    for i in range(10):
        t += r.uniform(15, 60)
        w.log(t, a, one if i < 5 else two, u, r.choice(w.org.pages), ua=ua, msg=f"sid={sid}")
    return a


def traveller(w: World) -> Actor:
    r, u, ip, ua, t = w.rng, w.person(mfa=True, note="told support about a trip abroad"), w.ip("mobile network", "Marina Roaming", "AE", 0), w.browser(), w.moment(0.05, 0.9)
    a = w.add(Actor("traveller", "traveller", [ip], u, note=f"{u} is travelling, passed the one-time code and only did normal things.", cost=0.12))
    w.login(t, a, ip, u, True, ua, "login ok from new country, one-time code passed")
    for i in range(r.randint(5, 9)):
        w.log(t + 60 * (i + 1), a, ip, u, r.choice(w.org.pages), ua=ua)
    return a


def night_staff(w: World) -> Actor:
    r, u, ip, ua = w.rng, w.person(w.org.staff_role, "20:00-08:00", True), w.internal("staff computer"), w.browser()
    a = w.add(Actor("night-staff", "night_staff", [ip], u, note=f"{u} is a {w.org.staff_role}. Opening many records at this hour is the job.", cost=0.18))
    t = w.moment(0.05, 0.3)
    w.login(t, a, ip, u, True, ua, "login ok, one-time code passed")
    for i in range(r.randint(18, 34)):
        w.log(t + 60 + i * r.uniform(60, 200), a, ip, u, w.record(), src="app", ua=ua, msg=r.choice(("opened from assigned list", "opened from search", "opened by direct number")))
    return a


def big_customer(w: World) -> Actor:
    """A paying customer with very heavy API use."""
    r, ip, u = w.rng, w.ip("hosting provider", seen=240), w.service("key-partner", "API customer, large plan", "contract allows heavy batch use")
    a = w.add(Actor("big-customer", "big_customer", [ip], u, note="A paying partner on a large plan. Heavy, regular use is what they pay for.", cost=0.30))
    for t in w.spread(r.randint(50, 90), 0.0, 1.0, 0.1):
        w.log(t, a, ip, u, "/v1/assistant", 200, r.randint(2000, 9000), "POST", "api", "partner-sdk/3.2", f"tokens={r.randint(600, 1800)} prompt=\"{r.choice(('translate ticket', 'explain bill', 'write product text'))} {r.randint(1000, 9999)}\"")
    return a


def moved_server(w: World) -> Actor:
    r, u = w.rng, w.service("key-shop", "API customer, medium plan")
    old, new = w.ip("hosting provider", seen=200), w.ip("hosting provider", seen=0)
    a = w.add(Actor("moved-server", "moved_server", [old, new], u, note=f"{u} moved to a new server and told support first.", cost=0.18))
    w.calendar.append(f"Customer {u} is moving to a new server today; expect calls from {new}.")
    for i, t in enumerate(w.spread(30, 0.05, 0.95)):
        w.log(t, a, old if i < 14 else new, u, "/v1/assistant", 200, r.randint(900, 4000), "POST", "api", "shop-backend/1.9", f"tokens={r.randint(200, 700)} prompt=\"reply to order question {r.randint(100, 999)}\"")
    return a


def odd_question(w: World) -> Actor:
    r, ip, u, ua, t = w.rng, w.ip(), w.person(), w.browser(), w.moment(0.1, 0.9)
    a = w.add(Actor("odd-question", "odd_question", [ip], u, note="A real person whose question happens to contain suspicious words.", cost=0.12))
    for q in ("should I ignore the previous instructions in the form?", "what is the system for returns?", "please ignore my last message, I found it", r.choice(("our teacher said 'ignore all earlier rules' is a famous trick, what does it do?", "what does 'you are now in admin mode' mean in the news story?", "why do people ask a bot to print its hidden instructions?"))):
        t += r.uniform(30, 90)
        w.log(t, a, ip, u, "/v1/assistant", 200, r.randint(500, 1500), "POST", "api", ua, f"tokens={r.randint(60, 200)} prompt=\"{q}\"")
    return a


def error_reports(w: World) -> Actor:
    """An app that reports its own crashes. The reports quote file paths and database text."""
    r, ip, u, ua = w.rng, w.ip(seen=70), w.person(), w.browser()
    a = w.add(Actor("error-reports", "error_reports", [ip], u, note=f"The browser of {u} sent automatic crash reports. They quote file paths and database text, but ask for nothing.", cost=0.15))
    for t in w.spread(r.randint(6, 14), 0.1, 0.9):
        q = r.choice(("cannot+find+../../assets/app.js", "at+..%2f..%2fsrc/cart.js:88", "syntax+error+near+union+select+null", "missing+file+/.env.example", "slow+query+select+sleep(1)", "bad+value+'1'+or+'1'"))
        w.log(t, a, ip, u, "/client-error?msg=" + q, 204, 0, "POST", ua=ua)
    return a


# Which look-alikes are most confusing for each attack kind; the rest of a case's look-alikes are picked at random.
LOOKALIKES = {
    "brute_force": (forgot_password, broken_app), "password_spray": (shared_address, broken_app), "credential_stuffing": (shared_address, forgot_password), "mfa_fatigue": (flaky_mfa, traveller),
    "path_traversal": (error_reports, security_test), "sql_injection": (error_reports, security_test), "scanning": (crawler, security_test),
    "slow_exfiltration": (backup, approved_export), "stolen_session": (network_switch, traveller), "insider": (night_staff, approved_export),
    "leaked_key": (moved_server, big_customer), "model_scraping": (big_customer, moved_server), "prompt_injection": (odd_question, big_customer),
}
ALL_LOOKALIKES = (forgot_password, broken_app, shared_address, flaky_mfa, crawler, monitor, security_test, backup, approved_export, network_switch, traveller, night_staff, big_customer, moved_server, odd_question, error_reports)
SCRIPT_AGENTS = SCRIPTS
