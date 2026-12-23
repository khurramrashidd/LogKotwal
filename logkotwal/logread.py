"""Checks a person's own server log: Apache or Nginx access logs, and SSH log-in lines.

Rules only, in memory, nothing stored and nothing sent to an AI. A finding is a hint to look
closer, never proof."""

from __future__ import annotations

import ipaddress
import re
from collections import Counter, defaultdict
from urllib.parse import unquote_plus

MAX_BYTES = 3 * 1024 * 1024
MAX_LINES = 30_000
WEB = re.compile(r'^(?P<ip>[0-9a-fA-F.:]{3,45}) \S+ (?P<user>\S+) \[(?P<time>[^\]]{10,40})\] "(?P<method>[A-Z]{3,10}) (?P<path>\S{1,4000})[^"]{0,20}" (?P<status>\d{3}) (?P<size>\d+|-)(?: "(?P<ref>[^"]{0,2000})" "(?P<ua>[^"]{0,1000})")?')
SSH = re.compile(r"sshd(?:-session)?\[\d+\]: (?P<what>Failed password|Accepted \w+|Invalid user)(?: for)?(?: invalid user)? ?(?P<user>\S{1,64})? from (?P<ip>[0-9a-fA-F.:]{3,45})")
CHECKS = (
    ("path_traversal", 3, re.compile(r"(?:\.\.[/\\]){2,}|\.\.;/|/etc/passwd|\.\.\.\.//|win\.ini|%00", re.I)),
    ("sql_injection", 3, re.compile(r"union[\s/*]+(?:all[\s/*]+)?select|'\s*(?:or|and)\s*'?\d?|waitfor\s+delay|sleep\s*\(\s*\d|information_schema|'\s*--", re.I)),
    ("code_injection", 3, re.compile(r"\$\{jndi:|<\?php|/bin/(?:ba)?sh|cmd\.exe|;\s*(?:wget|curl)\s|\{\{.{1,40}\}\}", re.I)),
    ("script_injection", 2, re.compile(r"<script|onerror\s*=|javascript:", re.I)),
    ("scanning", 1, re.compile(r"^/(?:\.env|\.git|\.aws|wp-login|wp-admin|xmlrpc|phpmyadmin|admin\.php|actuator|server-status|backup|config\.(?:json|php|yml)|vendor/phpunit|cgi-bin|boaform|HNAP1)", re.I)),
)
TITLES = {
    "path_traversal": ("Tries to read files outside the site folder", "साइट के फ़ोल्डर के बाहर की फ़ाइल पढ़ने की कोशिश", "سائٹ کے فولڈر سے باہر کی فائل پڑھنے کی کوشش"),
    "sql_injection": ("Database tricks in web addresses (SQL injection)", "वेब पते में डेटाबेस की चाल (SQL injection)", "ویب پتے میں ڈیٹابیس کی چال (SQL injection)"),
    "code_injection": ("Tries to run commands on the server", "सर्वर पर कमांड चलाने की कोशिश", "سرور پر کمانڈ چلانے کی کوشش"),
    "script_injection": ("Script code in web addresses (XSS)", "वेब पते में स्क्रिप्ट कोड (XSS)", "ویب پتے میں اسکرپٹ کوڈ (XSS)"),
    "scanning": ("Search for weak or hidden pages", "कमज़ोर या छिपे पेज की खोज", "کمزور یا چھپے صفحات کی تلاش"),
    "many_missing": ("Very many missing pages", "बहुत सारे ग़ायब पेज", "بہت سارے غائب صفحات"),
    "failed_logins": ("Many failed log-ins", "कई असफल लॉग-इन", "کئی ناکام لاگ اِن"),
    "login_after_fails": ("A log-in worked after many failures", "कई असफलताओं के बाद लॉग-इन हो गया", "کئی ناکامیوں کے بعد لاگ اِن ہو گیا"),
    "many_accounts": ("One address tried many accounts", "एक पते ने कई खाते आज़माए", "ایک پتے نے کئی اکاؤنٹ آزمائے"),
}
ADVICE = {
    "path_traversal": ("Update the site software. Check whether any such request got a 200 reply with a large size.", "साइट का सॉफ़्टवेयर अपडेट कीजिए। देखिए कि क्या ऐसे किसी अनुरोध को बड़े आकार का 200 जवाब मिला।", "سائٹ کا سافٹ ویئر اپ ڈیٹ کریں۔ دیکھیں کہ کیا ایسی کسی درخواست کو بڑے سائز کا 200 جواب ملا۔"),
    "sql_injection": ("Use prepared statements in the code and check the replies that got status 200 or 500.", "कोड में prepared statements लगाइए और 200 या 500 वाले जवाब जाँचिए।", "کوڈ میں prepared statements لگائیں اور 200 یا 500 والے جواب جانچیں۔"),
    "code_injection": ("Update everything at once, and look for new files or programs on the server.", "सब कुछ तुरंत अपडेट कीजिए और सर्वर पर नई फ़ाइल या प्रोग्राम ढूँढिए।", "سب کچھ فوراً اپ ڈیٹ کریں اور سرور پر نئی فائل یا پروگرام تلاش کریں۔"),
    "script_injection": ("Escape everything that visitors type before you show it.", "लोग जो लिखें, उसे दिखाने से पहले escape कीजिए।", "لوگ جو لکھیں، اسے دکھانے سے پہلے escape کریں۔"),
    "scanning": ("Common on every public site. Make sure that none of these pages exist, then block the noisiest addresses.", "हर सार्वजनिक साइट पर आम बात है। पक्का कीजिए कि ये पेज मौजूद नहीं हैं, फिर सबसे ज़्यादा शोर वाले पते रोकिए।", "ہر عوامی سائٹ پر عام بات ہے۔ یقینی بنائیں کہ یہ صفحات موجود نہیں، پھر سب سے زیادہ شور والے پتے روکیں۔"),
    "many_missing": ("It may be a search engine or a broken link. Check who owns the address before you block it.", "यह सर्च इंजन या टूटा लिंक हो सकता है। रोकने से पहले देखिए पता किसका है।", "یہ سرچ انجن یا ٹوٹا لنک ہو سکتا ہے۔ روکنے سے پہلے دیکھیں پتہ کس کا ہے۔"),
    "failed_logins": ("Switch off password log-in for SSH, use keys, and limit tries.", "SSH में पासवर्ड लॉग-इन बंद कीजिए, key लगाइए और कोशिशें सीमित कीजिए।", "SSH میں پاس ورڈ لاگ اِن بند کریں، key لگائیں اور کوششیں محدود کریں۔"),
    "login_after_fails": ("Check this first. If the owner did not do it, end the session and change the password now.", "सबसे पहले इसे देखिए। अगर मालिक ने नहीं किया, तो सत्र बंद कीजिए और पासवर्ड अभी बदलिए।", "سب سے پہلے اسے دیکھیں۔ اگر مالک نے نہیں کیا تو سیشن بند کریں اور پاس ورڈ ابھی بدلیں۔"),
    "many_accounts": ("Many people can share one address. If most tries fail, block it.", "एक पता कई लोग बाँट सकते हैं। अगर ज़्यादातर कोशिशें असफल हैं, तो रोकिए।", "ایک پتہ کئی لوگ بانٹ سکتے ہیں۔ اگر زیادہ تر کوششیں ناکام ہیں تو روکیں۔"),
}


def _valid(ip: str) -> bool:
    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False


def read(text: str) -> dict:
    lines = text.splitlines()
    cut, lines = len(lines) > MAX_LINES, lines[:MAX_LINES]
    known, ips, status, paths = 0, Counter(), Counter(), Counter()
    hits: dict[tuple[str, str], list] = defaultdict(list)
    missing, asked, fails, okay, users = Counter(), Counter(), Counter(), {}, defaultdict(set)
    for no, line in enumerate(lines, 1):
        line = line[:6000]
        m = WEB.match(line)
        if m and _valid(m["ip"]):
            known += 1
            ip, st, path = m["ip"], int(m["status"]), m["path"]
            ips[ip] += 1
            status[f"{st // 100}xx"] += 1
            plain = unquote_plus(unquote_plus(path))
            paths[path.split("?")[0][:80]] += 1
            asked[ip] += 1
            missing[ip] += st == 404
            if st == 401:
                fails[ip] += 1
                if m["user"] != "-":
                    users[ip].add(m["user"])
            for kind, _, rx in CHECKS:
                if rx.search(plain) or (kind == "code_injection" and m["ua"] and rx.search(m["ua"])):
                    hits[(kind, ip)].append((no, line[:220], st))
                    break
            continue
        s = SSH.search(line)
        if s and _valid(s["ip"]):
            known += 1
            ip = s["ip"]
            ips[ip] += 1
            if s["what"].startswith("Accepted"):
                if fails[ip] >= 5:
                    okay.setdefault(ip, (no, line[:220], fails[ip]))
            elif s["what"] == "Failed password":
                fails[ip] += 1
                users[ip].add(s["user"] or "?")
    level = {k: v for k, v, _ in CHECKS} | {"many_missing": 1, "failed_logins": 2, "login_after_fails": 3, "many_accounts": 2}
    found = []
    for (kind, ip), rows in hits.items():
        worked = [r for r in rows if r[2] == 200]
        found.append({"kind": kind, "ip": ip, "count": len(rows), "worked": len(worked), "samples": [{"line": r[0], "text": r[1]} for r in dict.fromkeys(worked + rows)][:2], "level": level[kind]})
    flagged = {ip for _, ip in hits}
    for ip, n in missing.items():
        if n >= 30 and n / asked[ip] > 0.6 and ip not in flagged:
            found.append({"kind": "many_missing", "ip": ip, "count": n, "worked": 0, "samples": [], "level": 1})
    for ip, n in fails.items():
        if ip in okay:
            no, sample, before = okay[ip]
            found.append({"kind": "login_after_fails", "ip": ip, "count": before, "worked": 1, "samples": [{"line": no, "text": sample}], "level": 3})
        elif len(users[ip]) >= 5:
            found.append({"kind": "many_accounts", "ip": ip, "count": n, "worked": 0, "samples": [], "level": 2})
        elif n >= 8:
            found.append({"kind": "failed_logins", "ip": ip, "count": n, "worked": 0, "samples": [], "level": 2})
    found.sort(key=lambda f: (-f["level"], -f["worked"], -f["count"]))
    return {"lines": len(lines), "read": known, "cut": cut, "addresses": len(ips), "top_ips": ips.most_common(8), "status": sorted(status.items()), "top_paths": paths.most_common(8), "findings": found[:40], "more": max(0, len(found) - 40)}


SAMPLE = """203.0.113.10 - - [23/Dec/2026:09:14:01 +0530] "GET / HTTP/1.1" 200 5120 "-" "Mozilla/5.0"
203.0.113.10 - - [23/Dec/2026:09:14:09 +0530] "GET /notices HTTP/1.1" 200 2210 "-" "Mozilla/5.0"
198.51.100.7 - - [23/Dec/2026:09:15:30 +0530] "GET /.env HTTP/1.1" 404 312 "-" "python-requests/2.32"
198.51.100.7 - - [23/Dec/2026:09:15:31 +0530] "GET /.git/config HTTP/1.1" 404 312 "-" "python-requests/2.32"
198.51.100.7 - - [23/Dec/2026:09:15:33 +0530] "GET /notes?file=../../../../etc/passwd HTTP/1.1" 200 1840 "-" "python-requests/2.32"
192.0.2.44 - - [23/Dec/2026:09:17:02 +0530] "GET /search?q=x'+UNION+SELECT+NULL-- HTTP/1.1" 500 610 "-" "Mozilla/5.0"
""" + "".join(f"Dec 23 09:2{i // 2}:{i * 5:02d} host sshd[91{i}]: Failed password for root from 192.0.2.99 port 50{i} ssh2\n" for i in range(10)) + "Dec 23 09:25:58 host sshd[930]: Accepted password for root from 192.0.2.99 port 5099 ssh2\n"
