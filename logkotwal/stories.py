"""Cases inspired by well-known kinds of public incidents. No real organisation is named or
imitated: each story only fixes the attack kind, the place and the pressure."""

STORIES = {
    "festival": {"title": ("Diwali sale, or something else?", "दिवाली सेल, या कुछ और?", "دیوالی سیل، یا کچھ اور؟"), "brief": "Orders have tripled since the sale began. The site is slow and the support desk says some customers are locked out.",
                 "settings": {"org": "shop", "kind": "credential_stuffing", "rush": True, "level": "hard"}},
    "results": {"title": ("Results day at the college", "कॉलेज में रिज़ल्ट का दिन", "کالج میں نتیجے کا دن"), "brief": "Results came out an hour ago. The portal is crawling, and a teacher says one mark sheet looks different from yesterday.",
                "settings": {"org": "college", "kind": "sql_injection", "rush": True, "level": "hard"}},
    "hospital": {"title": ("A famous patient", "एक मशहूर मरीज़", "ایک مشہور مریض"), "brief": "A well-known person was admitted yesterday. This morning a private detail was in the news.",
                 "settings": {"org": "hospital", "kind": "insider", "level": "medium"}},
    "helpdesk": {"title": ("The midnight approval", "आधी रात की मंज़ूरी", "آدھی رات کی منظوری"), "brief": "A staff member says the phone kept buzzing at night with approval requests. The last one was accepted to make it stop.",
                 "settings": {"org": "upi", "kind": "mfa_fatigue", "level": "medium"}},
    "key": {"title": ("The key in the public code", "सार्वजनिक कोड में चाबी", "عوامی کوڈ میں چابی"), "brief": "A customer's bill is forty times higher than last month. They may have uploaded their code, key included, to a public page.",
            "settings": {"org": "ai", "kind": "leaked_key", "level": "medium"}},
    "copy": {"title": ("Someone is copying the model", "कोई मॉडल की नकल कर रहा है", "کوئی ماڈل کی نقل کر رہا ہے"), "brief": "A new product answers in exactly your style. Your free trial had an unusually busy week.",
             "settings": {"org": "ai", "kind": "model_scraping", "level": "hard"}},
    "drip": {"title": ("Drop by drop", "बूँद-बूँद", "قطرہ قطرہ"), "brief": "Nothing is broken and no alarm rang. A partner bank says your customers' details are for sale.",
             "settings": {"org": "upi", "kind": "slow_exfiltration", "level": "expert"}},
    "quiet": {"title": ("The alarm that was not", "जो ख़तरा था ही नहीं", "جو خطرہ تھا ہی نہیں"), "brief": "The alarm system is shouting. Your manager wants an address to block in ten minutes.",
              "settings": {"org": "shop", "kind": "none", "rush": True, "level": "hard"}},
}
