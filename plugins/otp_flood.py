"""Example plugin: someone makes the site send thousands of one-time codes by SMS.

Copy this file, change the names and the lines it writes, and your attack kind appears in the
app, the OpenEnv server and the command line."""

from logkotwal.attacks import Attack, lerp


class OtpFlood(Attack):
    kind = "otp_flood"
    family = "login"
    title = "One-time code flooding"
    technique = "T1496.003"
    sign = "One address asks for codes for many different phone numbers and never enters one."
    fix = "Limit codes per address and per phone number, and block the address."

    def run(self, w, stealth):
        ip = self.source(w, stealth)
        actor = self.guilty(w, [ip], "", f"{ip} asked for one-time codes it never used, to waste money.")
        actor.ua = self.agent(w, stealth)
        for t in w.spread(int(lerp(80, 20, stealth)), 0.1, lerp(0.4, 0.95, stealth), 0.4):
            w.log(t, actor, ip, "", f"/otp/send?to=xxxxxx{w.rng.randint(1000, 9999)}", 200, 120, "POST", "auth", actor.ua, "code sent", bad=True)
        return actor


ATTACKS = [OtpFlood()]
