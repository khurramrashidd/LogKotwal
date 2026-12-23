"""Flask app for LogKotwal: pages, the case room, contests, certificates, tools and the JSON API.

The answer to a case is never sent to the browser before the case is finished."""

from __future__ import annotations

import hashlib
import json
import secrets
import threading
import time
from collections import Counter
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import quote

from flask import Blueprint, Flask, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from itsdangerous import BadSignature, URLSafeSerializer

from . import (
    APP_NAME,
    APP_URL,
    APP_VERSION,
    AUTHOR,
    CHECKED,
    COMPANY,
    OLD_REPO_URL,
    REPO_URL,
    ROOT,
    SISTER_APPS,
    STATIC,
    agents,
    bench,
    charts,
    coach,
    config,
    content,
    dataset,
    feeds,
    game,
    llm,
    logread,
    md,
    plugins,
    report,
    rules,
)
from . import services as sv
from .attacks import FAMILIES, REGISTRY
from .case import CLEAN, LEVELS, Settings
from .content import tr
from .episode import COUNT_BY, MAX_STEPS, replay
from .guard import UsageGuard
from .store import SQLiteBackend, Store, firestore_from_service_account
from .stories import STORIES
from .world import IST

web = Blueprint("web", __name__)
api = Blueprint("api", __name__, url_prefix="/api")
LANGS = {"en": "English", "hi": "हिन्दी", "ur": "اردو"}
COACH_LANGS = {**LANGS, "hinglish": "Hinglish"}
SPEECH = {"en": "en-IN", "hi": "hi-IN", "ur": "ur-IN"}
OPEN_MODES = ("practice", "lesson", "story")  # hints and settings are shown only here
DUEL_STEPS, DUEL_SECONDS = 10, 75
BY = {"pollinations": "Pollinations AI", "cloudflare": "Cloudflare AI", "groq": "Groq AI", "gemini": "Gemini AI", "openrouter": "OpenRouter AI"}

ERRORS = {
    "err_login": ("Sign-in did not work. Please try again.", "साइन-इन नहीं हुआ। दोबारा कोशिश कीजिए।", "سائن اِن نہیں ہوا۔ دوبارہ کوشش کریں۔"),
    "err_blocked": ("This account is blocked. Write to ibtidaatech@gmail.com.", "यह खाता बंद है। ibtidaatech@gmail.com पर लिखिए।", "یہ اکاؤنٹ بند ہے۔ ibtidaatech@gmail.com پر لکھیں۔"),
    "err_name": ("Enter a name of at least 2 letters, without links or phone numbers.", "कम से कम 2 अक्षर का नाम लिखिए, बिना लिंक या फ़ोन नंबर।", "کم از کم 2 حروف کا نام لکھیں، بغیر لنک یا فون نمبر۔"),
    "err_name_taken": ("Someone here already uses that name.", "यहाँ यह नाम कोई और ले चुका है।", "یہاں یہ نام کوئی اور لے چکا ہے۔"),
    "err_form": ("Something in the form is missing or wrong.", "फ़ॉर्म में कुछ छूटा या ग़लत है।", "فارم میں کچھ رہ گیا یا غلط ہے۔"),
    "err_gone": ("This case is no longer on the server. The free server clears cases after a quiet period. Please start a new one.", "यह केस अब सर्वर पर नहीं है। मुफ़्त सर्वर कुछ देर बाद केस हटा देता है। नया शुरू कीजिए।", "یہ کیس اب سرور پر نہیں ہے۔ مفت سرور کچھ دیر بعد کیس ہٹا دیتا ہے۔ نیا شروع کریں۔"),
    "err_room": ("No contest with that code.", "इस कोड का कोई मुक़ाबला नहीं।", "اس کوڈ کا کوئی مقابلہ نہیں۔"),
    "err_room_over": ("This contest is over.", "यह मुक़ाबला ख़त्म हो चुका है।", "یہ مقابلہ ختم ہو چکا ہے۔"),
    "err_room_full": ("This contest is full.", "यह मुक़ाबला भर चुका है।", "یہ مقابلہ بھر چکا ہے۔"),
    "err_played": ("You have already opened this case. Each one can be played once.", "आप यह केस खोल चुके हैं। हर केस एक ही बार खेला जा सकता है।", "آپ یہ کیس کھول چکے ہیں۔ ہر کیس ایک ہی بار کھیلا جا سکتا ہے۔"),
    "err_not_passed": ("The average is below 70, so there is no certificate this time. Practise and try again.", "औसत 70 से कम है, इसलिए इस बार प्रमाणपत्र नहीं। अभ्यास करके फिर कोशिश कीजिए।", "اوسط 70 سے کم ہے، اس لیے اس بار سرٹیفکیٹ نہیں۔ مشق کر کے پھر کوشش کریں۔"),
    "err_adult": ("A public page is only for people aged 18 or older. Tick the box to confirm.", "सार्वजनिक पेज सिर्फ़ 18 या उससे ज़्यादा उम्र वालों के लिए है। पुष्टि के लिए टिक कीजिए।", "عوامی صفحہ صرف 18 یا زیادہ عمر والوں کے لیے ہے۔ تصدیق کے لیے نشان لگائیں۔"),
    "err_handle": ("Choose a page name of 3 to 30 small letters, digits or hyphens.", "पेज का नाम 3 से 30 छोटे अंग्रेज़ी अक्षर, अंक या हाइफ़न का रखिए।", "صفحے کا نام 3 سے 30 چھوٹے انگریزی حروف، ہندسے یا ہائفن کا رکھیں۔"),
    "err_handle_taken": ("That page name is taken.", "यह नाम लिया जा चुका है।", "یہ نام لیا جا چکا ہے۔"),
    "err_phone": ("Remove the phone number: public pages must not show one.", "फ़ोन नंबर हटाइए: सार्वजनिक पेज पर नंबर नहीं दिखना चाहिए।", "فون نمبر ہٹائیں: عوامی صفحے پر نمبر نہیں دکھنا چاہیے۔"),
    "err_short": ("Write a little more.", "थोड़ा और लिखिए।", "تھوڑا اور لکھیں۔"),
    "err_nolog": ("No line looked like an Apache, Nginx or SSH log. Check the format below.", "कोई पंक्ति Apache, Nginx या SSH लॉग जैसी नहीं लगी। नीचे का रूप देखिए।", "کوئی سطر Apache، Nginx یا SSH لاگ جیسی نہیں لگی۔ نیچے کی شکل دیکھیں۔"),
    "err_big": ("That is more than 3 MB. Send a smaller part of the log.", "यह 3 MB से ज़्यादा है। लॉग का छोटा हिस्सा भेजिए।", "یہ 3 MB سے زیادہ ہے۔ لاگ کا چھوٹا حصہ بھیجیں۔"),
    "err_ai": ("No AI opponent is available right now. The rule agents above have already played this case.", "अभी कोई AI प्रतिद्वंद्वी उपलब्ध नहीं है। ऊपर के नियम वाले एजेंट यह केस खेल चुके हैं।", "ابھی کوئی AI حریف دستیاب نہیں ہے۔ اوپر کے اصول والے ایجنٹ یہ کیس کھیل چکے ہیں۔"),
    "err_busy": ("Someone else's AI match is running. Try again in a minute.", "किसी और का AI मुक़ाबला चल रहा है। एक मिनट बाद कोशिश कीजिए।", "کسی اور کا AI مقابلہ چل رہا ہے۔ ایک منٹ بعد کوشش کریں۔"),
    "limit": ("Too many tries. Please wait about {m} minutes.", "बहुत ज़्यादा कोशिशें। लगभग {m} मिनट रुकिए।", "بہت زیادہ کوششیں۔ تقریباً {m} منٹ رکیں۔"),
    "need_login": ("Please sign in first.", "पहले साइन-इन कीजिए।", "پہلے سائن اِن کریں۔"),
}


# ------------------------------------------------------------------ helpers
def lang() -> str:
    return getattr(g, "lang", "en")


def L(en: str, hi: str, ur: str) -> str:  # noqa: N802
    return tr((en, hi, ur), lang())


def store() -> Store:
    return current_app.extensions["lk_store"]


def guard() -> UsageGuard:
    return current_app.extensions["lk_guard"]


def arcade() -> game.Arcade:
    return current_app.extensions["lk_arcade"]


def address() -> str:
    """The visitor's address. On Render the proxy sets CF-Connecting-IP and X-Forwarded-For."""
    fwd = [x.strip() for x in request.headers.get("X-Forwarded-For", "").split(",") if x.strip()]
    if fwd and config.get_secret("RENDER"):
        return request.headers.get("CF-Connecting-IP", "").strip() or fwd[0]
    return request.remote_addr or "unknown"


def vid() -> str:
    """A random id in this browser's signed cookie. It owns the cases that are being played."""
    if "vid" not in session:
        session["vid"] = "v" + secrets.token_urlsafe(12)
        session.permanent = True
    return session["vid"]


def who() -> str:
    return g.user["id"] if g.user else vid()


def err(key: str, **p) -> str:
    return tr(ERRORS.get(key, ERRORS["err_form"]), lang()).format(**p)


class Limited(Exception):
    pass


def use(action: str) -> None:
    if not guard().try_use(address(), action):
        raise Limited(action)


def ai_ok() -> bool:
    """True while this visitor still has AI uses this hour; after that the built-in answer is used."""
    return guard().try_use(address(), "ai")


def cloud() -> bool:
    return guard().allow_daily("cloud_text")


def current_user() -> dict | None:
    u = store().get("users", session.get("uid"))
    if u and u.get("blocked"):
        session.clear()
        return None
    return u


def login_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user:
            flash(err("need_login"), "info")
            return redirect(url_for("web.login", next=request.path))
        return fn(*a, **kw)
    return inner


def admin_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user or not g.user.get("admin"):
            abort(403)
        return fn(*a, **kw)
    return inner


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def safe_next(target: str | None, default: str = "/account") -> str:
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target and "\n" not in target and "\t" not in target:
        return target
    return default


def lang_url(code: str) -> str:
    args = {k: v for k, v in request.args.items() if k != "lang"} | {"lang": code}
    return request.path + "?" + "&".join(f"{quote(k)}={quote(str(v))}" for k, v in args.items())


def signer() -> URLSafeSerializer:
    return URLSafeSerializer(current_app.secret_key, salt="score-card")


def kind_title(kind: str) -> str:
    return tr(content.KINDS[kind][0], lang()) if kind in content.KINDS else REGISTRY[kind].title if kind in REGISTRY else kind


def form() -> dict:
    return {k: v for k, v in request.form.items() if k != "csrf"}


def piece(name: str, extra: dict | None = None, **ctx):
    return jsonify(ok=True, html=render_template("out.html", piece=name, **ctx), **(extra or {}))


def fail(key: str, code: int = 400, **p):
    return jsonify(ok=False, error=err(key, **p)), code


def _file(data, mime: str, name: str) -> Response:
    return Response(data, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


# ------------------------------------------------------------------ app
def _make_store(app: Flask) -> Store:
    if app.config.get("STORE") is not None:
        return app.config["STORE"]
    info = config.firebase_service_account()
    if info:
        try:
            return Store(firestore_from_service_account(info, config.FIRESTORE_APP))
        except Exception as exc:  # noqa: BLE001 - a bad key must not take the site down
            app.logger.error("Firestore unavailable, using SQLite: %s", exc)
    return Store(SQLiteBackend(config.DB_PATH))


def _secret_key(st: Store) -> str:
    if config.secret_key_env():
        return config.secret_key_env()
    meta = st.get("meta", "secret")
    if meta and meta.get("key"):
        return meta["key"]
    key = secrets.token_hex(32)
    st.insert("meta", {"key": key}, "secret")
    return key


def _asset_version() -> str:
    h = hashlib.sha1()
    for path in sorted([*(STATIC / "css").glob("*.css"), *(STATIC / "js").glob("*.js")]):
        h.update(path.read_bytes())
    return h.hexdigest()[:10]


def X(*x):  # noqa: N802 - a three-language text chosen later
    return x


def create_app(test_config: dict | None = None) -> Flask:
    plugins.load()
    app = Flask(APP_NAME, root_path=str(ROOT), static_folder="static", template_folder="templates")
    app.config.update(MAX_CONTENT_LENGTH=4 * 1024 * 1024, MAX_FORM_MEMORY_SIZE=4 * 1024 * 1024, SEND_FILE_MAX_AGE_DEFAULT=86400, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True, PERMANENT_SESSION_LIFETIME=timedelta(days=90))
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    st = _make_store(app)
    app.extensions["lk_store"] = st
    app.extensions["lk_guard"] = app.config.get("GUARD") or UsageGuard()
    app.extensions["lk_asset"] = _asset_version()
    app.secret_key = _secret_key(st)
    app.extensions["lk_arcade"] = game.Arcade(hashlib.sha256(f"cases:{app.secret_key}".encode()).hexdigest()[:20])
    app.extensions["lk_duel"] = threading.Semaphore(1)
    app.extensions["lk_tidied"] = ""
    app.config["SESSION_COOKIE_SECURE"] = bool(config.get_secret("RENDER")) and not app.config.get("TESTING")
    app.jinja_env.filters["md"] = md.render
    app.jinja_env.filters["pct"] = lambda v: "-" if v is None else f"{100 * v:.0f}%"
    app.jinja_env.filters["pts"] = lambda v: "-" if v is None else f"{100 * v:.0f}"
    app.jinja_env.filters["num"] = lambda v: f"{v:,}"

    @app.before_request
    def _before():
        chosen = request.args.get("lang", "")
        if chosen not in LANGS:
            chosen = request.cookies.get("lang", "")
        if chosen not in LANGS:
            chosen = request.accept_languages.best_match(list(LANGS)) or "en"
        g.lang = chosen
        if request.path.startswith("/static/"):
            return
        g.user = None if request.path.startswith("/api/") else current_user()
        if request.method == "POST" and not request.path.startswith("/api/"):
            sent = request.headers.get("X-CSRF") or request.form.get("csrf") or ""
            if not session.get("csrf") or not secrets.compare_digest(sent.encode(), session["csrf"].encode()):
                abort(400)

    @app.after_request
    def _after(resp: Response):
        if request.args.get("lang") in LANGS:
            resp.set_cookie("lang", request.args["lang"], max_age=60 * 60 * 24 * 365, samesite="Lax")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Permissions-Policy", "microphone=(), camera=(), geolocation=()")
        if request.path.startswith("/api/"):
            resp.headers["Access-Control-Allow-Origin"] = "*"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        elif not request.path.startswith("/static/") and (g.get("user") or request.method == "POST" or request.path.startswith(("/case/", "/exam", "/contest", "/progress"))):
            resp.headers["Cache-Control"] = "private, no-store"
        return resp

    @app.context_processor
    def _ctx():
        lg = lang()
        return {"L": L, "tr": lambda x: tr(x, lg), "lang": lg, "dir": "rtl" if lg == "ur" else "ltr", "LANGS": LANGS, "COACH_LANGS": COACH_LANGS, "speech_lang": SPEECH[lg], "APP_NAME": APP_NAME, "APP_VERSION": APP_VERSION, "APP_URL": APP_URL,
                "REPO_URL": REPO_URL, "OLD_REPO_URL": OLD_REPO_URL, "COMPANY": COMPANY, "AUTHOR": AUTHOR, "SISTER_APPS": SISTER_APPS, "CHECKED": CHECKED, "C": content, "user": g.get("user"), "csrf": csrf_token(), "lang_url": lang_url,
                "store_kind": store().kind, "ASSET_V": app.extensions["lk_asset"], "kind_title": kind_title, "LEVELS": list(LEVELS), "FAMILIES": list(FAMILIES), "KIND_LIST": sorted(REGISTRY), "BY": BY, "STORIES": STORIES, "MAX_STEPS": MAX_STEPS,
                "google_config": config.firebase_web_config() if config.firebase_service_account() else None, "dev_login": config.dev_login(), "whatsapp": lambda t: f"https://wa.me/?text={quote(t)}"}

    pages = {400: (X("That page has expired", "यह पेज पुराना हो गया", "یہ صفحہ پرانا ہو گیا"), X("Go back, reload the page and try again.", "पीछे जाकर पेज दोबारा खोलिए।", "پیچھے جا کر صفحہ دوبارہ کھولیں۔")),
             403: (X("Not allowed", "अनुमति नहीं", "اجازت نہیں"), X("This page is for the admin.", "यह पेज एडमिन के लिए है।", "یہ صفحہ ایڈمن کے لیے ہے۔")),
             404: (X("Page not found", "पेज नहीं मिला", "صفحہ نہیں ملا"), X("The link may be old, or the owner switched it off.", "लिंक पुराना हो सकता है, या मालिक ने बंद कर दिया।", "لنک پرانا ہو سکتا ہے، یا مالک نے بند کر دیا۔")),
             405: (X("Not possible", "यह संभव नहीं", "یہ ممکن نہیں"), X("Start again from the home page.", "मुख्य पेज से फिर शुरू कीजिए।", "مرکزی صفحے سے پھر شروع کریں۔")),
             413: (ERRORS["err_big"], X("", "", "")), 500: (X("Something broke", "कुछ गड़बड़ हो गई", "کچھ خرابی ہو گئی"), X("Please try again in a minute.", "एक मिनट बाद कोशिश कीजिए।", "ایک منٹ بعد کوشش کریں۔"))}

    def make(code):
        def handler(e):
            title, text = (tr(x, lang()) for x in pages[code])
            if wants_json():
                return jsonify(ok=False, error=f"{title}. {text}".strip()), code
            return render_template("error.html", code=code, title=title, text=text), code
        return handler

    for code in pages:
        app.register_error_handler(code, make(code))

    @app.errorhandler(Limited)
    def _limited(e):
        msg = err("limit", m=guard().minutes_until_free(address(), str(e)))
        return (jsonify(ok=False, error=msg), 429) if wants_json() else (render_template("error.html", code=429, title=msg, text=""), 429)

    @app.errorhandler(sv.Problem)
    def _problem(e):
        msg = err(e.key, **e.params)
        if wants_json():
            return jsonify(ok=False, error=msg), 400
        flash(msg, "error")
        return redirect(safe_next(request.form.get("back"), "/"))

    app.register_blueprint(web)
    app.register_blueprint(api)
    return app


def wants_json() -> bool:
    return request.path.startswith(("/api/", "/do/")) or request.path.endswith("/act") or request.is_json


# ================================================================== starting and playing cases
def pick(value, allowed, default=""):
    return value if value in allowed else default


def dial(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return min(1.0, max(0.0, x / 100)) if x == x else None


@web.post("/play/start")
def play_start():
    f, a = form(), arcade()
    mode = pick(f.get("mode"), ("practice", "ranked", "daily", "lesson", "story"), "practice")
    use("start")
    if mode == "practice":
        seed = f.get("seed", "").strip()
        dials = {k: dial(f.get(k)) for k in bench.DIALS} if f.get("dials") == "1" else {}
        s = Settings(seed=int(seed) if seed.isdigit() and len(seed) < 13 else secrets.randbelow(1 << 31), level=pick(f.get("level"), LEVELS, "easy"), kind=pick(f.get("kind"), (*REGISTRY, CLEAN)), family=pick(f.get("family"), FAMILIES) if not f.get("kind") else "", org=pick(f.get("org"), content.ORGS),
                     rush=True if f.get("rush") == "1" else None, traps=True if f.get("traps") == "1" else None, adaptive=f.get("adaptive") == "1", **dials)
        return redirect(url_for("web.case_page", gid=a.open(vid(), mode, s).id))
    if mode == "ranked":
        open_ = [x for x in a.unfinished(vid(), "ranked") if x.ep.steps]
        if open_:
            flash(L("Finish this ranked case first. Leaving it would not be fair to others.", "पहले यह रैंक वाला केस पूरा कीजिए। छोड़ना दूसरों के साथ ठीक नहीं होगा।", "پہلے یہ رینک والا کیس مکمل کریں۔ چھوڑنا دوسروں کے ساتھ ٹھیک نہیں ہو گا۔"), "info")
            return redirect(url_for("web.case_page", gid=open_[0].id))
        return redirect(url_for("web.case_page", gid=a.open(vid(), mode, a.hidden(level=pick(f.get("level"), LEVELS, "easy"))).id))
    if mode == "daily":
        day = sv.ist_today().isoformat()
        old = [x for x in a.games.values() if x.owner == vid() and x.mode == "daily" and x.ref == day]
        if old:
            return redirect(url_for("web.case_page", gid=old[0].id))
        if sv.daily_done(store(), day, who()):
            return redirect(url_for("web.daily"))
        if f.get("name"):
            session["nick"] = sv.good_name(f["name"])
        return redirect(url_for("web.case_page", gid=a.open(vid(), mode, daily_settings(day), day).id))
    if mode == "lesson":
        les = next((x for x in content.LESSONS if x[0] == f.get("key")), None) or abort(404)
        return redirect(url_for("web.case_page", gid=a.open(vid(), mode, Settings(seed=secrets.randbelow(1 << 31), **les[3]), les[0]).id))
    st = STORIES.get(f.get("key", "")) or abort(404)
    return redirect(url_for("web.case_page", gid=a.open(vid(), mode, Settings(seed=secrets.randbelow(1 << 31), story=f["key"], **st["settings"]), f["key"]).id))


def daily_settings(day: str) -> Settings:
    n = datetime.fromisoformat(day).toordinal()
    seed = int(hashlib.sha256(f"{arcade().space}:{day}".encode()).hexdigest()[:10], 16)
    return arcade().hidden(seed=seed, level=("easy", "medium", "medium", "hard", "medium", "hard", "expert")[n % 7])


def my_game(gid: str) -> game.Game:
    x = arcade().get(gid, vid())
    if not x:
        raise sv.Problem("err_gone")
    return x


@web.get("/case/<gid>")
def case_page(gid: str):
    x = my_game(gid)
    if x.ep.done:
        return redirect(url_for("web.case_result", gid=gid))
    s = x.ep.case.settings
    return render_template("case.html", x=x, brief=x.ep.case.brief(), org=x.ep.case.world.org, count_by=COUNT_BY, open_mode=x.mode in OPEN_MODES, settings=s, kinds_by_family={f: [k for k in sorted(REGISTRY) if REGISTRY[k].family == f] for f in FAMILIES})


@web.post("/case/<gid>/act")
def case_act(gid: str):
    use("act")
    x = my_game(gid)
    d = request.get_json(silent=True)
    if not isinstance(d, dict) or not isinstance(d.get("args") or {}, dict):
        return fail("err_form")
    out = x.ep.act(str(d.get("tool", ""))[:20], d.get("args") or {})
    out.pop("result", None)
    if x.ep.done:
        finish(x)
        out["next"] = url_for("web.case_result", gid=gid)
    return jsonify(out)


HINTS = (("Read the calendar, then count the lines by address with status 4xx. Look up every suspect before you name it.", "कैलेंडर पढ़िए, फिर 4xx वाली पंक्तियाँ पते से गिनिए। नाम लेने से पहले हर संदिग्ध को देखिए।", "کیلنڈر پڑھیں، پھر 4xx والی سطریں پتے سے گنیں۔ نام لینے سے پہلے ہر مشتبہ کو دیکھیں۔"),
         ("Look in this area: {f}.", "इस दिशा में देखिए: {f}।", "اس سمت میں دیکھیں: {f}۔"), ("Look for this sign: {s}", "यह निशानी ढूँढिए: {s}", "یہ نشانی تلاش کریں: {s}"))


@web.post("/do/hint")
def do_hint():
    x = my_game(form().get("gid", ""))
    if x.mode not in OPEN_MODES or x.ep.done or x.hints >= len(HINTS) or x.ep.steps_left < 4:
        return fail("err_form")
    c = x.ep.case
    text = tr(HINTS[x.hints], lang()).format(f=tr(content.FAMILIES[c.family], lang()), s=tr(content.KINDS[c.kind][1], lang()) if c.kind in content.KINDS else REGISTRY[c.kind].sign)
    x.hints += 1
    x.ep.steps += 2
    return jsonify(ok=True, text=text, steps_left=x.ep.steps_left, left=len(HINTS) - x.hints)


def finish(x: game.Game) -> None:
    """Saves a finished case where it belongs. Runs once per case."""
    if x.saved:
        return
    x.saved = True
    r, st, uid = x.ep.result, store(), g.user["id"] if g.user else ""
    if x.mode == "daily":
        sv.save_daily(st, x.ref, who(), uid, g.user["name"] if g.user else session.get("nick") or L("Guest", "मेहमान", "مہمان"), r["score"], r["solved"], r["steps"])
    if x.mode == "room":
        sv.room_score(st, x.ref, session.get("room_as", {}).get(x.ref, who()), x.index, r["score"])
    if x.mode == "exam":
        e = arcade().exams.get(x.ref)
        if e and len(e.results) == x.index:
            e.results.append(sv.slim(x))
    if uid:
        for b in sv.save_result(st, uid, sv.slim(x)):
            flash(L("New badge", "नया बैज", "نیا بیج") + ": " + tr(content.BADGES[b][1], lang()), "success")
    if current_app.extensions["lk_tidied"] != sv.ist_today().isoformat():
        current_app.extensions["lk_tidied"] = sv.ist_today().isoformat()
        sv.tidy(st)


@web.get("/case/<gid>/result")
def case_result(gid: str):
    x = my_game(gid)
    if not x.ep.done:
        return redirect(url_for("web.case_page", gid=gid))
    finish(x)
    r, ans, c = x.ep.result, replay(x.ep), x.ep.case
    if x.duel is None:
        x.duel = [{"name": n, **bench.play(agents.RULE_AGENTS[n], c.settings)} for n in ("loudest", "keywords", "veteran")]
    cited = [ln for i in (x.ep.verdict.evidence if x.ep.verdict else []) if (ln := c.line(i))]
    proof = [c.line(i) for i in ans["evidence"][:8]]
    token = signer().dumps([round(r["score"], 3), int(r["solved"]), c.settings.level, x.mode, x.ref if x.mode == "daily" else ""])
    return render_template("result.html", x=x, r=r, ans=ans, case=c, cited=cited, proof=proof, timeline=charts.timeline(c, ans, lang()), share={"url": f"{APP_URL}/s/{token}", "image": f"/s/{token}.png?lang={lang()}"}, v=x.ep.verdict, open_mode=x.mode in OPEN_MODES, weights=score_weights(), nxt=next_step(x), today=sv.ist_today().isoformat())


def score_weights() -> dict:
    from .score import WEIGHTS
    return WEIGHTS


def next_step(x: game.Game) -> str:
    if x.mode == "room":
        return url_for("web.contest_room", code=x.ref)
    return {"daily": "/daily", "exam": "/exam", "lesson": "/learn", "story": "/breaches#stories"}.get(x.mode, "/play")


@web.post("/do/explain")
def do_explain():
    f = form()
    x = my_game(f.get("gid", ""))
    if not x.ep.done:
        return fail("err_form")
    lg = pick(f.get("in"), COACH_LANGS, lang())
    ans = replay(x.ep)
    a = coach.explain(x.ep.result, ans, [x.ep.case.line(i).text() for i in ans["evidence"][:6]], lg, cloud, ai_ok())
    return piece("answer", a=a, answer_lang=lg)


@web.post("/do/duel")
def do_duel():
    x = my_game(form().get("gid", ""))
    if not x.ep.done:
        return fail("err_form")
    if x.ai is None:
        ready = [k for k, v in llm.configured().items() if v and k != "pollinations"]
        if config.ai_offline() or not ready:
            return fail("err_ai", 503)
        gate = current_app.extensions["lk_duel"]
        if not gate.acquire(blocking=False):
            return fail("err_busy", 429)
        try:
            use("duel")
            x.ai = ai_duel(x.ep.case.settings, ready)
        finally:
            gate.release()
        if x.ai is None:
            return fail("err_ai", 503)
    return piece("duel", d=x.ai, me=x.ep.result)


def ai_duel(s: Settings, ready: list[str]) -> dict | None:
    """Lets the first working AI service play the same case, with a small budget."""
    end, used = time.monotonic() + DUEL_SECONDS, Counter()

    def chat(messages: list[dict]) -> str:
        if time.monotonic() > end or not cloud():
            raise TimeoutError
        text = "\n\n".join(f"{'YOU' if m['role'] == 'assistant' else 'TOOL ANSWER'}: {m['content']}" for m in messages[1:])[-14000:]
        system = messages[0]["content"] + f"\nYou have only {DUEL_STEPS} steps in this match, so give your verdict by step {DUEL_STEPS - 1}."
        for name in ready:
            try:
                out = llm.PROVIDERS[name](system, text + "\n\nYour next JSON:", 500)
            except Exception:  # noqa: BLE001 - next service
                continue
            if out:
                used[name] += 1
                return out
        raise TimeoutError

    row = bench.play(agents.llm_agent(chat, keep=8), s, DUEL_STEPS)
    if not used:
        return None
    return {**row, "by": BY[used.most_common(1)[0][0]]}


# ------------------------------------------------------------------ shared score card (nothing is stored: the link holds the numbers)
def _card(token: str) -> dict:
    try:
        score, solved, level, mode, day = signer().loads(token)
        if level in LEVELS and 0 <= float(score) <= 1:
            return {"score": float(score), "solved": bool(solved), "level": level, "mode": str(mode)[:10], "day": str(day)[:10]}
    except (BadSignature, ValueError, TypeError):
        pass
    abort(404)


@web.get("/s/<token>.png")
def card_png(token: str):
    c = _card(token)
    use("pdf")
    from . import pdf
    return Response(pdf.card(c, lang()), mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})


@web.get("/s/<token>")
def card_page(token: str):
    return render_template("card.html", c=_card(token), token=token)


# ================================================================== pages
@web.get("/")
def home():
    st = store()
    return render_template("home.html", day=sv.ist_today(), done=sv.daily_done(st, sv.ist_today().isoformat(), who()) if session.get("vid") or g.user else None, best=next(iter(boards()), None), players=st.count("users"))


@web.get("/play")
def play():
    return render_template("play.html")


@web.get("/daily")
def daily():
    st, day = store(), sv.ist_today()
    before = (day - timedelta(days=1)).isoformat()
    return render_template("daily.html", day=day, level=daily_settings(day.isoformat()).level, mine=sv.daily_done(st, day.isoformat(), who()), today_rows=sv.daily_board(st, day.isoformat()), before=sv.daily_board(st, before)[:10], streak=sv.daily_streak(st, g.user["id"]) if g.user else 0, nick=session.get("nick", ""))


@web.get("/learn")
def learn():
    return render_template("learn.html", kinds_of={f: [k for k, a in REGISTRY.items() if a.family == f] for f in FAMILIES})


@web.get("/rules")
def rules_page():
    return render_template("rules.html", R=rules)


@web.post("/do/rule")
def do_rule():
    use("rule")
    f = request.form
    try:
        conds = [[a, b, n] for a, b, n in zip(f.getlist("field"), f.getlist("op"), f.getlist("n"), strict=True) if a and n]
        rule = rules.Rule.parse({"by": f.get("by"), "all": f.get("all") != "0", "conditions": conds, "skip": f.getlist("skip")})
        r = rules.test_rule(rule, pick(f.get("family"), FAMILIES), pick(f.get("level"), LEVELS), start=secrets.randbelow(1 << 30))
    except (ValueError, TypeError):
        return fail("err_form")
    return piece("rule", {"rule": r["rule"]}, r=r)


@web.get("/check-logs")
def check_logs():
    return render_template("check_logs.html", sample=logread.SAMPLE)


@web.post("/do/logs")
def do_logs():
    use("rule")
    up = request.files.get("file")
    raw = up.read(logread.MAX_BYTES + 1) if up and up.filename else request.form.get("text", "").encode()
    if len(raw) > logread.MAX_BYTES:
        return fail("err_big", 413)
    r = logread.read(raw.decode("utf-8", "replace"))
    return piece("logs", r=r, T=logread.TITLES, A=logread.ADVICE) if r["read"] else fail("err_nolog")


@web.get("/breaches")
def breaches():
    q = sv.clean(request.args.get("q"), 60)
    return render_template("breaches.html", b=feeds.BREACHES.get(), k=feeds.BUGS.get(), bugs=feeds.find_bugs(q), q=q)


@web.get("/report")
def report_page():
    fill = {}
    x = arcade().get(request.args.get("case", ""), vid())
    if x and x.ep.done and x.ep.case.kind != CLEAN:
        c, ans = x.ep.case, replay(x.ep)
        first = min((ln for ln in c.lines if ln.bad), key=lambda ln: ln.ts)
        fill = {"org": c.world.org.name, "kind": c.kind, "started": datetime.fromtimestamp(first.ts, IST).strftime("%Y-%m-%dT%H:%M"), "noticed": datetime.fromtimestamp(c.world.end, IST).strftime("%Y-%m-%dT%H:%M"), "sources": ", ".join(t[0] for t in ans["culprits"][:10]), "lines": ", ".join(ans["evidence"][:8])}
    return render_template("report.html", fill=fill)


REPORT_FIELDS = {"org": 120, "contact": 120, "started": 16, "noticed": 16, "reported": 16, "systems": 400, "sources": 600, "lines": 400, "what": 2000, "impact": 800, "actions": 1200, "kind": 40}


def report_check(f: dict) -> tuple[dict, list[tuple[bool, str]], dict]:
    d = {k: sv.clean(f.get(k), n) for k, n in REPORT_FIELDS.items()}
    types = sorted({int(x) for x in request.form.getlist("types") if x.isdigit() and int(x) < len(content.CERTIN_TYPES)})
    d["types"] = [content.CERTIN_TYPES[i] for i in types]

    def when(k):
        try:
            return datetime.strptime(d[k], "%Y-%m-%dT%H:%M")
        except ValueError:
            return None

    n, r = when("noticed"), when("reported")
    took = (r - n).total_seconds() / 3600 if n and r else None
    fit = content.CERTIN_FIT.get(d["kind"])
    checks = [(took is not None and 0 <= took <= 6, L("Reported within 6 hours of noticing it", "पता चलने के 6 घंटे के अंदर रिपोर्ट", "پتہ چلنے کے 6 گھنٹے کے اندر رپورٹ")), (bool(types), L("At least one incident type is chosen", "कम से कम एक घटना का प्रकार चुना", "کم از کم ایک واقعے کی قسم چنی"))]
    if fit and types:
        checks.append((bool(set(types) & set(fit)), L("The type fits this attack", "प्रकार इस हमले से मेल खाता है", "قسم اس حملے سے میل کھاتی ہے")))
    checks += [(bool(when("started") and n and when("started") <= n), L("Start time and noticed time make sense", "शुरू और पता चलने का समय ठीक है", "شروع اور پتہ چلنے کا وقت ٹھیک ہے")), (len(d["what"].split()) >= 15, L("What happened is described in at least 15 words", "क्या हुआ, कम से कम 15 शब्दों में लिखा", "کیا ہوا، کم از کم 15 الفاظ میں لکھا")),
               (bool(d["sources"] and d["lines"]), L("Addresses and log lines are given as evidence", "सबूत के लिए पते और लॉग की पंक्तियाँ दीं", "ثبوت کے لیے پتے اور لاگ کی سطریں دیں")), (bool(d["impact"]), L("Impact is stated, even if it is not known yet", "असर लिखा, चाहे अभी पता न हो", "اثر لکھا، چاہے ابھی معلوم نہ ہو")),
               (len(d["actions"].split()) >= 5, L("Actions taken so far are listed", "अब तक के क़दम लिखे", "اب تک کے قدم لکھے")), (bool(d["contact"]), L("A contact person is named", "संपर्क व्यक्ति का नाम दिया", "رابطے کے شخص کا نام دیا"))]
    return d, checks, {"took": took, "due": (n + timedelta(hours=6)).strftime("%d %b %Y, %H:%M") if n else ""}


@web.post("/do/report")
def do_report():
    use("rule")
    d, checks, t = report_check(form())
    return piece("report", d=d, checks=checks, t=t, score=round(100 * sum(ok for ok, _ in checks) / len(checks)))


@web.post("/report.pdf")
def report_pdf():
    use("pdf")
    from . import pdf
    d, _, t = report_check(form())
    return _file(pdf.incident(d, t, request.form.get("practice") == "1"), "application/pdf", "Incident-report.pdf")


@web.get("/interview")
def interview():
    return render_template("interview.html", qs=content.INTERVIEW)


@web.post("/do/interview")
def do_interview():
    use("rule")
    f = form()
    i, text = f.get("i", ""), sv.clean(f.get("answer"), 3000)
    if not i.isdigit() or int(i) >= len(content.INTERVIEW):
        return fail("err_form")
    if len(text) < 20:
        return fail("err_short")
    a = coach.interview_tip(int(i), text, lang(), cloud, ai_ok())
    return piece("interview", m=coach.mark(int(i), text), a=a)


@web.get("/coach")
def coach_page():
    return render_template("coach.html")


@web.post("/do/chat")
def do_chat():
    use("rule")
    f = form()
    msg = sv.clean(f.get("message"), 1500)
    if len(msg) < 2:
        return fail("err_short")
    a = coach.chat(msg, pick(f.get("in"), COACH_LANGS, lang()), cloud, ai_ok())
    return jsonify(ok=True, html=str(md.render(a.text)), by=BY.get(a.provider, L("LogKotwal, without AI", "LogKotwal, बिना AI", "LogKotwal، بغیر AI")), crisis=a.crisis)


# ------------------------------------------------------------------ leaderboard and research
def boards() -> list[dict]:
    """Agents: the reference results in this repository plus submitted runs."""
    rows = [{"name": d["agent"], "kind": d["kind"], "date": d["date"], "s": d["summary"], "url": "", "model": "", "trained_on": ""} for d in report.load_all()]
    rows += [{"name": r["name"], "kind": "submitted", "date": r["created"][:10], "s": r["summary"], "url": r.get("url", ""), "model": r.get("model", ""), "trained_on": r.get("trained_on", "")} for r in sv.runs_board(store())]
    return sorted(rows, key=lambda r: -r["s"]["score"])


@web.get("/leaderboard")
def leaderboard():
    rows = boards()
    return render_template("leaderboard.html", rows=rows, ai_missing=not any(r["kind"] != "rules" for r in rows), players={lv: sv.players_board(store(), lv) for lv in LEVELS}, today=sv.daily_board(store(), sv.ist_today().isoformat())[:10], need=sv.MIN_RANKED, window=sv.WINDOW)


@web.get("/research")
def research():
    rows = report.load_all()
    return render_template("research.html", rows=rows, sweeps={d: charts.sweep(rows, d, lang()) for d in bench.DIALS}, dials=bench.DIALS, calibration=charts.calibration(rows, lang()), traps=[r for r in rows if r.get("traps")], colour=charts.colour_of(rows))


@web.get("/submit")
def submit():
    return render_template("submit.html", n=config.RUN_CASES)


@web.get("/dataset.zip")
def dataset_zip():
    use("data")
    return _file(_dataset(), "application/zip", "LogKotwal-dataset.zip")


_data: dict[str, bytes] = {}
_data_lock = threading.Lock()


def _dataset() -> bytes:
    with _data_lock:
        if "zip" not in _data:
            _data["zip"] = dataset.build(200)
        return _data["zip"]


# ------------------------------------------------------------------ contests
@web.get("/contest")
def contest():
    code = sv.clean(request.args.get("code"), 10).upper()
    if code:
        return redirect(url_for("web.contest_room", code=code))
    mine = [r for r in store().all("rooms") if r.get("host") == who() or who() in r["players"]]
    return render_template("contest.html", mine=sorted(mine, key=lambda r: r["created"], reverse=True)[:12])


@web.post("/contest/new")
def contest_new():
    use("post")
    f = form()
    code = sv.new_room(store(), who(), f.get("title"), f.get("level"), f.get("family"), f.get("cases"), f.get("days"), arcade().seed)
    return redirect(url_for("web.contest_room", code=code))


@web.get("/contest/<code>")
def contest_room(code: str):
    r = sv.room(store(), code)
    people, teams = sv.room_board(r)
    ctx = {"r": r, "me": r["players"].get(who()), "people": people, "teams": teams, "host": r["host"] == who(), "nick": g.user["name"] if g.user else session.get("nick", "")}
    return render_template("contest_board.html" if request.args.get("part") == "board" else "contest_room.html", **ctx)


@web.post("/contest/<code>/join")
def contest_join(code: str):
    use("post")
    f = form()
    sv.join_room(store(), code, who(), f.get("name"), f.get("team"))
    session["nick"] = sv.good_name(f.get("name"))
    return redirect(url_for("web.contest_room", code=code.upper()))


@web.post("/contest/<code>/play/<int:i>")
def contest_play(code: str, i: int):
    use("start")
    r = sv.room(store(), code)
    old = [x for x in arcade().games.values() if x.owner == vid() and x.mode == "room" and x.ref == r["id"] and x.index == i]
    if old:
        return redirect(url_for("web.case_page", gid=old[0].id))
    sv.room_started(store(), code, who(), i)
    seed, level = r["cases"][i]
    session["room_as"] = {**dict(list(session.get("room_as", {}).items())[-5:]), r["id"]: who()}
    return redirect(url_for("web.case_page", gid=arcade().open(vid(), "room", arcade().hidden(seed=seed, level=level, family=r["family"]), r["id"], i).id))


@web.get("/contest/<code>/results.csv")
def contest_csv(code: str):
    r = sv.room(store(), code)
    people, _ = sv.room_board(r)
    rows = ["name,team,cases played,average score"] + [",".join('"' + str(dataset.safe(v)).replace('"', '""') + '"' for v in (p["name"], p["team"], p["done"], round(100 * p["score"]))) for p in people]
    return _file("\ufeff" + "\n".join(rows), "text/csv", f"LogKotwal-{r['id']}.csv")


# ------------------------------------------------------------------ certificate
@web.get("/exam")
def exam():
    e = arcade().exams.get(session.get("exam", ""))
    if e and e.owner != vid():
        e = None
    mean = sum(r["score"] for r in e.results) / len(e.results) if e and e.results else None
    return render_template("exam.html", e=e, mean=mean, pass_mark=sv.PASS_MARK, done=bool(e and len(e.results) == len(e.cases)), nick=g.user["name"] if g.user else session.get("nick", ""))


@web.post("/exam/start")
def exam_start():
    use("start")
    session["exam"] = arcade().exam(vid()).id
    return redirect(url_for("web.exam_next"))


@web.route("/exam/next", methods=["GET", "POST"])
def exam_next():
    e = arcade().exams.get(session.get("exam", ""))
    if not e or e.owner != vid() or len(e.results) >= len(e.cases):
        return redirect(url_for("web.exam"))
    e.touched, i = time.time(), len(e.results)
    old = [x for x in arcade().games.values() if x.mode == "exam" and x.ref == e.id and x.index == i]
    return redirect(url_for("web.case_page", gid=(old[0] if old else arcade().open(vid(), "exam", e.cases[i], e.id, i)).id))


@web.post("/exam/certificate")
def exam_certificate():
    use("post")
    e = arcade().exams.get(session.get("exam", ""))
    if not e or e.owner != vid() or len(e.results) < len(e.cases):
        raise sv.Problem("err_gone")
    if not e.cert:
        e.cert = sv.new_cert(store(), g.user["id"] if g.user else "", form().get("name"), e.results)
    return redirect(url_for("web.verify", code=e.cert))


@web.get("/verify")
def verify_form():
    code = sv.clean(request.args.get("code"), 20).upper()
    return redirect(url_for("web.verify", code=code)) if code else render_template("verify.html", c=None, code="")


@web.get("/verify/<code>")
def verify(code: str):
    return render_template("verify.html", c=store().get("certs", code.upper()), code=code[:20].upper())


@web.get("/verify/<code>/certificate.pdf")
def certificate_pdf(code: str):
    c = store().get("certs", code.upper()) or abort(404)
    use("pdf")
    from . import pdf
    return _file(pdf.certificate(c), "application/pdf", f"LogKotwal-{c['id']}.pdf")


# ================================================================== accounts
@web.get("/progress")
def progress():
    rows = (g.user.get("results") or []) if g.user else []
    return render_template("progress.html", sk=sv.skills(rows), rows=rows[::-1][:20], got=(g.user or {}).get("badges") or [], streak=sv.daily_streak(store(), g.user["id"]) if g.user else 0, trend=charts.trend(rows, lang()), certs=store().where("certs", uid=g.user["id"]) if g.user else [])


@web.get("/login")
def login():
    return render_template("login.html") if not g.user else redirect(url_for("web.account"))


def _start(u: dict) -> None:
    keep = {k: session[k] for k in ("vid", "exam", "nick", "room_as") if k in session}
    session.clear()
    session.permanent = True
    session.update(keep | {"uid": u["id"], "csrf": secrets.token_urlsafe(24)})


@web.post("/auth/google")
def auth_google():
    if not config.firebase_service_account():
        return fail("err_login")
    use("login")
    body = request.get_json(silent=True) or {}
    try:
        info = verify_google_token(str(body.get("token", "")))
    except Exception:  # noqa: BLE001 - any bad token
        return fail("err_login", 401)
    _start(sv.sign_in(store(), info["uid"], info.get("name", ""), info.get("email", ""), bool(info.get("email_verified")), config.admin_emails()))
    return jsonify(ok=True, next=safe_next(body.get("next"), "/progress"))


def verify_google_token(token: str) -> dict:
    """Checks a Firebase ID token (tests replace this)."""
    import firebase_admin
    from firebase_admin import auth, credentials

    try:
        firebase_admin.get_app()
    except ValueError:
        info = config.firebase_service_account()
        firebase_admin.initialize_app(credentials.Certificate(info), {"projectId": info.get("project_id")})
    return auth.verify_id_token(token, clock_skew_seconds=10)


@web.post("/auth/dev")
def auth_dev():
    if not config.dev_login():
        abort(404)
    admin = request.form.get("as") == "admin"
    email = next(iter(config.admin_emails())) if admin else "student@example.com"
    _start(sv.sign_in(store(), "dev-admin" if admin else "dev-student", "Test Admin" if admin else "Test Student", email, True, config.admin_emails()))
    return redirect("/admin" if admin else "/progress")


@web.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.home"))


@web.get("/account")
@login_required
def account():
    return render_template("account.html", pub=g.user.get("public") or {})


@web.post("/account/<what>")
@login_required
def account_do(what: str):
    uid, f, st = g.user["id"], form(), store()
    if what == "name":
        sv.rename(st, uid, f.get("name"))
    elif what == "public":
        sv.save_public(st, uid, f)
    elif what == "delete":
        sv.delete_account(st, uid)
        session.clear()
        return redirect(url_for("web.home"))
    else:
        abort(404)
    flash(L("Saved.", "सहेजा गया।", "محفوظ ہو گیا۔"), "success")
    return redirect(url_for("web.account"))


@web.get("/me/export.json")
@login_required
def me_export():
    return _file(json.dumps(sv.export(store(), g.user["id"]), ensure_ascii=False, indent=2), "application/json", "LogKotwal-my-data.json")


@web.get("/u/<handle>")
def public_page(handle: str):
    p = sv.public_page(store(), handle)
    return render_template("public.html", p=p) if p else abort(404)


@web.get("/admin")
@admin_required
def admin():
    return render_template("admin.html", a=sv.admin_view(store()), daily=sv.daily_board(store(), sv.ist_today().isoformat()), games=len(arcade().games), runs=len(arcade().runs), feeds={"breaches": bool(feeds.BREACHES.data), "bugs": bool(feeds.BUGS.data)}, ai=llm.configured())


@web.post("/admin/<what>")
@admin_required
def admin_do(what: str):
    sv.admin_do(store(), what, form().get("id", ""))
    return redirect(url_for("web.admin"))


@web.get("/feedback")
def feedback():
    return render_template("feedback.html")


@web.post("/feedback")
def feedback_post():
    use("post")
    f = form()
    sv.add_feedback(store(), g.user["id"] if g.user else "", f.get("text"), f.get("rating"), lang())
    flash(L("Thank you.", "धन्यवाद।", "شکریہ۔"), "success")
    return redirect(url_for("web.feedback"))


@web.get("/about")
def about():
    return render_template("about.html")


@web.get("/developers")
def developers():
    return render_template("developers.html")


@web.get("/offline")
def offline():
    return render_template("error.html", code="", title=L("No internet", "इंटरनेट नहीं है", "انٹرنیٹ نہیں ہے"), text=L("Cases need a connection. Lessons that you opened before still work.", "केस के लिए कनेक्शन चाहिए। पहले खोले हुए पाठ चलते हैं।", "کیس کے لیے کنکشن چاہیے۔ پہلے کھولے ہوئے سبق چلتے ہیں۔"))


# ================================================================== files that browsers and search engines ask for
@web.get("/manifest.webmanifest")
def manifest():
    icon = [{"src": "/static/img/icon-192.png", "sizes": "192x192"}]
    body = {"name": f"{APP_NAME} by {COMPANY['name']}", "short_name": APP_NAME, "start_url": "/?source=pwa", "scope": "/", "display": "standalone", "background_color": "#F6F8FC", "theme_color": "#0F4784", "lang": "en-IN",
            "description": "Practise finding attackers in made-up server logs, and test AI agents on the same cases.", "categories": ["education", "security"],
            "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"}, {"src": "/static/img/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "shortcuts": [{"name": "Daily case", "url": "/daily", "icons": icon}, {"name": "Play", "url": "/play", "icons": icon}, {"name": "Learn", "url": "/learn", "icons": icon}]}
    return Response(json.dumps(body, ensure_ascii=False), mimetype="application/manifest+json")


OFFLINE_PAGES = ["/offline", "/learn"]


@web.get("/sw.js")
def service_worker():
    body = (STATIC / "js" / "sw.js").read_text(encoding="utf-8").replace("__ASSET__", current_app.extensions["lk_asset"]).replace("__PAGES__", json.dumps(OFFLINE_PAGES))
    return Response(body, mimetype="application/javascript", headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@web.get("/favicon.ico")
def favicon():
    return send_from_directory(STATIC / "img", "favicon.ico", mimetype="image/x-icon")


@web.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /env/\nDisallow: /admin\nDisallow: /case/\nDisallow: /me/\nDisallow: /s/\nSitemap: {APP_URL}/sitemap.xml\n", mimetype="text/plain")


PUBLIC_PAGES = ["/", "/play", "/daily", "/learn", "/rules", "/check-logs", "/breaches", "/report", "/interview", "/coach", "/leaderboard", "/research", "/submit", "/contest", "/exam", "/verify", "/about", "/developers", "/feedback", "/progress"]


@web.get("/sitemap.xml")
def sitemap():
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{APP_URL}{u}</loc></url>" for u in PUBLIC_PAGES) + "</urlset>", mimetype="application/xml")


@web.get("/healthz")
def healthz():
    return jsonify(ok=True, app=APP_NAME, version=APP_VERSION, storage=store().kind)


# ================================================================== JSON API for submitted agents
def _body() -> dict:
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


@api.get("/v1/info")
def api_info():
    return jsonify(ok=True, name=APP_NAME, version=APP_VERSION, engine=bench.ENGINE, tools=list(agents_tools()), kinds=[*sorted(REGISTRY), CLEAN], levels=list(LEVELS), max_steps=MAX_STEPS, cases_per_run=config.RUN_CASES, instructions=agents.SYSTEM)


def agents_tools():
    from .episode import TOOLS
    return TOOLS


@api.post("/v1/runs")
def api_run_start():
    use("run")
    d = _body()
    try:
        r = arcade().start_run(address(), sv.good_name(d.get("name"), 60), sv.clean(d.get("model"), 80), sv.safe_url(d.get("url", "")), sv.clean(d.get("trained_on"), 160))
    except RuntimeError:
        return jsonify(ok=False, error="Many runs are going on. Try again in 10 minutes."), 503
    return jsonify(ok=True, run=r.id, token=r.token, cases=len(r.cases), max_steps=MAX_STEPS, act=f"/api/v1/runs/{r.id}/act", note="Send the token as 'Authorization: Bearer ...'. Marks appear when all cases are finished. The run is lost if it is idle for 6 hours or the server restarts.")


@api.post("/v1/runs/<rid>/act")
def api_run_act(rid: str):
    r = arcade().runs.get(rid)
    sent = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not r or not secrets.compare_digest(sent.encode(), r.token.encode()):
        return jsonify(ok=False, error="Unknown run or wrong token."), 404
    d = _body()
    if not isinstance(d.get("args") or {}, dict):
        return jsonify(ok=False, error="args must be an object"), 400
    out = arcade().run_act(r, str(d.get("tool", ""))[:20], d.get("args") or {})
    if out["run_done"]:
        if not store().get("runs", r.id):
            sv.save_run(store(), r, bench.summary(r.rows))
        out["summary"] = store().get("runs", r.id)["summary"]
        out["leaderboard"] = f"{APP_URL}/leaderboard"
    return jsonify(out)


@api.get("/v1/leaderboard")
def api_board():
    return jsonify(ok=True, agents=[{"name": r["name"], "type": r["kind"], "model": r["model"], "trained_on": r["trained_on"], "date": r["date"], "score": r["s"]["score"], "score_range": r["s"]["score_range"], "solved": r["s"]["solved"], "cases": r["s"]["cases"], "engine": r["s"]["engine"]} for r in boards()])


@api.route("/v1/<path:_x>", methods=["OPTIONS"])
def api_options(_x: str):
    return Response(status=204)
