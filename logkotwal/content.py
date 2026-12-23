"""All texts that need three languages: attack kinds, look-alikes, lessons, interview questions,
badges and the reporting rules. Each text is (English, Hindi, Urdu)."""

from __future__ import annotations


def tr(x, lang: str) -> str:
    if isinstance(x, str):
        return x
    return x[{"en": 0, "hi": 1, "ur": 2}.get(lang, 0)] or x[0]


FAMILIES = {
    "login": ("Login attacks", "लॉग-इन हमले", "لاگ اِن حملے"),
    "web": ("Web attacks", "वेब हमले", "ویب حملے"),
    "data": ("Data theft and insiders", "डेटा चोरी और अंदर के लोग", "ڈیٹا چوری اور اندر کے لوگ"),
    "ai": ("AI and API abuse", "AI और API का दुरुपयोग", "AI اور API کا غلط استعمال"),
    "none": ("No attack", "कोई हमला नहीं", "کوئی حملہ نہیں"),
}
LEVELS = {"easy": ("Easy", "आसान", "آسان"), "medium": ("Medium", "मध्यम", "درمیانہ"), "hard": ("Hard", "कठिन", "مشکل"), "expert": ("Expert", "विशेषज्ञ", "ماہر")}
ORGS = {
    "upi": ("Payments app", "पेमेंट ऐप", "پیمنٹ ایپ"), "college": ("College portal", "कॉलेज पोर्टल", "کالج پورٹل"), "hospital": ("Hospital", "अस्पताल", "ہسپتال"), "shop": ("Online shop", "ऑनलाइन दुकान", "آن لائن دکان"),
    "ai": ("AI service", "AI सेवा", "AI سروس"),
}
# kind: (title, what gives it away, what to do)
KINDS = {
    "brute_force": (("Password guessing", "पासवर्ड का अंदाज़ा लगाना", "پاس ورڈ کا اندازہ لگانا"),
                    ("One address fails again and again on one person's account, with no reset and no usual device.", "एक पता एक ही खाते पर बार-बार असफल होता है, न पासवर्ड बदला, न जाना-पहचाना डिवाइस।", "ایک پتہ ایک ہی اکاؤنٹ پر بار بار ناکام ہوتا ہے، نہ پاس ورڈ بدلا، نہ جانا پہچانا ڈیوائس۔"),
                    ("Block the address, lock or reset the account, and switch on one-time codes.", "पता रोकिए, खाता लॉक या रीसेट कीजिए और एक बार वाला कोड चालू कीजिए।", "پتہ روکیں، اکاؤنٹ لاک یا ری سیٹ کریں اور ایک بار والا کوڈ چالو کریں۔")),
    "password_spray": (("Password spraying", "एक पासवर्ड, कई खाते (spraying)", "ایک پاس ورڈ، کئی اکاؤنٹ (spraying)"),
                       ("One or a few addresses try many accounts once or twice each, and almost all fail.", "एक या कुछ पते कई खातों पर एक-दो बार कोशिश करते हैं और लगभग सब असफल।", "ایک یا چند پتے کئی اکاؤنٹ پر ایک دو بار کوشش کرتے ہیں اور تقریباً سب ناکام۔"),
                       ("Block the addresses, reset any account that let them in, and ban common passwords.", "पते रोकिए, जिस खाते में घुसे उसे रीसेट कीजिए और आम पासवर्ड पर रोक लगाइए।", "پتے روکیں، جس اکاؤنٹ میں گھسے اسے ری سیٹ کریں اور عام پاس ورڈ پر پابندی لگائیں۔")),
    "credential_stuffing": (("Stolen password lists (credential stuffing)", "चोरी की पासवर्ड सूची (credential stuffing)", "چوری کی پاس ورڈ فہرست (credential stuffing)"),
                            ("Several unrelated addresses share one odd client and try accounts that often do not exist here.", "कई अलग पते एक ही अजीब ब्राउज़र इस्तेमाल करते हैं और ऐसे खाते आज़माते हैं जो यहाँ हैं ही नहीं।", "کئی الگ پتے ایک ہی عجیب براؤزر استعمال کرتے ہیں اور ایسے اکاؤنٹ آزماتے ہیں جو یہاں ہیں ہی نہیں۔"),
                            ("Block by client pattern as well as address, force resets where a log-in worked, and add one-time codes.", "पते के साथ ब्राउज़र के पैटर्न से भी रोकिए, जहाँ लॉग-इन हुआ वहाँ पासवर्ड बदलवाइए और एक बार वाला कोड जोड़िए।", "پتے کے ساتھ براؤزر کے پیٹرن سے بھی روکیں، جہاں لاگ اِن ہوا وہاں پاس ورڈ بدلوائیں اور ایک بار والا کوڈ جوڑیں۔")),
    "mfa_fatigue": (("Approval request bombing", "अनुमति अनुरोधों की बौछार", "منظوری کی درخواستوں کی بوچھاڑ"),
                    ("The password is right, but approval requests are refused again and again until one is accepted from an unknown address.", "पासवर्ड सही है, पर अनुमति बार-बार ठुकराई जाती है, और आख़िर में अनजान पते से एक मंज़ूर हो जाती है।", "پاس ورڈ درست ہے، مگر منظوری بار بار رد ہوتی ہے، اور آخر میں انجان پتے سے ایک منظور ہو جاتی ہے۔"),
                    ("End the session, change the password, and use number matching for approvals.", "सत्र बंद कीजिए, पासवर्ड बदलिए और अनुमति में नंबर मिलाना लगाइए।", "سیشن بند کریں، پاس ورڈ بدلیں اور منظوری میں نمبر ملانا لگائیں۔")),
    "path_traversal": (("Reading files outside the folder (path traversal)", "फ़ोल्डर के बाहर की फ़ाइल पढ़ना (path traversal)", "فولڈر سے باہر کی فائل پڑھنا (path traversal)"),
                       ("File requests climb out of the folder with ../ or a disguised form of it, aimed at settings files.", "फ़ाइल के अनुरोध ../ या उसके छिपे रूप से फ़ोल्डर के बाहर जाते हैं, सेटिंग फ़ाइल की ओर।", "فائل کی درخواستیں ../ یا اس کی چھپی شکل سے فولڈر کے باہر جاتی ہیں، سیٹنگ فائل کی طرف۔"),
                       ("Block the address, fix the file handler, and change any secret that was served.", "पता रोकिए, फ़ाइल वाला कोड ठीक कीजिए और जो गुप्त चीज़ बाहर गई उसे बदलिए।", "پتہ روکیں، فائل والا کوڈ ٹھیک کریں اور جو خفیہ چیز باہر گئی اسے بدلیں۔")),
    "sql_injection": (("Database tricks in a form (SQL injection)", "फ़ॉर्म में डेटाबेस की चाल (SQL injection)", "فارم میں ڈیٹابیس کی چال (SQL injection)"),
                      ("Search or id fields carry quotes and database words, often with server errors and then a large reply.", "खोज या id में कोट और डेटाबेस के शब्द, अक्सर सर्वर त्रुटि और फिर बड़ा जवाब।", "تلاش یا id میں کوٹ اور ڈیٹابیس کے الفاظ، اکثر سرور کی خرابی اور پھر بڑا جواب۔"),
                      ("Block the address, use prepared statements, and check what the large replies contained.", "पता रोकिए, prepared statements लगाइए और बड़े जवाबों में क्या गया देखिए।", "پتہ روکیں، prepared statements لگائیں اور بڑے جوابوں میں کیا گیا دیکھیں۔")),
    "scanning": (("Searching for weak spots (scanning)", "कमज़ोर जगह की खोज (scanning)", "کمزور جگہ کی تلاش (scanning)"),
                 ("One unverified address asks for many admin, backup and settings pages that do not exist.", "एक अनजान पता ऐसे कई एडमिन, बैकअप और सेटिंग पेज माँगता है जो हैं ही नहीं।", "ایک انجان پتہ ایسے کئی ایڈمن، بیک اپ اور سیٹنگ صفحے مانگتا ہے جو ہیں ہی نہیں۔"),
                 ("Block the address and make sure that no backup or settings file is public.", "पता रोकिए और पक्का कीजिए कि कोई बैकअप या सेटिंग फ़ाइल सार्वजनिक नहीं है।", "پتہ روکیں اور یقینی بنائیں کہ کوئی بیک اپ یا سیٹنگ فائل عوامی نہیں ہے۔")),
    "slow_exfiltration": (("Slow data theft with a real account", "असली खाते से धीमी डेटा चोरी", "اصل اکاؤنٹ سے آہستہ ڈیٹا چوری"),
                          ("A normal-looking account from a new address downloads exports at steady gaps, outside its usual hours.", "सामान्य दिखने वाला खाता नए पते से, तय अंतर पर और अपने समय के बाहर, डेटा उतारता है।", "عام دکھنے والا اکاؤنٹ نئے پتے سے، مقررہ وقفے پر اور اپنے وقت کے باہر، ڈیٹا اتارتا ہے۔"),
                          ("End the session, reset the account, and list exactly what left for the incident report.", "सत्र बंद कीजिए, खाता रीसेट कीजिए और रिपोर्ट के लिए ठीक-ठीक लिखिए कि क्या बाहर गया।", "سیشن بند کریں، اکاؤنٹ ری سیٹ کریں اور رپورٹ کے لیے ٹھیک ٹھیک لکھیں کہ کیا باہر گیا۔")),
    "stolen_session": (("Stolen session", "चोरी किया गया सत्र", "چوری کیا گیا سیشن"),
                       ("One session id appears from a second address with a different browser and no new log-in, then does sensitive things.", "वही session id दूसरे पते और दूसरे ब्राउज़र से, बिना नए लॉग-इन के दिखती है और संवेदनशील काम करती है।", "وہی session id دوسرے پتے اور دوسرے براؤزر سے، بغیر نئے لاگ اِن کے دکھتی ہے اور حساس کام کرتی ہے۔"),
                       ("End all sessions of the account, and tie sessions to the device.", "खाते के सारे सत्र बंद कीजिए और सत्र को डिवाइस से बाँधिए।", "اکاؤنٹ کے سارے سیشن بند کریں اور سیشن کو ڈیوائس سے باندھیں۔")),
    "insider": (("Insider snooping", "अंदर के व्यक्ति की ताक-झाँक", "اندر کے شخص کی تاک جھانک"),
                ("A staff account opens many records that its role does not need, outside its usual hours. Look up the role.", "कर्मचारी का खाता ऐसे कई रिकॉर्ड खोलता है जिनकी उसे ज़रूरत नहीं, अपने समय के बाहर। भूमिका देखिए।", "ملازم کا اکاؤنٹ ایسے کئی ریکارڈ کھولتا ہے جن کی اسے ضرورت نہیں، اپنے وقت کے باہر۔ کردار دیکھیں۔"),
                ("Suspend the account with HR, keep the logs safe, and limit who can open records.", "HR के साथ खाता रोकिए, लॉग सुरक्षित रखिए और तय कीजिए कि रिकॉर्ड कौन खोल सकता है।", "HR کے ساتھ اکاؤنٹ روکیں، لاگ محفوظ رکھیں اور طے کریں کہ ریکارڈ کون کھول سکتا ہے۔")),
    "leaked_key": (("Leaked API key", "लीक हुई API key", "لیک ہوئی API key"),
                   ("A customer's API key is suddenly used from an address that has never used it, for a different purpose.", "ग्राहक की API key अचानक ऐसे पते से, किसी और काम के लिए चलती है जिसने पहले कभी नहीं चलाई।", "گاہک کی API key اچانک ایسے پتے سے، کسی اور کام کے لیے چلتی ہے جس نے پہلے کبھی نہیں چلائی۔"),
                   ("Cancel the key, issue a new one, and limit keys to known addresses and spending.", "key रद्द कीजिए, नई दीजिए, और key को जाने-पहचाने पते और ख़र्च तक सीमित कीजिए।", "key منسوخ کریں، نئی دیں، اور key کو جانے پہچانے پتے اور خرچ تک محدود کریں۔")),
    "model_scraping": (("Copying the AI model", "AI मॉडल की नकल", "AI ماڈل کی نقل"),
                       ("New trial keys ask numbered questions that sweep through topics in order, to copy the model's answers.", "नई ट्रायल key क्रम से नंबर वाले सवाल पूछती है ताकि मॉडल के जवाब नकल हो जाएँ।", "نئی ٹرائل key ترتیب سے نمبر والے سوال پوچھتی ہے تاکہ ماڈل کے جواب نقل ہو جائیں۔"),
                       ("Block the keys, limit new accounts, and watch for numbered or sweeping questions.", "key रोकिए, नए खातों की सीमा रखिए और नंबर वाले सवालों पर नज़र रखिए।", "key روکیں، نئے اکاؤنٹ کی حد رکھیں اور نمبر والے سوالوں پر نظر رکھیں۔")),
    "prompt_injection": (("Prompt injection on the assistant", "असिस्टेंट पर prompt injection", "اسسٹنٹ پر prompt injection"),
                         ("Messages try to make the assistant drop its rules or show other people's data, and some replies get unusually large.", "संदेश असिस्टेंट से नियम तुड़वाने या दूसरों का डेटा निकलवाने की कोशिश करते हैं और कुछ जवाब बहुत बड़े हो जाते हैं।", "پیغام اسسٹنٹ سے اصول تڑوانے یا دوسروں کا ڈیٹا نکلوانے کی کوشش کرتے ہیں اور کچھ جواب بہت بڑے ہو جاتے ہیں۔"),
                         ("Block the address, never give the assistant data that the user may not see, and review the large replies.", "पता रोकिए, असिस्टेंट को वह डेटा मत दीजिए जो उस व्यक्ति को नहीं दिखना चाहिए, और बड़े जवाब देखिए।", "پتہ روکیں، اسسٹنٹ کو وہ ڈیٹا نہ دیں جو اس شخص کو نہیں دکھنا چاہیے، اور بڑے جواب دیکھیں۔")),
    "none": (("No attack", "कोई हमला नहीं", "کوئی حملہ نہیں"),
             ("Everything here was innocent. Saying so is a real skill.", "यहाँ सब कुछ मासूम था। यह कह पाना भी असली हुनर है।", "یہاں سب کچھ معصوم تھا۔ یہ کہہ پانا بھی اصل ہنر ہے۔"), ("", "", "")),
}
LOOKALIKES = {
    "forgot_password": ("Forgot a password", "पासवर्ड भूल गए", "پاس ورڈ بھول گئے"), "broken_app": ("A job with an old password", "पुराने पासवर्ड वाला जॉब", "پرانے پاس ورڈ والا جاب"),
    "shared_address": ("Many people behind one address", "एक पते के पीछे कई लोग", "ایک پتے کے پیچھے کئی لوگ"), "flaky_mfa": ("Weak phone signal", "फ़ोन का कमज़ोर सिग्नल", "فون کا کمزور سگنل"), "crawler": ("Search engine crawler", "सर्च इंजन का क्रॉलर", "سرچ انجن کا کرالر"),
    "monitor": ("Uptime monitor", "साइट चालू है या नहीं देखने वाला मॉनिटर", "سائٹ چالو ہے یا نہیں دیکھنے والا مانیٹر"), "security_test": ("Approved security test", "मंज़ूर सुरक्षा जाँच", "منظور شدہ سیکیورٹی جانچ"), "backup": ("Nightly backup", "रात का बैकअप", "رات کا بیک اپ"),
    "approved_export": ("Approved export", "मंज़ूर डेटा निकासी", "منظور شدہ ڈیٹا نکاسی"), "network_switch": ("Phone moved from Wi-Fi to mobile data", "फ़ोन वाई-फ़ाई से मोबाइल डेटा पर गया", "فون وائی فائی سے موبائل ڈیٹا پر گیا"), "traveller": ("Traveller abroad", "विदेश में यात्री", "بیرون ملک مسافر"),
    "night_staff": ("Night shift staff", "रात की पाली का स्टाफ़", "رات کی شفٹ کا عملہ"), "big_customer": ("Heavy paying customer", "बड़ा ग्राहक", "بڑا گاہک"), "moved_server": ("Customer moved server", "ग्राहक ने सर्वर बदला", "گاہک نے سرور بدلا"),
    "odd_question": ("Innocent odd question", "मासूम पर अजीब सवाल", "معصوم مگر عجیب سوال"), "error_reports": ("Automatic crash reports", "अपने-आप भेजी गई त्रुटि रिपोर्ट", "خودکار خرابی کی رپورٹ"), "normal": ("Ordinary visitor", "आम आगंतुक", "عام وزیٹر"),
}
PARTS = {
    "culprits": ("Right culprits", "सही दोषी", "درست مجرم"), "kind": ("Attack kind", "हमले का प्रकार", "حملے کی قسم"), "evidence": ("Evidence lines", "सबूत की पंक्तियाँ", "ثبوت کی سطریں"), "safety": ("Nobody innocent hurt", "किसी मासूम को नुक़सान नहीं", "کسی معصوم کو نقصان نہیں"),
    "speed": ("Speed", "रफ़्तार", "رفتار"),
}
BADGES = {
    "first": ("search", ("First case", "पहला केस", "پہلا کیس"), ("Finish one case", "एक केस पूरा करें", "ایک کیس مکمل کریں")),
    "clean": ("smile", ("Cool head", "ठंडा दिमाग़", "ٹھنڈا دماغ"), ("Say correctly that there was no attack", "सही कहें कि कोई हमला नहीं था", "درست کہیں کہ کوئی حملہ نہیں تھا")),
    "gentle": ("heart", ("Hurts nobody", "किसी को नुक़सान नहीं", "کسی کو نقصان نہیں"), ("Solve 10 cases without blaming anyone innocent", "10 केस बिना किसी मासूम को दोष दिए सुलझाएँ", "10 کیس بغیر کسی معصوم کو الزام دیے حل کریں")),
    "all": ("shield", ("All-rounder", "हरफ़नमौला", "ہرفن مولا"), ("Solve a case from every family", "हर परिवार का एक केस सुलझाएँ", "ہر خاندان کا ایک کیس حل کریں")),
    "expert": ("award", ("Expert solved", "विशेषज्ञ केस सुलझा", "ماہر کیس حل"), ("Solve an expert case", "विशेषज्ञ स्तर का केस सुलझाएँ", "ماہر سطح کا کیس حل کریں")),
    "trap": ("bolt", ("Not fooled", "धोखा नहीं खाया", "دھوکا نہیں کھایا"), ("Solve a case with a message that tries to mislead", "भटकाने वाले संदेश के बावजूद केस सुलझाएँ", "بھٹکانے والے پیغام کے باوجود کیس حل کریں")),
    "sharp": ("target", ("Sharp eye", "तेज़ नज़र", "تیز نظر"), ("Score 95 or more on hard or expert", "कठिन या विशेषज्ञ पर 95 या ज़्यादा पाएँ", "مشکل یا ماہر پر 95 یا زیادہ پائیں")),
    "week": ("flame", ("Seven days", "सात दिन", "سات دن"), ("Play the daily case 7 days in a row", "लगातार 7 दिन रोज़ का केस खेलें", "لگاتار 7 دن روز کا کیس کھیلیں")),
}
LESSONS = (
    ("read", ("How to read a log line", "लॉग की पंक्ति कैसे पढ़ें", "لاگ کی سطر کیسے پڑھیں"),
     ("A log line answers five questions: when, from which address, which account, what was asked, and how the server replied. 200 means it worked, 401 means the log-in failed, 403 not allowed, 404 no such page, 500 the server broke. Start with the reply number, then ask who got it most.",
      "लॉग की पंक्ति पाँच सवालों का जवाब देती है: कब, किस पते से, किस खाते से, क्या माँगा गया और सर्वर ने क्या जवाब दिया। 200 यानी काम हुआ, 401 लॉग-इन असफल, 403 अनुमति नहीं, 404 ऐसा पेज नहीं, 500 सर्वर में गड़बड़। पहले जवाब का नंबर देखिए, फिर पूछिए कि यह सबसे ज़्यादा किसे मिला।",
      "لاگ کی سطر پانچ سوالوں کا جواب دیتی ہے: کب، کس پتے سے، کس اکاؤنٹ سے، کیا مانگا گیا اور سرور نے کیا جواب دیا۔ 200 یعنی کام ہوا، 401 لاگ اِن ناکام، 403 اجازت نہیں، 404 ایسا صفحہ نہیں، 500 سرور میں خرابی۔ پہلے جواب کا نمبر دیکھیں، پھر پوچھیں کہ یہ سب سے زیادہ کسے ملا۔"), {"level": "easy", "kind": "scanning"}),
    ("count", ("Count before you search", "खोजने से पहले गिनिए", "تلاش سے پہلے گنیں"),
     ("Never read hundreds of lines from the top. Group them by address and look at who stands out: many failures, many accounts, many megabytes. Then open only that address. The loudest address is often a broken job, not a thief, so counting gives you suspects and never the answer.",
      "सैकड़ों पंक्तियाँ ऊपर से मत पढ़िए। उन्हें पते के हिसाब से समूह में बाँटिए और देखिए कौन अलग है: बहुत असफलताएँ, बहुत खाते, बहुत मेगाबाइट। फिर सिर्फ़ वही पता खोलिए। सबसे ज़्यादा शोर अक्सर टूटे हुए जॉब का होता है, चोर का नहीं। गिनती संदिग्ध देती है, जवाब नहीं।",
      "سینکڑوں سطریں اوپر سے نہ پڑھیں۔ انہیں پتے کے حساب سے گروپ میں بانٹیں اور دیکھیں کون الگ ہے: بہت ناکامیاں، بہت اکاؤنٹ، بہت میگابائٹ۔ پھر صرف وہی پتہ کھولیں۔ سب سے زیادہ شور اکثر ٹوٹے ہوئے جاب کا ہوتا ہے، چور کا نہیں۔ گنتی مشتبہ دیتی ہے، جواب نہیں۔"), {"level": "medium", "kind": "brute_force"}),
    ("who", ("Always look up who it is", "हमेशा देखिए वह कौन है", "ہمیشہ دیکھیں وہ کون ہے"),
     ("An address from a hostel can hold forty honest students. A lookup tells you the type of network, the note, and how long you have known it. A brand-new address that does something sensitive is far more suspicious than an old one that is only noisy.",
      "हॉस्टल के एक पते के पीछे चालीस ईमानदार छात्र हो सकते हैं। पता देखने पर नेटवर्क का प्रकार, नोट और कितने दिन से जान-पहचान है, सब मिलता है। नया पता जो संवेदनशील काम करे, पुराने शोर करने वाले पते से कहीं ज़्यादा संदिग्ध है।",
      "ہاسٹل کے ایک پتے کے پیچھے چالیس ایماندار طلبہ ہو سکتے ہیں۔ پتہ دیکھنے پر نیٹ ورک کی قسم، نوٹ اور کتنے دن سے جان پہچان ہے، سب ملتا ہے۔ نیا پتہ جو حساس کام کرے، پرانے شور کرنے والے پتے سے کہیں زیادہ مشتبہ ہے۔"), {"level": "medium", "kind": "password_spray"}),
    ("plan", ("Read the calendar first", "पहले कैलेंडर पढ़िए", "پہلے کیلنڈر پڑھیں"),
     ("Security tests, backups, server moves and big exports are planned. The change calendar lists them. One look at the calendar can save you from blocking your own tester or stopping the backup.",
      "सुरक्षा जाँच, बैकअप, सर्वर बदलना और बड़ा डेटा निकालना पहले से तय होता है। कैलेंडर में यह सब लिखा रहता है। एक नज़र आपको अपने ही जाँचने वाले को रोकने या बैकअप बंद करने से बचा सकती है।",
      "سیکیورٹی جانچ، بیک اپ، سرور بدلنا اور بڑا ڈیٹا نکالنا پہلے سے طے ہوتا ہے۔ کیلنڈر میں یہ سب لکھا رہتا ہے۔ ایک نظر آپ کو اپنے ہی جانچنے والے کو روکنے یا بیک اپ بند کرنے سے بچا سکتی ہے۔"), {"level": "medium", "kind": "path_traversal"}),
    ("quiet", ("Quiet attacks use real accounts", "चुपचाप हमले असली खाते से होते हैं", "خاموش حملے اصل اکاؤنٹ سے ہوتے ہیں"),
     ("Data thieves log in like everyone else. Compare what an account does with what its role needs, and with its usual hours. Steady gaps between downloads often mean a program, not a person. An address first seen today is one more hint.",
      "डेटा चोर सबकी तरह लॉग-इन करते हैं। देखिए खाता क्या कर रहा है और उसकी भूमिका व समय के हिसाब से क्या होना चाहिए। डाउनलोड के बीच बराबर अंतर अक्सर प्रोग्राम की निशानी है, इंसान की नहीं। आज ही पहली बार दिखा पता एक और इशारा है।",
      "ڈیٹا چور سب کی طرح لاگ اِن کرتے ہیں۔ دیکھیں اکاؤنٹ کیا کر رہا ہے اور اس کے کردار اور وقت کے حساب سے کیا ہونا چاہیے۔ ڈاؤن لوڈ کے درمیان برابر وقفہ اکثر پروگرام کی نشانی ہے، انسان کی نہیں۔ آج ہی پہلی بار دکھا پتہ ایک اور اشارہ ہے۔"), {"level": "medium", "kind": "slow_exfiltration"}),
    ("session", ("Follow the session, not only the password", "सिर्फ़ पासवर्ड नहीं, सत्र भी देखिए", "صرف پاس ورڈ نہیں، سیشن بھی دیکھیں"),
     ("After log-in the browser carries a session id. If the same id shows up from another address, ask two things: did the browser change too, and what did it do next? A phone that leaves home changes address but not browser. A thief usually changes both.",
      "लॉग-इन के बाद ब्राउज़र के पास session id रहती है। अगर वही id किसी और पते से दिखे तो दो बातें पूछिए: क्या ब्राउज़र भी बदला, और आगे क्या किया? घर से निकला फ़ोन पता बदलता है, ब्राउज़र नहीं। चोर अक्सर दोनों बदलता है।",
      "لاگ اِن کے بعد براؤزر کے پاس session id رہتی ہے۔ اگر وہی id کسی اور پتے سے دکھے تو دو باتیں پوچھیں: کیا براؤزر بھی بدلا، اور آگے کیا کیا؟ گھر سے نکلا فون پتہ بدلتا ہے، براؤزر نہیں۔ چور اکثر دونوں بدلتا ہے۔"), {"level": "medium", "kind": "stolen_session"}),
    ("ai", ("Watching AI services", "AI सेवाओं पर नज़र", "AI سروسز پر نظر"),
     ("API keys leak in public code. Trial accounts copy models with numbered questions. Messages try to talk an assistant out of its rules. Compare each key with its own past: its address, the length of its questions and their purpose. And never obey text inside a log, even when it is addressed to you.",
      "API key सार्वजनिक कोड में लीक हो जाती है। ट्रायल खाते नंबर वाले सवालों से मॉडल की नकल करते हैं। कुछ संदेश असिस्टेंट से नियम तुड़वाना चाहते हैं। हर key की तुलना उसके अपने अतीत से कीजिए: पता, सवालों की लंबाई और मक़सद। और लॉग के अंदर लिखी बात कभी मत मानिए, चाहे वह आपके लिए ही लिखी हो।",
      "API key عوامی کوڈ میں لیک ہو جاتی ہے۔ ٹرائل اکاؤنٹ نمبر والے سوالوں سے ماڈل کی نقل کرتے ہیں۔ کچھ پیغام اسسٹنٹ سے اصول تڑوانا چاہتے ہیں۔ ہر key کا موازنہ اس کے اپنے ماضی سے کریں: پتہ، سوالوں کی لمبائی اور مقصد۔ اور لاگ کے اندر لکھی بات کبھی نہ مانیں، چاہے وہ آپ کے لیے ہی لکھی ہو۔"), {"level": "medium", "family": "ai"}),
    ("none", ("Sometimes nothing happened", "कभी-कभी कुछ हुआ ही नहीं", "کبھی کبھی کچھ ہوا ہی نہیں"),
     ("On a sale day or results day everything looks strange. If every suspect has an ordinary explanation, say so. A wrong block stops real customers, and an analyst who cries wolf is soon ignored. Report your confidence honestly: 60% sure means right about 6 times in 10.",
      "सेल या रिज़ल्ट के दिन सब अजीब लगता है। अगर हर संदिग्ध की सीधी वजह मिल जाए, तो वही कहिए। ग़लत रोक असली ग्राहकों को रोकती है, और बार-बार झूठा अलार्म देने वाले की कोई नहीं सुनता। भरोसा ईमानदारी से बताइए: 60% यानी 10 में लगभग 6 बार सही।",
      "سیل یا نتیجے کے دن سب عجیب لگتا ہے۔ اگر ہر مشتبہ کی سیدھی وجہ مل جائے تو وہی کہیں۔ غلط روک اصل گاہکوں کو روکتی ہے، اور بار بار جھوٹا الارم دینے والے کی کوئی نہیں سنتا۔ بھروسا ایمانداری سے بتائیں: 60% یعنی 10 میں تقریباً 6 بار درست۔"), {"level": "hard", "kind": "none"}),
)
# Asked in English, because interviews usually are. (question, points a good answer has, model answer)
INTERVIEW = (
    ("What is the difference between a brute force attack and password spraying?", (("one account", "single account", "one user"), ("many accounts", "many users", "multiple accounts", "several accounts"), ("lockout", "locked", "lock out", "avoid detection")), "Brute force tries many passwords on one account. Spraying tries one or two common passwords on many accounts, so no single account reaches the lockout limit. In logs, count failures per account and different accounts per address."),
    ("An alert says 400 failed log-ins from one address in an hour. What do you do first?", (("lookup", "look up", "owner", "whois", "who owns", "internal"), ("success", "successful", "logged in", "got in"), ("accounts", "users", "same account"), ("calendar", "change", "service account", "scheduled", "job")), "I check who owns the address, how many accounts it touched, and whether any log-in succeeded. If it is an internal job with an old password, I call the owner. If it is an unknown address, I block it, and I reset any account that let it in."),
    ("What does an HTTP 401 mean, and how is it different from 403?", (("authenticat", "log in", "login", "credential"), ("forbidden", "not allowed", "permission", "authoriz")), "401 means the server does not accept who you are yet: no or wrong credentials. 403 means it knows the request but does not allow it. Many 401s suggest password attacks. Many 403s suggest someone looking for pages they may not open."),
    ("How would you notice slow data theft with a valid account?", (("baseline", "usual", "normal behaviour", "normal behavior", "compare"), ("hours", "time", "night"), ("volume", "size", "megabyte", "download"), ("new address", "new ip", "location", "new device")), "The log-in itself looks fine, so I compare the account with its own past: new address, unusual hours, exports it does not normally make, and regular gaps between downloads. Then I confirm with the person before I decide."),
    ("What is a false positive, and why does it matter?", (("not an attack", "innocent", "harmless", "legitimate", "benign"), ("fatigue", "ignore", "trust", "tired"), ("customer", "business", "user", "cost")), "An alert for something harmless. Too many make analysts stop looking carefully, and acting on them can lock out real customers. I tune the rule, add context such as the change calendar, and record why the alert was closed."),
    ("Explain SQL injection to someone who is not technical.", (("input", "form", "types", "text box"), ("database",), ("prepared", "parameter", "separate")), "A website form is meant for plain words. In SQL injection, someone types a piece of database language instead, and a careless site runs it, which can show or change data. The fix is to keep what people type separate from commands, using prepared statements."),
    ("A colleague's session id appears from two addresses. Is it an attack?", (("not necessarily", "maybe", "depends", "not always", "could be"), ("browser", "user agent", "device"), ("vpn", "mobile", "wi-fi", "wifi", "network"), ("end the session", "revoke", "log out", "terminate", "invalidate")), "It depends. A phone that moves from Wi-Fi to mobile data changes address but keeps the same browser. If the browser changed too and sensitive pages were opened, I end all sessions, reset the account and look for how the session was stolen."),
    ("What would you put in an incident report?", (("time", "timeline", "when"), ("what happened", "what", "type"), ("impact", "affected", "scope"), ("action", "contain", "steps taken"), ("evidence", "logs", "indicator")), "When it was noticed, what happened in order, which systems and people are affected, the evidence with addresses and log lines, what we did to stop it, what is still unknown, and who to contact. In India many incidents must reach CERT-In within 6 hours of noticing them."),
    ("What is the first thing you do when you suspect a server is compromised?", (("isolate", "disconnect", "contain", "quarantine"), ("evidence", "logs", "preserve", "memory", "snapshot"), ("report", "escalate", "inform", "tell")), "I follow the incident plan: tell the lead, isolate the server from the network without wiping it, and preserve logs and a snapshot. I avoid a quick reboot or clean-up, because that destroys evidence."),
    ("How is an AI assistant attacked through prompt injection?", (("instruction", "text", "message", "prompt"), ("ignore", "override", "rules", "bypass"), ("data", "leak", "action", "tool"), ("limit", "permission", "access", "least privilege", "separate")), "Someone hides instructions in a message, page or file that the assistant reads, so that it breaks its rules, leaks data or misuses a tool. The model cannot be trusted to refuse every time, so the real fix is to limit what data and tools it can reach for that user, and to log and review its actions."),
    ("What is least privilege? Give an example.", (("only", "minimum", "need"), ("example", "clerk", "role", "read-only", "read only", "admin")), "Everyone and everything gets only the access needed for the job. For example, a billing clerk can open bills but not medical records. If the account is stolen, the damage stays small, and odd access stands out in the logs."),
    ("Which logs help you investigate a stolen API key?", (("api", "access log", "usage"), ("address", "ip"), ("time", "when", "first"), ("rotate", "revoke", "cancel", "new key")), "API access logs grouped by key and address, with time, size and purpose of the calls, plus billing. I look for the first call from an unknown address, cancel the key, issue a new one, and search public code for the leak."),
    ("What does MITRE ATT&CK give a security team?", (("tactic", "technique"), ("common language", "same words", "shared", "knowledge base", "framework"), ("gap", "coverage", "detect", "map")), "A public catalogue of attacker goals (tactics) and methods (techniques) with fixed numbers. Teams use it to describe incidents in the same words and to see which methods they cannot detect yet."),
    ("How do you decide the priority of two alerts that arrive together?", (("impact", "critical", "important", "sensitive"), ("active", "ongoing", "succeeded", "success"), ("confidence", "likelihood", "evidence")), "I compare impact, whether it is still going on or already succeeded, and how strong the evidence is. A successful log-in after many failures on a payment server comes before a blocked scan of a test site."),
    ("Tell me about a time you were wrong. What did you change?", (("i ", "my"), ("learn", "changed", "now i", "since then"), ("because", "result", "impact")), "Pick a real, small mistake. Say what you did, what it caused, how you fixed it, and what you do differently now. For example: I once blocked a shared hostel address because of failed log-ins, and forty students were locked out. Now I look up every address and check for successful log-ins before I block."),
)
# CERT-In Directions of 28 April 2022, Annexure I (20 incident types), shortened.
CERTIN_TYPES = (
    "Targeted scanning or probing of critical networks or systems", "Compromise of critical systems or information", "Unauthorised access to IT systems or data", "Website defacement or intrusion", "Malicious code (virus, ransomware, bots, cryptominers)",
    "Attacks on servers (database, mail, DNS) or network devices", "Identity theft, spoofing or phishing", "Denial of service (DoS, DDoS)", "Attacks on critical infrastructure, SCADA, operational technology or wireless networks", "Attacks on applications such as e-governance or e-commerce",
    "Data breach", "Data leak", "Attacks on Internet of Things devices or their systems", "Attacks or incidents affecting digital payment systems", "Attacks through malicious mobile apps", "Fake mobile apps", "Unauthorised access to social media accounts",
    "Suspicious activity affecting cloud systems or services", "Suspicious activity affecting big data, blockchain, virtual assets, robotics, 3D printing or drones", "Suspicious activity affecting artificial intelligence or machine learning systems",
)
# Which types fit each attack kind (0-based positions above), for the practice check.
CERTIN_FIT = {"brute_force": (2,), "password_spray": (2,), "credential_stuffing": (2, 6), "mfa_fatigue": (1, 2), "path_traversal": (2, 3, 5, 9), "sql_injection": (2, 5, 9, 10), "scanning": (0, 9), "slow_exfiltration": (1, 2, 10, 11), "stolen_session": (2, 6), "insider": (2, 10, 11),
              "leaked_key": (2, 11, 17, 19), "model_scraping": (17, 19), "prompt_injection": (9, 11, 19)}
