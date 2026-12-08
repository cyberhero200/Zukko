"""All texts Zukko says or shows, in Uzbek (main) and English.

Use ``t("key", name=...)``. The language comes from ``set_lang`` (config "language").
Missing English keys fall back to Uzbek, so Uzbek is always complete.
"""

from __future__ import annotations

_LANG = {"value": "uz"}

UZ = {
    # small talk
    "greet": ["Assalomu alaykum! Xizmatingizga tayyorman.", "Va alaykum assalom! Nima yordam kerak?", "Salom! {name} shu yerda."],
    "how_are_you": ["Zo'r! Protsessor salqin, kayfiyat a'lo. O'zingiz-chi?", "Yaxshi, rahmat! Internetsiz ham baxtliman."],
    "who": "Men {name}, o'zbek tilida gapiradigan kompyuter yordamchisiman. Internetsiz ishlayman va eski kompyuterlarda ham uchib yuraman.",
    "thanks": ["Arziydi!", "Doim xizmatingizdaman.", "Hech gap emas!"],
    "bye": ["Xayr! Kerak bo'lsam, chaqiring.", "Ko'rishguncha!"],
    "sleep": "Mayli, dam olaman. Kerak bo'lsam, {name} deb chaqiring.",
    "wake": "Labbay?",
    "unknown": ["Kechirasiz, tushunmadim. Yordam deng, nima qila olishimni aytaman.", "Hmm, buni hali o'rganmadim. Yordam deb so'rang."],
    "help": ("Men mana bularni qila olaman: vaqt va sanani aytaman, saytlar, dasturlar, papka va fayllarni ochaman, "
             "fayl qidiraman, Google va YouTube'da qidiraman, taymer qo'yaman, eslatma yozaman, ovozni boshqaraman, "
             "skrinshot olaman, kompyuterni qulflayman yoki o'chiraman, ob-havoni aytaman, hisoblayman, latifa aytaman, siz haqingizda eslab qolaman (\"Ismim ...\") va ChatGPT, Claude yoki Gemini'ga vazifa beraman."),
    "confirm_shutdown": "Rostdan ham kompyuterni o'chiraymi? Ha yoki yo'q deng.",
    "confirm_restart": "Rostdan ham kompyuterni qayta yuklaymi? Ha yoki yo'q deng.",
    "cancelled": "Bekor qilindi. Kompyuter joyida qoladi.",
    "error": "Xatolik yuz berdi: {e}",
    # time
    "time": "Hozir soat {h}:{m:02d}.",
    "date": "Bugun {d}-{month}, {weekday}.",
    "weekdays": ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"],
    "months": ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
    "timer_ask": "Necha daqiqaga qo'yay? Masalan: besh daqiqaga taymer qo'y.",
    "timer_set": "Taymer qo'yildi: {dur}.",
    "timer_done": "Diqqat! Taymer vaqti tugadi.",
    "hours": "{n} soat", "minutes": "{n} daqiqa", "seconds": "{n} soniya",
    # notes
    "note_ask": "Nimani yozib qo'yay?",
    "note_saved": "Yozib qo'ydim: {text}.",
    "notes_none": "Hozircha eslatmalar yo'q.",
    "notes_list": "Eslatmalaringiz: {items}.",
    "notes_cleared": "Barcha eslatmalar o'chirildi. Toza varaq!",
    # web
    "opening": "{what} ochilmoqda.",
    "search_ask": "Nimani qidiray?",
    "searching": "Qidiryapman: {q}.",
    "youtube": "YouTube'da qidiryapman: {q}.",
    "weather_offline": "Ob-havoni bilish uchun internet kerak. Hozir ulanib bo'lmadi.",
    "weather": "{city}: {temp} daraja", "feels": ". His qilinishi {feels} daraja",
    "cold": ". Issiq kiyining, sovuq!", "hot": ". Ko'proq suv iching!",
    "w_clear": "ochiq, quyoshli", "w_partly": "qisman bulutli", "w_cloudy": "bulutli", "w_fog": "tumanli",
    "w_rain": "yomg'ir", "w_snow": "qor", "w_storm": "momaqaldiroq",
    # apps & files
    "app_missing": "Kechirasiz, {app} dasturini topa olmadim.",
    "open_unknown": "{name} degan narsani topa olmadim. Boshqacha aytib ko'ring.",
    "apps": {"calculator": "Kalkulyator", "notepad": "Bloknot", "files": "Fayllar", "terminal": "Terminal",
             "settings": "Sozlamalar", "taskmgr": "Vazifalar dispetcheri", "paint": "Rasm chizish dasturi", "telegram": "Telegram"},
    "folders": {"documents": "Hujjatlar", "downloads": "Yuklamalar", "pictures": "Rasmlar", "music": "Musiqa",
                "videos": "Videolar", "desktop": "Ish stoli", "home": "Shaxsiy papka"},
    "folder_missing": "{folder} papkasi topilmadi.",
    "file_ask": "Qaysi faylni qidiray? Masalan: referat faylini top.",
    "file_searching": "Qidiryapman...",
    "file_none": "{q} nomli fayl topilmadi.",
    "file_opened": "Topdim va ochdim: {file}.",
    "file_many": "{n} ta fayl topdim. Eng mosini ochdim: {file}.",
    "recent_none": "Yaqinda o'zgargan fayllar topilmadi.",
    "recent": "Oxirgi fayllar: {items}.",
    # system
    "screenshot": "Skrinshot saqlandi: {path}",
    "screenshot_fail": "Skrinshot olib bo'lmadi. Pillow kutubxonasini o'rnating.",
    "vol_up": "Ovoz balandlatildi.", "vol_down": "Ovoz pasaytirildi.", "vol_mute": "Ovoz o'chirildi.",
    "vol_unmute": "Ovoz yoqildi.", "vol_fail": "Ovozni boshqarib bo'lmadi.",
    "locked": "Kompyuter qulflandi.",
    "pc_sleep": "Kompyuter uyqu rejimiga o'tmoqda. Xayrli tun!",
    "shutdown": "Kompyuter 10 soniyada o'chadi. Xayr!",
    "restart": "Kompyuter qayta yuklanmoqda.",
    "battery": "Batareya: {p} foiz{plug}.", "battery_plug": ", quvvatlanmoqda", "battery_none": "Batareya ma'lumotini olib bo'lmadi.",
    # fun
    "coin": ["Gerb tushdi!", "Raqam tushdi!"],
    "dice": "Zar tashladim: {n}.",
    "calc": "Javob: {r}.",
    "div_zero": "Nolga bo'lib bo'lmaydi. Hatto men ham qila olmayman!",
    "jokes": [
        "Afandidan so'rashibdi: Internet nima? Afandi aytibdi: Hamma narsani biladigan, lekin hech narsani eslab qolmaydigan qo'shni.",
        "Afandi kalkulyator sotib olibdi. Nega olding deyishsa: Xotinim bilan bahslashganda kim haq ekanini hisoblab beradi, debdi. Hali ham hisoblayapti.",
        "Mehmon Wi-Fi parolini so'rabdi. Afandi aytibdi: Avval choy iching, keyin parol. O'zbekchilik!",
        "Men oflayn ishlayman. Internet o'chsa ham xafa bo'lmayman. Siz ham shunday bo'ling!",
        "Kompyuterim: Sizga dam kerak, dedi. Men: Sen-chi? dedim. U: Menda yuzta yangilanish kutib turibdi, dedi.",
        "Sichqonchamni yo'qotib qo'ydim. Mushugim esa juda mamnun ko'rinadi.",
        "Dasturchi do'kondan non olib kel deyishsa, nonni topa olmay, xato xabarini qaytaribdi.",
    ],
    # UI
    "ui_title": "{name} — o'zbek tilidagi yordamchi",
    "ui_loading": "Yuklanmoqda...",
    "ui_talk": "● Gapiring",
    "ui_you": "Siz",
    "ui_wake": "\"{name}\" deb chaqirganda uyg'onsin",
    "ui_voice": "Ovozli javob",
    "ui_lang": "Til",
    "ui_hello": "Assalomu alaykum! Men {name}. Yozing yoki gapiring. Nima qila olishimni bilish uchun \"yordam\" deb yozing.",
    "ui_no_tts": "Ovozli javob uchun espeak-ng kerak (README'ga qarang). Hozircha yozib javob beraman.",
    "ui_no_mic": "Mikrofon uchun vosk va sounddevice o'rnatilmagan. Hozircha matn rejimida ishlayman.",
    "ui_model_ask": "O'zbek nutqini tanish modeli kerak ({size}, bir marta yuklanadi).\nShundan keyin {name} internetsiz ishlaydi.\n\nHozir yuklab olaymi?",
    "ui_model_dl": "Model yuklanmoqda: {p}%",
    "ui_model_ok": "Model tayyor!",
    "ui_model_fail": "Modelni yuklab bo'lmadi ({e}). Internetni tekshiring yoki README'dagi qo'lda o'rnatish yo'lini ko'ring.",
    "ui_text_mode": "Matn rejimi",
    "ui_mic_not_ready": "Mikrofon hali tayyor emas. Model yuklanganini tekshiring.",
    "ui_restart_lang": "Til o'zgardi. To'liq kuchga kirishi uchun Zukko'ni qayta oching.",
    "st_type": "Yozing — men javob beraman",
    "st_wake": "\"{name}\" deb chaqiring",
    "st_listening": "Tinglayapman...",
    "st_hearing": "Eshitaman...",
    "ai_offline": "Sun'iy intellekt bilan bog'lanib bo'lmadi.",
}

EN = {
    "greet": ["Hello! Ready to help.", "Hi there! What can I do for you?", "Hey! {name} is here."],
    "how_are_you": ["Great! CPU is cool, mood is excellent. And you?", "Fine, thanks! Happy even without internet."],
    "who": "I'm {name}, a voice assistant built for Uzbek first, and English too. I work offline and run fine on old computers.",
    "thanks": ["You're welcome!", "Always happy to help.", "No problem!"],
    "bye": ["Bye! Call me when you need me.", "See you!"],
    "sleep": "Okay, taking a break. Say {name} when you need me.",
    "wake": "Yes?",
    "unknown": ["Sorry, I didn't get that. Say help to hear what I can do.", "Hmm, I haven't learned that yet. Try saying help."],
    "help": ("I can tell the time and date, open websites, apps, folders and files, find files, search Google and YouTube, "
             "set timers, take notes, control the volume, take screenshots, lock or shut down the computer, "
             "tell the weather, do math, tell jokes, remember things about you (\"My name is ...\") and hand tasks to ChatGPT, Claude or Gemini."),
    "confirm_shutdown": "Do you really want me to shut down the computer? Say yes or no.",
    "confirm_restart": "Do you really want me to restart the computer? Say yes or no.",
    "cancelled": "Cancelled. The computer stays on.",
    "error": "Something went wrong: {e}",
    "time": "It's {h}:{m:02d}.",
    "date": "Today is {weekday}, {month} {d}.",
    "weekdays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "timer_ask": "For how long? For example: set a timer for five minutes.",
    "timer_set": "Timer set for {dur}.",
    "timer_done": "Attention! Your timer is done.",
    "hours": "{n} hours", "minutes": "{n} minutes", "seconds": "{n} seconds",
    "note_ask": "What should I write down?",
    "note_saved": "Noted: {text}.",
    "notes_none": "No notes yet.",
    "notes_list": "Your notes: {items}.",
    "notes_cleared": "All notes deleted. Clean slate!",
    "opening": "Opening {what}.",
    "search_ask": "What should I search for?",
    "searching": "Searching for {q}.",
    "youtube": "Searching YouTube for {q}.",
    "weather_offline": "I need internet for the weather, and I couldn't connect.",
    "weather": "{city}: {temp} degrees", "feels": ". Feels like {feels}",
    "cold": ". Dress warm!", "hot": ". Drink plenty of water!",
    "w_clear": "clear and sunny", "w_partly": "partly cloudy", "w_cloudy": "cloudy", "w_fog": "foggy",
    "w_rain": "rain", "w_snow": "snow", "w_storm": "thunderstorm",
    "app_missing": "Sorry, I couldn't find {app}.",
    "open_unknown": "I couldn't find {name}. Try saying it another way.",
    "apps": {"calculator": "Calculator", "notepad": "Notepad", "files": "Files", "terminal": "Terminal",
             "settings": "Settings", "taskmgr": "Task Manager", "paint": "Paint", "telegram": "Telegram"},
    "folders": {"documents": "Documents", "downloads": "Downloads", "pictures": "Pictures", "music": "Music",
                "videos": "Videos", "desktop": "Desktop", "home": "Home folder"},
    "folder_missing": "I couldn't find the {folder} folder.",
    "file_ask": "Which file should I look for? For example: find my essay file.",
    "file_searching": "Searching...",
    "file_none": "No file called {q} found.",
    "file_opened": "Found it and opened: {file}.",
    "file_many": "Found {n} files. Opened the best match: {file}.",
    "recent_none": "No recently changed files found.",
    "recent": "Recent files: {items}.",
    "screenshot": "Screenshot saved: {path}",
    "screenshot_fail": "Couldn't take a screenshot. Please install Pillow.",
    "vol_up": "Volume up.", "vol_down": "Volume down.", "vol_mute": "Muted.", "vol_unmute": "Unmuted.",
    "vol_fail": "Couldn't control the volume.",
    "locked": "Computer locked.",
    "pc_sleep": "Going to sleep. Good night!",
    "shutdown": "Shutting down in 10 seconds. Bye!",
    "restart": "Restarting the computer.",
    "battery": "Battery: {p} percent{plug}.", "battery_plug": ", charging", "battery_none": "Couldn't read the battery.",
    "coin": ["Heads!", "Tails!"],
    "dice": "I rolled a {n}.",
    "calc": "The answer is {r}.",
    "div_zero": "You can't divide by zero. Not even I can!",
    "jokes": [
        "Someone asked Afandi what the internet is. He said: a neighbour who knows everything and remembers nothing.",
        "Afandi bought a calculator to settle arguments with his wife. It's still calculating.",
        "I work offline. When the internet goes down, I don't panic. Be like me!",
        "I lost my mouse. My cat looks very pleased.",
        "My computer told me I need a break. I said: what about you? It said: I have a hundred updates waiting.",
    ],
    "ui_title": "{name} — voice assistant",
    "ui_loading": "Loading...",
    "ui_talk": "● Talk",
    "ui_you": "You",
    "ui_wake": "Wake up when I say \"{name}\"",
    "ui_voice": "Voice replies",
    "ui_lang": "Language",
    "ui_hello": "Hello! I'm {name}. Type or talk to me. Type \"help\" to see what I can do.",
    "ui_no_tts": "Voice replies need espeak-ng (see README). I'll answer in text for now.",
    "ui_no_mic": "vosk and sounddevice aren't installed, so the microphone is off. Text mode for now.",
    "ui_model_ask": "The English speech model is needed ({size}, downloaded once).\nAfter that {name} works offline.\n\nDownload it now?",
    "ui_model_dl": "Downloading model: {p}%",
    "ui_model_ok": "Model ready!",
    "ui_model_fail": "Couldn't download the model ({e}). Check your internet or see the manual install steps in the README.",
    "ui_text_mode": "Text mode",
    "ui_mic_not_ready": "The microphone isn't ready yet. Check that the model is downloaded.",
    "ui_restart_lang": "Language changed. Reopen Zukko for it to fully apply.",
    "st_type": "Type and I'll answer",
    "st_wake": "Say \"{name}\"",
    "st_listening": "Listening...",
    "st_hearing": "I'm listening...",
    "ai_offline": "Couldn't reach the AI.",
}

TABLES = {"uz": UZ, "en": EN}
LANGS = {"uz": "O'zbekcha", "en": "English"}


def set_lang(lang: str) -> None:
    _LANG["value"] = lang if lang in TABLES else "uz"


def lang() -> str:
    return _LANG["value"]


def raw(key: str):
    """The raw value (string, list or dict) for the current language."""
    return TABLES[lang()].get(key, UZ.get(key, key))


def t(key: str, **kw) -> str:
    import random
    val = raw(key)
    if isinstance(val, list):
        val = random.choice(val)
    try:
        return val.format(**kw) if kw else val
    except (KeyError, IndexError, ValueError):
        return val


# ---------------------------------------------------------------------------
# First-run welcome guide
# ---------------------------------------------------------------------------
UZ.update({
    "set_title": "Sozlamalar",
    "set_tab_general": "Umumiy", "set_tab_voice": "Ovoz", "set_tab_keys": "Tugmalar", "set_tab_ai": "AI",
    "set_language": "Til", "set_look": "Ko'rinish", "set_look_orb": "Shar (Orb)", "set_look_window": "Oyna",
    "set_orb_pos": "Shar joyi", "set_top": "Tepada", "set_bottom": "Pastda",
    "set_captions": "Aytganlaringizni orb tagida ko'rsatish", "set_caption_style": "Subtitr rangi",
    "set_cap_auto": "Avto", "set_cap_dark": "Oq matn, qora chiziq", "set_cap_light": "Qora matn, oq chiziq",
    "set_anim": "Animatsiyalar", "set_updates": "Yangilanishlarni tekshirish", "set_city": "Shahar (ob-havo uchun)",
    "set_name": "Yordamchi ismi", "set_on": "Yoqilgan", "set_off": "O'chirilgan",
    "set_listen": "Qachon tinglasin", "set_listen_wake": "\"Zukko\" deganda", "set_listen_hotkey": "Faqat tugma bilan",
    "set_listen_hint": "Zukko boshqa gaplarni hech qayerga yubormaydi va saqlamaydi.",
    "set_speak": "Ovozli javob", "set_engine": "Ovoz sifati", "set_engine_auto": "Tabiiy (internet) + oflayn",
    "set_engine_espeak": "Faqat oflayn", "set_gender": "Ovoz", "set_male": "Sardor", "set_female": "Madina",
    "set_speed": "Tezlik", "set_slow": "Sekin", "set_normal": "O'rtacha", "set_fast": "Tez",
    "set_test_voice": "Ovozni sinash",
    "set_hotkeys": "Har qanday dasturda ishlaydigan tugmalar", "set_hk_voice": "Ovoz rejimi", "set_hk_type": "Yozish rejimi",
    "set_hk_record": "Tugmalarni bosing...", "set_hk_reset": "Asl holiga qaytarish",
    "set_hk_hint_mac": "Hozir tugmalar faqat Zukko oynasi oldinda bo'lganda ishlaydi. Boshqa dasturlarda ham ishlashi uchun bir marta Accessibility ruxsatini bering.",
    "set_hk_grant": "Ruxsat berish (bir marta)",
    "set_hk_ok_mac": "Tugmalar har qanday dasturda ishlaydi.",
    "set_hk_hint": "Ustiga bosing va yangi tugmalar birikmasini bosing.",
    "set_brain": "Asosiy miya (tushunishga yordam beradi)", "set_none": "Yo'q", "set_other": "Boshqa",
    "set_key": "API kalit", "set_model": "Model", "set_url": "Manzil (URL)", "set_get_key": "Kalit olish",
    "set_show": "Ko'rsatish", "set_ai_hint": "Ulangan AI'larga vazifa bering: \"Claude'dan so'ra: ...\". Kalitlar faqat shu kompyuterda saqlanadi.",
    "set_save": "Saqlash", "set_cancel": "Bekor qilish", "set_saved": "Sozlamalar saqlandi.",
    "st_hotkey": "Gapirish uchun {key}",
    "orb_settings": "Sozlamalar",
})

UZ.update({
    "hud_metrics": "TIZIM KO'RSATKICHLARI", "hud_cpu": "PROTSESSOR", "hud_ram": "XOTIRA",
    "hud_system": "TIZIM", "hud_online": "ONLAYN", "hud_mode": "REJIM",
    "hud_mode_idle": "KUTISH", "hud_mode_listening": "Tinglash", "hud_mode_thinking": "TAHLIL",
    "hud_mode_speaking": "JAVOB", "hud_mode_text": "MATN",
    "hud_state_idle": "TAYYOR", "hud_state_listening": "TINGLAYAPMAN", "hud_state_thinking": "TAHLIL QILYAPMAN",
    "hud_state_speaking": "GAPIRYAPMAN",
    "set_hud": "Ekran burchaklarida HUD",
})

UZ.update({
    "os_core": "Zukko yadrosi", "os_system": "Tizim", "os_permissions": "Ruxsatlar", "os_memory": "Xotira",
    "os_log": "Faollik jurnali", "os_cpu": "Protsessor", "os_ram": "Xotira", "os_disk": "Disk", "os_battery": "Batareya",
    "os_perm_files": "Fayllarni ko'rish", "os_perm_screen": "Ekranni tahlil", "os_perm_system": "Tizimni boshqarish",
    "os_perm_internet": "Internetdan qidirish", "os_perm_dry_run": "Sinov rejimi (bajarmasdan)", "os_stop": "TO'XTATISH",
    "os_state_idle": "Tayyor", "os_state_listening": "Tinglayapman", "os_state_thinking": "O'ylayapman",
    "os_state_speaking": "Gapiryapman", "os_mic_on": "Mikrofon: lokal", "os_mic_off": "Mikrofon o'chiq",
    "os_offline_brain": "oflayn miya", "os_uptime": "Ish vaqti",
    "os_mem_export": "Eksport", "os_mem_clear": "Hammasini o'chirish", "os_mem_exported": "Xotira saqlandi: {path}",
    "os_show": "Zukko OS paneli",
})

UZ.update({
    "perm_blocked": "Bu amal uchun ruxsat o'chirilgan: {what}. Zukko OS → Ruxsatlar bo'limida yoqishingiz mumkin.",
    "perm_files": "fayllar", "perm_internet": "internet", "perm_screen": "ekran", "perm_system": "tizimni boshqarish",
    "dry_run": "Sinov rejimi yoqilgan: \"{what}\" bajarilmadi, faqat ko'rsatildi.",
    "plan_confirm": "Reja: {plan}. Bajaraymi? Ha yoki yo'q deng.",
    "plan_done": "Bajarildi: {plan}.",
    "plan_stopped": "To'xtatildi.",
    "stopped": "To'xtatdim. Hamma ishlar to'xtadi.",
    "no_last_files": "Avval fayllar ro'yxatini so'rang, masalan: yuklamalarda nima bor.",
    "sys_status": "Protsessor {cpu}%, xotira {mem}% band, diskda {free} bo'sh.",
    "sys_status_basic": "Diskda {free} bo'sh.",
    "folder_list": "{folder}: {n} ta fayl, {d} ta papka. Yangilari: {items}.",
    "folder_empty": "{folder} papkasi bo'sh.",
    "largest": "{folder} papkasidagi eng katta {n} ta fayl: {items}. Hech narsa o'zgartirilmadi.",
    "doc_fail": "{file} faylini o'qib bo'lmadi: {e}",
    "doc_empty": "{file} ichida o'qiladigan matn topilmadi.",
    "doc_summary": "{file}: {s}",
    "doc_summary_local": "{file} ({w} so'z), boshlanishi: {s}",
    "screen_need_ai": "Ekranni tushunish uchun Sozlamalar → AI'da asosiy miyani ulang (ChatGPT, Claude yoki Gemini). Ekran faqat siz so'raganingizda olinadi.",
    "alert_battery": "Batareya {p} foiz qoldi. Quvvatlagichni ulang.",
    "alert_disk": "Diskda faqat {free} joy qoldi. \"Eng katta fayllar\" deb so'rang, nimani o'chirish mumkinligini ko'rsataman.",
    "good_morning": "Xayrli tong{user}! Bugun {date}. Kuningiz zo'r o'tsin!",
    "good_evening": "Xayrli kech{user}! Bugun ham zo'r ishladingiz.",
})

UZ.update({
    "greet_name": "Assalomu alaykum, {user}! Nima yordam kerak?",
    "mem_name_saved": "Tanishganimdan xursandman, {user}! Endi sizni shunday chaqiraman.",
    "mem_name": "Sizning ismingiz {user}.",
    "mem_no_name": "Hali ismingizni bilmayman. \"Ismim ...\" deb ayting.",
    "mem_saved": "Eslab qoldim!",
    "mem_list": "Men bilganlarim: {items}.",
    "mem_empty": "Hozircha siz haqingizda hech narsa eslab qolmaganman.",
    "mem_forgot": "Unutdim.",
    "mem_not_found": "Bunday narsani eslab qolmagan ekanman.",
})

UZ.update({
    "ai_started": "Yaxshi, {p}ga topshirdim. Tayyor bo'lganda aytaman.",
    "ai_done": "{p} javob berdi:",
    "ai_failed": "{p} bilan bog'lanib bo'lmadi: {e}",
    "ai_not_set": "{p} hali ulanmagan. Sozlamalar → AI bo'limida kalitni kiriting.",
    "ai_ask_what": "{p}dan nimani so'ray?",
    "ai_full_in_chat": "To'liq javob chatda.",
})

UZ.update({
    "safe_mode": "Oxirgi safar Zukko kutilmaganda yopilgan edi, shuning uchun bu safar xavfsiz rejimda ochildim (global tugmalar o'chiq). Keyingi safar odatdagidek ishlayman.",
    "inst_drag": "macOS Zukko'ga o'zini o'rnatishga ruxsat bermadi. Ochilgan oynada Zukko'ni Applications papkasiga sudrang (Replace) va qayta oching.",
    "inst_ask": "Zukko hozir disk obrazidan ochildi.\nApplications papkasiga o'rnatib, disk obrazini o'zim chiqarib (eject), yuklangan faylni Bin'ga tashlab qo'yaymi?",
})

UZ.update({
    "orb_open": "Chatni ochish",
    "orb_type": "Yozib so'rash",
    "orb_top": "Tepada",
    "orb_bottom": "Pastda",
    "orb_center": "O'rtaga qaytarish",
    "orb_quit": "{name}'dan chiqish",
    "orb_hint": "Yozing yoki \"Zukko\" deng.",
    "orb_ready": "Tayyorman! \"Zukko\" deng yoki meni bosing.",
    "ui_to_orb": "Kichraytirish",
})

UZ.update({
    "up_title": "Yangi versiya chiqdi!",
    "up_text": "Zukko {new} tayyor (sizda {old}).\nHozir yangilaymi?",
    "up_yes": "Yangilash",
    "up_later": "Keyinroq",
    "up_skip": "Bu versiyani o'tkazish",
    "up_page": "Yuklab olish sahifasi",
    "up_manual": "Bu kompyuter uchun avtomatik yangilash yo'q. Sahifadan yuklab oling.",
    "up_source": "Kod orqali ishlatyapsiz: yangilash uchun git pull qiling.",
    "up_downloading": "Yuklanmoqda: {p}%",
    "up_installing": "O'rnatilmoqda... Zukko o'zi qayta ochiladi.",
    "up_failed": "Yangilab bo'lmadi: {e}",
    "up_latest": "Sizda eng oxirgi versiya ({v}). Hammasi joyida!",
    "up_found": "Yangi versiya bor: {v}. Oynada tasdiqlang.",
    "up_offline": "Yangilanishni tekshirish uchun internet kerak.",
    "up_whats_new": "Nimalar yangi:",
})

UZ.update({
    "ob_welcome_title": "Assalomu alaykum!",
    "ob_welcome_text": "Men Zukko — o'zbek tilida gapiradigan kompyuter yordamchingiz.\nBir necha qadamda hammasini sozlab olamiz.",
    "ob_lang": "Tilni tanlang",
    "ob_start": "Boshlash",
    "ob_next": "Keyingi",
    "ob_back": "Orqaga",
    "ob_skip": "Keyinroq",
    "ob_finish": "Zukko'ni ochish",
    "ob_mic_title": "Mikrofon",
    "ob_mic_text": "Buyruqlaringizni eshitishim uchun mikrofonga ruxsat kerak.\nOvozingiz kompyuterdan hech qayerga chiqmaydi.",
    "ob_mic_test": "Mikrofonni sinash",
    "ob_mic_say": "Biror narsa deng...",
    "ob_mic_ok": "Ajoyib! Sizni eshityapman.",
    "ob_mic_quiet": "Ovoz juda past. Mikrofonga yaqinroq gapiring yoki ruxsatni tekshiring.",
    "ob_mic_fail": "Mikrofonga ulanib bo'lmadi.",
    "ob_mic_help_mac": "Mac: System Settings → Privacy & Security → Microphone → Zukko'ni yoqing.",
    "ob_mic_help_win": "Windows: Sozlamalar → Maxfiylik → Mikrofon → ilovalarga ruxsat bering.",
    "ob_mic_help_linux": "Linux: Ovoz sozlamalarida to'g'ri mikrofon tanlanganini tekshiring.",
    "ob_mic_missing": "Mikrofon kutubxonalari o'rnatilmagan. Zukko matn rejimida ishlaydi.",
    "ob_model_title": "O'zbek tilini o'rganish",
    "ob_model_text": "Nutqni tanish modeli ({size}) bir marta yuklanadi.\nShundan keyin Zukko internetsiz ishlaydi.",
    "ob_model_dl": "Yuklab olish",
    "ob_model_ready": "Model tayyor ✓",
    "ob_model_fail": "Yuklab bo'lmadi: {e}",
    "ob_model_manual": "Brauzerda yuklab olish",
    "ob_model_check": "Yuklab oldim, tekshir",
    "ob_model_manual_hint": "Fayl Yuklamalar (Downloads) papkasiga tushsin, keyin \"tekshir\" ni bosing.",
    "ob_model_notfound": "Yuklamalar papkasida model topilmadi. Yuklash tugaganini tekshiring.",
    "ob_voice_title": "Ovoz",
    "ob_voice_text": "Men javoblarimni ovoz chiqarib aytaman.",
    "ob_voice_test": "Ovozni eshitish",
    "ob_voice_line": "Assalomu alaykum! Men Zukko. Tanishganimdan xursandman!",
    "ob_voice_ok": "Eshitdingizmi? Ovoz ishlayapti.",
    "ob_voice_missing": "Ovoz dasturi (espeak-ng) topilmadi.",
    "ob_voice_help_mac": "Terminalda: brew install espeak-ng",
    "ob_voice_help_win": "github.com/espeak-ng/espeak-ng/releases dan .msi faylni o'rnating.",
    "ob_voice_help_linux": "Terminalda: sudo apt install espeak-ng",
    "ob_howto_title": "Qanday ishlatiladi",
    "ob_howto_text": "\"Zukko\" deng — men \"Labbay?\" deb javob beraman.\nKeyin buyruq bering. Yoki Ctrl + Space bosing, yoki yozing.",
    "ob_howto_examples": ["Soat necha?", "YouTube'ni och", "Besh daqiqaga taymer qo'y", "Referat faylini top", "Latifa ayt"],
    "ob_done_title": "Hammasi tayyor!",
    "ob_done_text": "Zukko sizning xizmatingizda.\nYoqqan bo'lsa, GitHub'da ⭐ bosib qo'ying!",
})

EN.update({
    "set_title": "Settings",
    "set_tab_general": "General", "set_tab_voice": "Voice", "set_tab_keys": "Shortcuts", "set_tab_ai": "AI",
    "set_language": "Language", "set_look": "Look", "set_look_orb": "Orb", "set_look_window": "Window",
    "set_orb_pos": "Orb position", "set_top": "Top", "set_bottom": "Bottom",
    "set_captions": "Show what you say under the orb", "set_caption_style": "Caption colour",
    "set_cap_auto": "Auto", "set_cap_dark": "White text, black outline", "set_cap_light": "Black text, white outline",
    "set_anim": "Animations", "set_updates": "Check for updates", "set_city": "City (for weather)",
    "set_name": "Assistant name", "set_on": "On", "set_off": "Off",
    "set_listen": "When to listen", "set_listen_wake": "When I say \"Zukko\"", "set_listen_hotkey": "Only with the shortcut",
    "set_listen_hint": "Zukko never sends or stores anything else it hears.",
    "set_speak": "Voice replies", "set_engine": "Voice quality", "set_engine_auto": "Natural (online) + offline",
    "set_engine_espeak": "Offline only", "set_gender": "Voice", "set_male": "Male", "set_female": "Female",
    "set_speed": "Speed", "set_slow": "Slow", "set_normal": "Normal", "set_fast": "Fast",
    "set_test_voice": "Test voice",
    "set_hotkeys": "Shortcuts that work in any app", "set_hk_voice": "Voice mode", "set_hk_type": "Type mode",
    "set_hk_record": "Press keys...", "set_hk_reset": "Reset to defaults",
    "set_hk_hint_mac": "Right now shortcuts work while Zukko is in front. To use them in every app, allow Accessibility once.",
    "set_hk_grant": "Allow (once)",
    "set_hk_ok_mac": "Shortcuts work in every app.",
    "set_hk_hint": "Click a shortcut, then press the new key combination.",
    "set_brain": "Main brain (helps understanding)", "set_none": "None", "set_other": "Other",
    "set_key": "API key", "set_model": "Model", "set_url": "URL", "set_get_key": "Get a key",
    "set_show": "Show", "set_ai_hint": "Give tasks to connected AIs: \"Ask Claude ...\". Keys stay on this computer.",
    "set_save": "Save", "set_cancel": "Cancel", "set_saved": "Settings saved.",
    "st_hotkey": "Press {key} to talk",
    "orb_settings": "Settings",
})

EN.update({
    "hud_metrics": "SYSTEM METRICS", "hud_cpu": "CPU LOAD", "hud_ram": "MEMORY",
    "hud_system": "SYSTEM", "hud_online": "ONLINE", "hud_mode": "MODE",
    "hud_mode_idle": "STANDBY", "hud_mode_listening": "Listening", "hud_mode_thinking": "ANALYSIS",
    "hud_mode_speaking": "RESPONSE", "hud_mode_text": "TEXT",
    "hud_state_idle": "READY", "hud_state_listening": "Listening", "hud_state_thinking": "SCANNING",
    "hud_state_speaking": "Speaking",
    "set_hud": "HUD in screen corners",
})

EN.update({
    "os_core": "Zukko core", "os_system": "System", "os_permissions": "Permissions", "os_memory": "Memory",
    "os_log": "Activity log", "os_cpu": "CPU", "os_ram": "Memory", "os_disk": "Disk", "os_battery": "Battery",
    "os_perm_files": "Read files", "os_perm_screen": "Screen analysis", "os_perm_system": "System control",
    "os_perm_internet": "Web search", "os_perm_dry_run": "Dry run (don't execute)", "os_stop": "STOP",
    "os_state_idle": "Ready", "os_state_listening": "Listening", "os_state_thinking": "Thinking",
    "os_state_speaking": "Speaking", "os_mic_on": "Mic: local", "os_mic_off": "Mic off",
    "os_offline_brain": "offline brain", "os_uptime": "Uptime",
    "os_mem_export": "Export", "os_mem_clear": "Clear all", "os_mem_exported": "Memory saved: {path}",
    "os_show": "Zukko OS panel",
})

EN.update({
    "perm_blocked": "Permission for this is turned off: {what}. You can turn it on in Zukko OS → Permissions.",
    "perm_files": "files", "perm_internet": "internet", "perm_screen": "screen", "perm_system": "system control",
    "dry_run": "Dry-run mode is on: \"{what}\" was not executed, only shown.",
    "plan_confirm": "Plan: {plan}. Shall I go ahead? Say yes or no.",
    "plan_done": "Done: {plan}.",
    "plan_stopped": "Stopped.",
    "stopped": "Stopped. Everything is halted.",
    "no_last_files": "Ask for a list first, for example: what's in downloads.",
    "sys_status": "CPU {cpu}%, memory {mem}% used, {free} free on disk.",
    "sys_status_basic": "{free} free on disk.",
    "folder_list": "{folder}: {n} files, {d} folders. Newest: {items}.",
    "folder_empty": "The {folder} folder is empty.",
    "largest": "The {n} largest files in {folder}: {items}. Nothing was changed.",
    "doc_fail": "Couldn't read {file}: {e}",
    "doc_empty": "No readable text found in {file}.",
    "doc_summary": "{file}: {s}",
    "doc_summary_local": "{file} ({w} words) begins: {s}",
    "screen_need_ai": "To understand the screen, connect a main brain in Settings → AI (ChatGPT, Claude or Gemini). The screen is only captured when you ask.",
    "alert_battery": "Battery is at {p} percent. Plug in the charger.",
    "alert_disk": "Only {free} left on disk. Ask for \"largest files\" and I'll show what could go.",
    "good_morning": "Good morning{user}! Today is {date}. Have a great day!",
    "good_evening": "Good evening{user}! Great work today.",
})

EN.update({
    "greet_name": "Hello, {user}! What can I do for you?",
    "mem_name_saved": "Nice to meet you, {user}! I'll call you that from now on.",
    "mem_name": "Your name is {user}.",
    "mem_no_name": "I don't know your name yet. Say \"My name is ...\".",
    "mem_saved": "Got it, I'll remember that!",
    "mem_list": "Here's what I know: {items}.",
    "mem_empty": "I haven't remembered anything about you yet.",
    "mem_forgot": "Forgotten.",
    "mem_not_found": "I don't remember anything like that.",
})

EN.update({
    "ai_started": "Okay, I've handed it to {p}. I'll tell you when it's ready.",
    "ai_done": "{p} answered:",
    "ai_failed": "Couldn't reach {p}: {e}",
    "ai_not_set": "{p} isn't connected yet. Add its key in Settings → AI.",
    "ai_ask_what": "What should I ask {p}?",
    "ai_full_in_chat": "The full answer is in the chat.",
})

EN.update({
    "safe_mode": "Zukko closed unexpectedly last time, so I started in safe mode (global shortcuts off). Next time I'll start normally.",
    "inst_drag": "macOS didn't let Zukko install itself. In the window that opened, drag Zukko to Applications (Replace) and open it again.",
    "inst_ask": "Zukko is running from the disk image.\nInstall it to Applications, eject the disk image and move the downloaded file to the Trash?",
})

EN.update({
    "orb_open": "Open chat",
    "orb_type": "Type a question",
    "orb_top": "Top",
    "orb_bottom": "Bottom",
    "orb_center": "Re-center",
    "orb_quit": "Quit {name}",
    "orb_hint": "Type here or say \"Zukko\".",
    "orb_ready": "Ready! Say \"Zukko\" or click me.",
    "ui_to_orb": "Minimize",
})

EN.update({
    "up_title": "A new version is out!",
    "up_text": "Zukko {new} is ready (you have {old}).\nUpdate now?",
    "up_yes": "Update",
    "up_later": "Later",
    "up_skip": "Skip this version",
    "up_page": "Open download page",
    "up_manual": "Automatic update isn't available on this computer. Download it from the page.",
    "up_source": "You're running from source: use git pull to update.",
    "up_downloading": "Downloading: {p}%",
    "up_installing": "Installing... Zukko will reopen by itself.",
    "up_failed": "Update failed: {e}",
    "up_latest": "You have the latest version ({v}). All good!",
    "up_found": "Version {v} is available. Confirm in the window.",
    "up_offline": "I need internet to check for updates.",
    "up_whats_new": "What's new:",
})

EN.update({
    "ob_welcome_title": "Welcome!",
    "ob_welcome_text": "I'm Zukko, your voice assistant made for Uzbek first.\nLet's set everything up in a few steps.",
    "ob_lang": "Choose a language",
    "ob_start": "Get started",
    "ob_next": "Next",
    "ob_back": "Back",
    "ob_skip": "Later",
    "ob_finish": "Open Zukko",
    "ob_mic_title": "Microphone",
    "ob_mic_text": "I need microphone access to hear your commands.\nYour voice never leaves this computer.",
    "ob_mic_test": "Test microphone",
    "ob_mic_say": "Say something...",
    "ob_mic_ok": "Great! I can hear you.",
    "ob_mic_quiet": "Too quiet. Speak closer or check the permission.",
    "ob_mic_fail": "Couldn't open the microphone.",
    "ob_mic_help_mac": "Mac: System Settings → Privacy & Security → Microphone → turn on Zukko.",
    "ob_mic_help_win": "Windows: Settings → Privacy → Microphone → allow apps.",
    "ob_mic_help_linux": "Linux: check the input device in your sound settings.",
    "ob_mic_missing": "Microphone libraries are missing. Zukko will run in text mode.",
    "ob_model_title": "Learning to listen",
    "ob_model_text": "The speech model ({size}) is downloaded once.\nAfter that Zukko works offline.",
    "ob_model_dl": "Download",
    "ob_model_ready": "Model ready ✓",
    "ob_model_fail": "Download failed: {e}",
    "ob_model_manual": "Download in browser",
    "ob_model_check": "Done, check it",
    "ob_model_manual_hint": "Let it save to your Downloads folder, then press \"check\".",
    "ob_model_notfound": "No model found in Downloads yet. Make sure the download finished.",
    "ob_voice_title": "Voice",
    "ob_voice_text": "I read my answers out loud.",
    "ob_voice_test": "Play test voice",
    "ob_voice_line": "Hello! I'm Zukko. Nice to meet you!",
    "ob_voice_ok": "Did you hear me? Voice works.",
    "ob_voice_missing": "The voice program (espeak-ng) wasn't found.",
    "ob_voice_help_mac": "In Terminal: brew install espeak-ng",
    "ob_voice_help_win": "Install the .msi from github.com/espeak-ng/espeak-ng/releases",
    "ob_voice_help_linux": "In Terminal: sudo apt install espeak-ng",
    "ob_howto_title": "How to use",
    "ob_howto_text": "Say \"Zukko\" and I'll answer \"Yes?\".\nThen give a command. Or press Ctrl + Space, or just type.",
    "ob_howto_examples": ["What time is it?", "Open YouTube", "Set a timer for five minutes", "Find my essay file", "Tell me a joke"],
    "ob_done_title": "All set!",
    "ob_done_text": "Zukko is at your service.\nIf you like it, give it a ⭐ on GitHub!",
})

# --- v1.0 agent & task tools ---------------------------------------------------------------
UZ.update({
    "web_fail": "Internetga ulana olmadim. Ulanishni tekshiring.",
    "web_none": "Internetda bu bo'yicha hech narsa topilmadi.",
    "saved_file": "Saqlandi: {path}",
    "copied": "Nusxa olindi — endi istalgan joyga qo'yishingiz mumkin.",
    "clip_fail": "Nusxa ololmadim, bu kompyuterda clipboard ishlamayapti.",
    "remind_set": "Xo'p, soat {time} da eslataman: {text}",
    "remind_bad": "Vaqtni tushunmadim. Masalan: soat 17:30 da eslat.",
    "remind_now": "Eslatma: {text}",
    "calc_bad": "Bu ifodani hisoblay olmadim.",
    "agent_confirm": "Buning uchun quyidagini qilishim kerak: {what}. Davom etaymi? (ha / yo'q)",
    "agent_limit": "Vazifa juda katta chiqdi, qadamlar tugadi. Uni kichikroq qismlarga bo'lib bering.",
    "agent_step": "{n}-qadam: {what}",
    "ollama_title": "Kompyuterdagi AI (Ollama)",
    "ollama_desc": "Internetsiz, bepul, kalitsiz ishlaydi. Kamida 8 GB RAM tavsiya etiladi (model ~2 GB).",
    "ollama_setup": "Bir bosishda o'rnatish",
    "ollama_missing": "Ollama topilmadi. Yuklab olish sahifasini ochdim — o'rnatib, qayta bosing.",
    "ollama_starting": "Ollama ishga tushirilmoqda…",
    "ollama_pulling": "Model yuklanmoqda: {pct}%",
    "ollama_ready": "Tayyor! Endi Zukko kompyuterdagi AI bilan ishlaydi ({model}).",
    "ollama_failed": "Ollama bilan muammo: {e}",
})
EN.update({
    "web_fail": "I couldn't reach the internet. Check the connection.",
    "web_none": "Nothing came up on the web for that.",
    "saved_file": "Saved: {path}",
    "copied": "Copied — paste it anywhere.",
    "clip_fail": "I couldn't copy that; the clipboard isn't available here.",
    "remind_set": "OK, I'll remind you at {time}: {text}",
    "remind_bad": "I didn't get the time. Try: remind me at 17:30.",
    "remind_now": "Reminder: {text}",
    "calc_bad": "I couldn't calculate that expression.",
    "agent_confirm": "To do this I need to: {what}. Go ahead? (yes / no)",
    "agent_limit": "That task ran out of steps. Try splitting it into smaller parts.",
    "agent_step": "Step {n}: {what}",
    "ollama_title": "AI on this computer (Ollama)",
    "ollama_desc": "Offline, free, no key. 8 GB RAM recommended (the model is about 2 GB).",
    "ollama_setup": "Set up in one click",
    "ollama_missing": "Ollama isn't installed. I opened its download page — install it and click again.",
    "ollama_starting": "Starting Ollama…",
    "ollama_pulling": "Downloading model: {pct}%",
    "ollama_ready": "Ready! Zukko now uses the AI on your computer ({model}).",
    "ollama_failed": "Ollama problem: {e}",
})

# --- Zukko Vision ------------------------------------------------------------------------------
UZ.update({
    "orb_vision": "Ko'rish rejimi (kamera)",
    "vis_on": "Ko'rish rejimi yoqildi. Ikki barmoq ko'rsatsangiz tinglayman, kaft ko'rsatsangiz to'xtayman, bosh barmoq yuqoriga — ha. Ko'rsatkich barmoq sichqonchani yuritadi, chimdish bosadi.",
    "vis_off": "Ko'rish rejimi o'chirildi.",
    "vis_loading": "Ko'rish modellari yuklanmoqda…",
    "vis_unavailable": "Ko'rish rejimi bu versiyada ishlamaydi (kamera kutubxonasi yo'q). Windows 7 versiyasida yo'q.",
    "vis_no_camera": "Kamerani ochib bo'lmadi ({e}). Mac'da: Tizim sozlamalari → Maxfiylik → Kamera → Zukko'ni yoqing.",
    "vis_listen": "Tinglayapman…",
    "vis_stop": "To'xtatildi",
    "vis_click": "Bosildi",
    "vis_welcome": "Xush kelibsiz{user}!",
    "vis_hint": "✌ tinglash · ✋ to'xtatish · bosh barmoq yuqoriga = ha · ☝ sichqoncha · chimdish = bosish · Esc — chiqish",
})
EN.update({
    "orb_vision": "Vision mode (camera)",
    "vis_on": "Vision mode on. Show two fingers and I listen, an open palm and I stop, thumbs up means yes. Your index finger moves the mouse, a pinch clicks.",
    "vis_off": "Vision mode off.",
    "vis_loading": "Loading vision models…",
    "vis_unavailable": "Vision mode isn't available in this build (no camera library). It's not in the Windows 7 build.",
    "vis_no_camera": "Couldn't open the camera ({e}). On Mac: System Settings → Privacy → Camera → turn on Zukko.",
    "vis_listen": "Listening…",
    "vis_stop": "Stopped",
    "vis_click": "Click",
    "vis_welcome": "Welcome back{user}!",
    "vis_hint": "✌ listen · ✋ stop · thumbs up = yes · ☝ mouse · pinch = click · Esc — exit",
})

# --- 1.1 everyday commands ---------------------------------------------------------------------
UZ.update({
    "media_play": "Musiqa davom etmoqda.", "media_pause": "Musiqa to'xtatildi.", "media_next": "Keyingi qo'shiq.",
    "media_prev": "Oldingi qo'shiq.", "media_fail": "Musiqani boshqarib bo'lmadi (Mac'da Accessibility ruxsati kerak).",
    "bright_up": "Ekran yorqinroq qilindi.", "bright_down": "Ekran xiraroq qilindi.",
    "bright_fail": "Yorqinlikni o'zgartirib bo'lmadi.",
    "vol_set": "Ovoz {p} foizga qo'yildi.",
    "desktop_shown": "Ish stoli.", "window_closed": "Oyna yopildi.",
    "keys_fail": "Buni qila olmadim — Mac'da Sozlamalar → Tugmalar → Ruxsat berish (Accessibility) kerak.",
    "folder_created": "\"{name}\" papkasi {where} yaratildi.", "folder_name_missing": "Papka nomini ayting.",
    "fw_desktop": "ish stolida", "fw_documents": "hujjatlarda", "fw_downloads": "yuklamalarda",
    "fw_pictures": "rasmlarda", "fw_music": "musiqalarda", "fw_videos": "videolarda", "fw_home": "uy papkasida",
    "ip": "Mahalliy IP: {local}.", "ip_public": "Internetdagi IP: {ip}.",
    "rate": "Markaziy bank kursi: 1 {c} = {s} so'm ({date}).",
    "rate_convert": "{a} {c} = {s} so'm (Markaziy bank kursi, {date}).",
    "rate_fail": "Kursni ololmadim — internetni tekshiring.", "rate_unknown": "{c} kursini topmadim.",
    "prayer": "{city}, bugungi namoz vaqtlari: Bomdod {fajr}, Quyosh {sun}, Peshin {dhuhr}, Asr {asr}, Shom {maghrib}, Xufton {isha}.",
    "prayer_fail": "Namoz vaqtlarini ololmadim — internetni tekshiring.",
    "uptime": "Kompyuter {d} kun {h} soat {m} daqiqadan beri yoniq.",
    "uptime_h": "Kompyuter {h} soat {m} daqiqadan beri yoniq.",
    "top_apps": "Eng ko'p xotira ishlatayotganlar: {items}.",
    "disk": "Diskda {free} GB bo'sh joy bor ({total} GB dan).",
    "random": "{lo} dan {hi} gacha: {n}.",
    "password": "Yangi parol: {pw}", "password_copied": "Nusxa olindi.",
    "translating": "Google Tarjimonni ochdim.", "maps": "Xaritada ochyapman: {q}.",
    "brief_morning": "Xayrli tong{user}!", "brief_day": "Xayrli kun{user}!", "brief_evening": "Xayrli kech{user}!",
})
EN.update({
    "media_play": "Playing.", "media_pause": "Paused.", "media_next": "Next track.", "media_prev": "Previous track.",
    "media_fail": "I couldn't control the music (on Mac, Accessibility permission is needed).",
    "bright_up": "Brighter.", "bright_down": "Dimmer.", "bright_fail": "I couldn't change the brightness.",
    "vol_set": "Volume set to {p} percent.",
    "desktop_shown": "Here's the desktop.", "window_closed": "Window closed.",
    "keys_fail": "I couldn't do that — on Mac, grant Accessibility in Settings → Shortcuts.",
    "folder_created": "Created the \"{name}\" folder {where}.", "folder_name_missing": "Tell me the folder name.",
    "fw_desktop": "on the desktop", "fw_documents": "in Documents", "fw_downloads": "in Downloads",
    "fw_pictures": "in Pictures", "fw_music": "in Music", "fw_videos": "in Videos", "fw_home": "in your home folder",
    "ip": "Local IP: {local}.", "ip_public": "Public IP: {ip}.",
    "rate": "Central Bank rate: 1 {c} = {s} UZS ({date}).",
    "rate_convert": "{a} {c} = {s} UZS (Central Bank rate, {date}).",
    "rate_fail": "I couldn't get the rate — check the internet.", "rate_unknown": "I couldn't find a rate for {c}.",
    "prayer": "{city}, prayer times today: Fajr {fajr}, Sunrise {sun}, Dhuhr {dhuhr}, Asr {asr}, Maghrib {maghrib}, Isha {isha}.",
    "prayer_fail": "I couldn't get prayer times — check the internet.",
    "uptime": "The computer has been on for {d} days {h} hours {m} minutes.",
    "uptime_h": "The computer has been on for {h} hours {m} minutes.",
    "top_apps": "Using the most memory: {items}.",
    "disk": "{free} GB free of {total} GB.",
    "random": "Between {lo} and {hi}: {n}.",
    "password": "New password: {pw}", "password_copied": "Copied.",
    "translating": "Opened Google Translate.", "maps": "Opening the map: {q}.",
    "brief_morning": "Good morning{user}!", "brief_day": "Good afternoon{user}!", "brief_evening": "Good evening{user}!",
})

# --- 1.1 settings page --------------------------------------------------------------------------
UZ.update({
    "set_tab_vision": "Ko'rish", "set_tab_commands": "Buyruqlar",
    "set_g_basic": "Asosiy", "set_g_look": "Ko'rinish", "set_g_captions": "Subtitrlar", "set_g_app": "Dastur",
    "set_g_listen": "Tinglash", "set_g_speak": "Gapirish", "set_g_providers": "Ulanishlar",
    "set_g_local": "Kompyuterdagi AI", "set_g_gestures": "Ishoralar",
    "set_vis_desc": "Kamera orqali yuz va qo'llarni kuzatadi, ishoralar bilan boshqarasiz. Hammasi shu kompyuterda, hech narsa yozilmaydi.",
    "set_vis_start": "Ko'rish rejimini yoqish", "set_vis_stop": "Ko'rish rejimini o'chirish",
    "set_air_mouse": "Barmoq bilan sichqoncha", "set_air_mouse_hint": "Ko'rsatkich barmoq kursorni yuritadi, chimdish — bosish.",
    "vis_g_v": "Ikki barmoq — Zukko tinglaydi", "vis_g_palm": "Ochiq kaft — to'xtatish",
    "vis_g_up": "Bosh barmoq yuqoriga — ha", "vis_g_down": "Bosh barmoq pastga — yo'q",
    "vis_g_point": "Ko'rsatkich barmoq — sichqoncha", "vis_g_pinch": "Chimdish — bosish",
    "set_cmd_hint": "Zukko AI'siz tushunadigan buyruqlar. ▶ bosib sinab ko'ring yoki o'zingiz ayting.",
    "set_cmd_search": "Buyruq qidirish…",
})
EN.update({
    "set_tab_vision": "Vision", "set_tab_commands": "Commands",
    "set_g_basic": "Basics", "set_g_look": "Appearance", "set_g_captions": "Captions", "set_g_app": "App",
    "set_g_listen": "Listening", "set_g_speak": "Speaking", "set_g_providers": "Connections",
    "set_g_local": "AI on this computer", "set_g_gestures": "Gestures",
    "set_vis_desc": "Tracks your face and hands through the camera so you can control Zukko with gestures. Everything stays on this computer.",
    "set_vis_start": "Turn on vision mode", "set_vis_stop": "Turn off vision mode",
    "set_air_mouse": "Finger mouse", "set_air_mouse_hint": "Your index finger moves the cursor, a pinch clicks.",
    "vis_g_v": "Two fingers — Zukko listens", "vis_g_palm": "Open palm — stop",
    "vis_g_up": "Thumbs up — yes", "vis_g_down": "Thumbs down — no",
    "vis_g_point": "Index finger — mouse", "vis_g_pinch": "Pinch — click",
    "set_cmd_hint": "Commands Zukko understands without AI. Press ▶ to try one, or just say it.",
    "set_cmd_search": "Search commands…",
})

# --- 1.2 updates ---------------------------------------------------------------------------------
UZ.update({
    "up_ready_title": "Yangilanish tayyor",
    "up_ready_text": "Zukko {new} yuklab olindi va tekshirildi.\nBir bosishda o'rnatiladi, Zukko o'zi qayta ochiladi.",
    "up_restart": "Hozir yangilash",
    "up_retry": "Qayta urinish",
    "up_safe": "Fayl GitHub'dagi nazorat summasi (SHA-256) bilan tekshiriladi. Xato bo'lsa, eski versiya joyida qoladi.",
    "up_done": "Zukko {v} versiyasiga yangilandi. Nimalar yangi — Sozlamalar → Buyruqlar'da.",
    "inst_allow": "Yangilash uchun: Tizim sozlamalari → Maxfiylik → Ilovalarni boshqarish → Zukko'ni yoqing.",
})
EN.update({
    "up_ready_title": "Update ready",
    "up_ready_text": "Zukko {new} is downloaded and verified.\nOne click installs it and Zukko reopens by itself.",
    "up_restart": "Update now",
    "up_retry": "Try again",
    "up_safe": "The file is checked against its SHA-256 checksum from GitHub. If anything fails, your current version stays.",
    "up_done": "Zukko was updated to {v}.",
    "inst_allow": "To update: System Settings → Privacy & Security → App Management → turn on Zukko.",
})
UZ.update({
    "vis_need_access": "Bosish uchun ruxsat kerak: Tizim sozlamalari → Maxfiylik → Accessibility → Zukko",
    "vis_no_mouse": "Sichqonchani boshqarib bo'lmadi: {e}",
})
EN.update({
    "vis_need_access": "Clicking needs permission: System Settings → Privacy → Accessibility → Zukko",
    "vis_no_mouse": "Couldn't control the mouse: {e}",
})
UZ.update({
    "set_engine_own": "Mening ovozim",
    "set_g_own": "Mening ovozim",
    "own_desc": "Zukko sizning ovozingizda gapiradi (ElevenLabs orqali, internet kerak). ElevenLabs kalitini kiriting, pastdagi matnni 1 daqiqa o'qing — tamom. Ovoz yozuvi va javob matnlari ElevenLabs'ga yuboriladi; ovozni klonlash ElevenLabs'ning pullik tarifida ishlaydi.",
    "own_voice_id": "Voice ID",
    "own_read_this": "Yozib olishda shuni o'qing:",
    "own_record": "Ovozimni yozib olish (1 daqiqa)",
    "own_recording": "Yozilmoqda… {s} s",
    "own_uploading": "Ovozingiz tayyorlanmoqda…",
    "own_ready": "Ovozingiz tayyor! Saqlashni bosing.",
    "own_need_key": "Avval ElevenLabs kalitini kiriting.",
    "own_bad_key": "Kalit ishlamadi — tekshirib, qayta kiriting.",
    "own_failed": "Bo'lmadi: {e}",
})
EN.update({
    "set_engine_own": "My voice",
    "set_g_own": "My voice",
    "own_desc": "Zukko speaks in your voice (via ElevenLabs, needs internet). Paste an ElevenLabs key, read the text below for one minute — done. The recording and reply texts are sent to ElevenLabs; voice cloning needs a paid ElevenLabs plan.",
    "own_voice_id": "Voice ID",
    "own_read_this": "Read this while recording:",
    "own_record": "Record my voice (1 minute)",
    "own_recording": "Recording… {s} s",
    "own_uploading": "Preparing your voice…",
    "own_ready": "Your voice is ready! Press Save.",
    "own_need_key": "Paste your ElevenLabs key first.",
    "own_bad_key": "That key didn't work — check it and try again.",
    "own_failed": "Didn't work: {e}",
})
UZ.update({
    "set_wake_word": "\"Zukko\" desam tinglay boshlasin (Siri kabi)",
    "set_wake_word_hint": "Har qanday rejimda ishlaydi. Faqat shu so'z kompyuterda tekshiriladi, boshqa gaplar yozib olinmaydi.",
    "set_chime": "Tinglay boshlaganda ovozli signal",
    "set_g_understand": "Tushunish",
    "set_bilingual": "Inglizcha gaplarni ham tushunish",
    "set_bilingual_hint": "Ikkinchi kichik model (~40 MB) fonda o'zi yuklanadi; inglizcha aytilgan buyruqlar inglizcha tushuniladi.",
    "set_stt_cloud": "Aniq tanish (ElevenLabs Scribe, internet)",
    "set_stt_cloud_hint": "\"Zukko\"dan keyingi gap internetda qayta tekshiriladi — o'zbek-ingliz aralash gaplar va nomlar (Jarvis, iPhone) ancha to'g'ri tushuniladi. \"Mening ovozim\"dagi ElevenLabs kaliti ishlatiladi; ishlamasa oflayn tanishga qaytadi.",
})
EN.update({
    "set_wake_word": "Start listening when I say \"Zukko\" (like Siri)",
    "set_wake_word_hint": "Works in every mode. Only this word is checked on your computer; nothing else is recorded.",
    "set_chime": "Play a sound when it starts listening",
    "set_g_understand": "Understanding",
    "set_bilingual": "Also understand English",
    "set_bilingual_hint": "A second small model (~40 MB) downloads in the background; English commands are understood in English.",
    "set_stt_cloud": "Accurate recognition (ElevenLabs Scribe, online)",
    "set_stt_cloud_hint": "The phrase after \"Zukko\" is re-checked online — mixed Uzbek/English and names (Jarvis, iPhone) come out far more accurate. Uses the ElevenLabs key from \"My voice\"; falls back to offline if it fails.",
})

# --- 1.4 apps, YouTube, downloads -------------------------------------------------------------
UZ.update({
    "yt_playing": "YouTube'da qo'yyapman: {q}.",
    "dl_refuse": "Qo'shiqlarni YouTube'dan yuklab olish YouTube qoidalariga zid va mualliflik huquqini buzadi, shuning uchun buni qilmayman. Lekin \"{q}\"ni hozir YouTube'da qo'yib beraman — qo'yaymi? (ha / yo'q)",
    "dl_refuse_empty": "Qaysi qo'shiqni eshitmoqchisiz? Masalan: \"Yulduz Usmonova qo'shig'ini qo'y\".",
    "app_failed": "{name} ochilmadi.",
    "done": "Bajarildi.",
})
EN.update({
    "yt_playing": "Playing on YouTube: {q}.",
    "dl_refuse": "Downloading songs from YouTube breaks YouTube's rules and copyright, so I won't do that. But I can play \"{q}\" on YouTube right now — shall I? (yes / no)",
    "dl_refuse_empty": "Which song do you want to hear? For example: \"play Coldplay on YouTube\".",
    "app_failed": "Couldn't open {name}.",
    "done": "Done.",
})
UZ.update({
    "set_g_owner": "Faqat mening ovozim",
    "set_owner_only": "Faqat mening ovozimni eshitsin",
    "set_owner_hint": "Boshqa odamlar, televizor yoki videodagi gaplar e'tiborsiz qoldiriladi. Ovoz izi shu kompyuterda saqlanadi, hech qayerga yuborilmaydi.",
    "set_owner_level": "Qat'iylik",
    "set_owner_soft": "Yumshoq", "set_owner_normal": "O'rtacha", "set_owner_strict": "Qattiq",
    "owner_enroll": "Ovozimni tanit (5 ta gap)",
    "owner_enrolled": "Ovozingiz tanildi. Saqlashni bosing.",
    "owner_dl": "Ovoz tanish modeli yuklanmoqda: {p}%",
    "owner_rec": "Ovoz chiqarib o'qing… {s}",
    "owner_no_voice": "ovoz eshitilmadi",
    "owner_ignored": "Boshqa ovoz — e'tiborsiz qoldirildi (o'xshashlik {p}%)",
})
EN.update({
    "set_g_owner": "Only my voice",
    "set_owner_only": "Only listen to my voice",
    "set_owner_hint": "Other people, the TV or a video are ignored. The voice print stays on this computer and is never sent anywhere.",
    "set_owner_level": "Strictness",
    "set_owner_soft": "Soft", "set_owner_normal": "Normal", "set_owner_strict": "Strict",
    "owner_enroll": "Learn my voice (5 phrases)",
    "owner_enrolled": "Your voice is learned. Press Save.",
    "owner_dl": "Downloading the voice model: {p}%",
    "owner_rec": "Read it aloud… {s}",
    "owner_no_voice": "no voice heard",
    "owner_ignored": "Another voice — ignored (similarity {p}%)",
})
UZ.update({
    "vis_double": "Ikki marta bosildi", "vis_drag": "Ushlab olindi", "vis_drop": "Qo'yib yuborildi",
    "vis_right": "O'ng tugma", "vis_vol_up": "Ovoz +", "vis_vol_down": "Ovoz −", "vis_playpause": "Pauza / davom",
    "vis_g_three": "Uch barmoq + yuqoriga/pastga — aylantirish (scroll)",
    "vis_g_drag": "Chimdib ushlab turish — sudrab olib borish",
    "vis_g_right": "Bosh barmoq + o'rta barmoq — o'ng tugma",
    "vis_g_swipe": "Kaftni chapga/o'ngga tez surish — oldingi/keyingi (slayd, rasm)",
    "vis_g_fist": "Musht — musiqani pauza/davom",
    "set_air_speed": "Sichqoncha tezligi",
})
EN.update({
    "vis_double": "Double click", "vis_drag": "Grabbed", "vis_drop": "Dropped",
    "vis_right": "Right click", "vis_vol_up": "Volume +", "vis_vol_down": "Volume −", "vis_playpause": "Play / pause",
    "vis_g_three": "Three fingers + move up/down — scroll",
    "vis_g_drag": "Pinch and hold — drag",
    "vis_g_right": "Thumb + middle finger — right click",
    "vis_g_swipe": "Swipe your palm left/right — previous/next (slides, photos)",
    "vis_g_fist": "Fist — play/pause music",
    "set_air_speed": "Mouse speed",
})
UZ["vis_g_up"] = "Bosh barmoq yuqoriga — ha (savol bo'lmasa: ovoz +)"
UZ["vis_g_down"] = "Bosh barmoq pastga — yo'q (savol bo'lmasa: ovoz −)"
UZ["vis_g_point"] = "Ko'rsatkich barmoq — sichqoncha (kursor barmoq bo'g'imiga ergashadi)"
UZ["vis_g_pinch"] = "Chimdish — bosish, ikki marta chimdish — ikki marta bosish"
EN["vis_g_up"] = "Thumbs up — yes (no question: volume +)"
EN["vis_g_down"] = "Thumbs down — no (no question: volume −)"
EN["vis_g_point"] = "Index finger — mouse (the cursor follows your knuckle)"
EN["vis_g_pinch"] = "Pinch — click, two pinches — double click"
UZ["vis_hint"] = "✌ tinglash · ✋ to'xtatish · ☝ sichqoncha · chimdish = bosish · ushlab turish = sudrash · 3 barmoq = scroll · Esc — chiqish"
EN["vis_hint"] = "✌ listen · ✋ stop · ☝ mouse · pinch = click · hold = drag · 3 fingers = scroll · Esc — exit"
UZ.update({
    "set_check_updates": "Yangilanishni tekshirish",
    "up_checking": "Tekshirilmoqda…",
    "vis_g_point": "Ko'rsatkich barmoq — sichqoncha: kursor turgan joyidan boshlaydi, qo'lni tushirsangiz to'xtaydi",
    "vis_g_three": "Ikki/uch barmoqni bir marta yuqoriga silkish — bitta scroll (bitta Shorts)",
    "vis_g_swipe": "Ikki barmoqni chapga/o'ngga silkish — bitta surish (Telegram'da javob)",
})
EN.update({
    "set_check_updates": "Check for updates",
    "up_checking": "Checking…",
    "vis_g_point": "Index finger — mouse: starts from where the cursor is, lower your hand to stop",
    "vis_g_three": "Flick two/three fingers up once — one scroll step (one Short)",
    "vis_g_swipe": "Flick two fingers left/right — one swipe (Telegram reply)",
})
UZ["vis_hint"] = "☝ sichqoncha · chimdish = bosish · ✌ silkish = scroll/surish · ✌ ushlab turish = tinglash · ✋ to'xtatish · Esc — chiqish"
EN["vis_hint"] = "☝ mouse · pinch = click · ✌ flick = scroll/swipe · ✌ hold still = listen · ✋ stop · Esc — exit"

# --- 2.0 Atticus-style power features --------------------------------------------------------
UZ.update({
    "pos_left": "chapda", "pos_right": "o'ngda", "pos_top": "tepada", "pos_bottom": "pastda", "pos_full": "to'liq ekranda",
    "pos_center": "o'rtada", "pos_topleft": "chap tepada", "pos_topright": "o'ng tepada", "pos_bottomleft": "chap pastda",
    "pos_bottomright": "o'ng pastda", "pos_leftthird": "chap uchdan birda", "pos_middlethird": "o'rtada", "pos_rightthird": "o'ng uchdan birda",
    "arranged": "Joylashtirdim: {what}.",
    "arrange_fail": "Oynalarni joylashtira olmadim ({apps}). Mac'da Accessibility ruxsati kerak.",
    "arrange_some_fail": "Bular bo'lmadi: {apps}.",
    "app_closed": "{name} yopildi.", "app_not_running": "{name} ochiq emas edi.",
    "shortcut_saved": "Saqladim. Endi \"{trigger}\" desangiz: {action}.",
    "shortcut_removed": "\"{trigger}\" buyrug'ini o'chirdim.",
    "routine_saved": "Rejalashtirdim: {what}.",
    "routines_none": "Rejalashtirilgan ishlar yo'q. Masalan: \"har kuni soat 8 da ob-havoni ayt\".",
    "routines_list": "Rejalashtirilgan: {items}.",
    "routines_cleared": "{n} ta rejalashtirilgan ish o'chirildi.",
    "rt_daily": "har kuni {at} da — {ask}", "rt_weekdays": "ish kunlari {at} da — {ask}", "rt_every": "har {m} daqiqada — {ask}",
    "content_found": "{n} ta fayl topdim: {names}. Birinchisini ochdim.",
    "content_none": "\"{q}\" bo'yicha fayl topilmadi (Hujjatlar, Ish stoli, Yuklamalar).",
    "pdf_no_images": "Rasmlar topilmadi. Finder'da rasmlarni belgilab, qayta ayting.",
    "pdf_photos_name": "Rasmlar", "pdf_merged_name": "Birlashtirilgan",
    "pdf_made": "{n} ta rasmdan PDF tayyor: {path}",
    "pdf_need_two": "Birlashtirish uchun kamida 2 ta PDF kerak — Finder'da belgilang.",
    "pdf_merged": "{n} ta PDF birlashtirildi: {path}",
    "dictate_hint": "Gapiring — so'zlaringiz kursor turgan joyga yoziladi. Istalgan dasturda: {key}.",
    "dictate_listening": "Diktovka: gapiring…",
    "dictate_done": "Yozildi ✓",
    "dictate_failed": "Yozib bo'lmadi — matn chatda.",
    "dictate_no_mic": "Mikrofon ishlamayapti.",
    "region_hint": "Sichqoncha bilan belgilang yoki aylantiring · Esc — bekor",
    "region_ask": "Belgilangan joy haqida so'rang (ayting yoki yozing)…",
    "orb_region": "Ekrandan belgilab so'rash", "orb_dictate": "Diktovka (istalgan joyga yozish)",
    "set_hk_dictate": "Diktovka", "set_hk_screen": "Ekrandan belgilash",
    "feedback_opened": "GitHub'da xabar oynasini ochdim — tekshirib, o'zingiz yuborasiz.",
})
EN.update({
    "pos_left": "on the left", "pos_right": "on the right", "pos_top": "on top", "pos_bottom": "at the bottom", "pos_full": "full screen",
    "pos_center": "in the middle", "pos_topleft": "top left", "pos_topright": "top right", "pos_bottomleft": "bottom left",
    "pos_bottomright": "bottom right", "pos_leftthird": "left third", "pos_middlethird": "middle third", "pos_rightthird": "right third",
    "arranged": "Arranged: {what}.",
    "arrange_fail": "I couldn't arrange the windows ({apps}). On Mac, Accessibility permission is needed.",
    "arrange_some_fail": "These didn't work: {apps}.",
    "app_closed": "Closed {name}.", "app_not_running": "{name} wasn't open.",
    "shortcut_saved": "Saved. Now when you say \"{trigger}\": {action}.",
    "shortcut_removed": "Removed the \"{trigger}\" shortcut.",
    "routine_saved": "Scheduled: {what}.",
    "routines_none": "No routines yet. Try: \"every weekday at 8 tell me the weather\".",
    "routines_list": "Scheduled: {items}.",
    "routines_cleared": "Removed {n} routines.",
    "rt_daily": "every day at {at} — {ask}", "rt_weekdays": "weekdays at {at} — {ask}", "rt_every": "every {m} min — {ask}",
    "content_found": "Found {n} files: {names}. Opened the first.",
    "content_none": "No files about \"{q}\" (Documents, Desktop, Downloads).",
    "pdf_no_images": "No photos found. Select them in Finder and ask again.",
    "pdf_photos_name": "Photos", "pdf_merged_name": "Merged",
    "pdf_made": "PDF of {n} photos is ready: {path}",
    "pdf_need_two": "I need at least 2 PDFs — select them in Finder.",
    "pdf_merged": "Merged {n} PDFs: {path}",
    "dictate_hint": "Speak — your words land where the cursor is. In any app: {key}.",
    "dictate_listening": "Dictation: speak…",
    "dictate_done": "Typed ✓",
    "dictate_failed": "Couldn't type it — the text is in the chat.",
    "dictate_no_mic": "The microphone isn't working.",
    "region_hint": "Drag or circle with the mouse · Esc — cancel",
    "region_ask": "Ask about the marked spot (say it or type it)…",
    "orb_region": "Circle on screen and ask", "orb_dictate": "Dictate (type anywhere)",
    "set_hk_dictate": "Dictation", "set_hk_screen": "Circle on screen",
    "feedback_opened": "Opened a GitHub issue draft — review it and submit it yourself.",
})
UZ.update({
    "set_tab_automation": "Avtomatlashtirish",
    "set_auto_hint": "Zukko o'rgangan va siz yaratgan buyruqlar. × bilan o'chiring, so'ng Saqlashni bosing.",
    "set_g_shortcuts": "Mening buyruqlarim", "set_g_routines": "Rejalashtirilgan", "set_g_learned": "O'rgangan (AI'siz takrorlaydi)",
    "set_shortcuts_empty": "Hali yo'q. Ayting: \"Fokus rejimi desam, Telegramni yop va eslatmalarni och\".",
    "set_routines_empty": "Hali yo'q. Ayting: \"Har kuni soat 8 da ob-havoni ayt\".",
    "set_learned_empty": "AI bir marta hal qilgan vazifa shu yerga tushadi — keyingi safar darhol, AI'siz bajariladi.",
})
EN.update({
    "set_tab_automation": "Automation",
    "set_auto_hint": "Commands Zukko learned and ones you made. Remove with ×, then press Save.",
    "set_g_shortcuts": "My shortcuts", "set_g_routines": "Routines", "set_g_learned": "Learned (replayed without AI)",
    "set_shortcuts_empty": "None yet. Say: \"When I say focus mode, quit Slack and open Notes\".",
    "set_routines_empty": "None yet. Say: \"Every weekday at 8 tell me the weather\".",
    "set_learned_empty": "A task the AI solved once lands here — next time it runs instantly, without AI.",
})
UZ.update({
    "st_understanding": "Tushunyapman…",
    "set_stt_engine": "Nutqni tanish",
    "set_stt_auto": "Aniq (offline, o'zbekcha Whisper)", "set_stt_fast": "Tez (yengil, Vosk)",
    "set_stt_hint": "Aniq rejimda \"Zukko\"dan keyingi gap o'zbek tiliga o'rgatilgan Whisper modeli bilan qayta o'qiladi — o'zbekcha, inglizcha va ruscha so'zlar aralash bo'lsa ham. Internet kerak emas, bir marta ~210 MB yuklanadi; xotira faqat gapirganingizda ishlatiladi.",
    "stt_download": "Aniq tanishni yuklab olish (~210 MB)",
    "stt_downloading": "Yuklanmoqda: {p}%",
    "stt_ready": "Aniq o'zbekcha tanish tayyor",
    "stt_not_in_build": "Bu versiyada (Windows 7) aniq tanish yo'q — Vosk ishlatiladi.",
})
EN.update({
    "st_understanding": "Understanding…",
    "set_stt_engine": "Speech recognition",
    "set_stt_auto": "Accurate (offline Uzbek Whisper)", "set_stt_fast": "Fast (light, Vosk)",
    "set_stt_hint": "In accurate mode the phrase after \"Zukko\" is re-read by a Whisper model trained on Uzbek — mixed Uzbek, English and Russian too. No internet; ~210 MB downloaded once; memory is used only while you talk.",
    "stt_download": "Download accurate recognition (~210 MB)",
    "stt_downloading": "Downloading: {p}%",
    "stt_ready": "Accurate Uzbek recognition is ready",
    "stt_not_in_build": "Not available in this build (Windows 7) — Vosk is used.",
})
UZ.update({"point_here": "Mana shu yerda: {what}.", "point_none": "\"{what}\"ni ekranda topa olmadim."})
EN.update({"point_here": "Right here: {what}.", "point_none": "I couldn't find \"{what}\" on the screen."})
UZ.update({
    "set_city_hint": "Ob-havo va namoz vaqtlari shu shahar bo'yicha.",
    "set_hud_hint": "Ish stoli burchaklarida JARVIS uslubidagi soat va tizim ma'lumotlari.",
    "set_captions_hint": "Aytganlaringiz Zukko logosi tagida katta harflarda ko'rinadi.",
    "set_g_updates": "Yangilanishlar",
    "set_updates": "Zukko'ni avtomatik yangilash",
    "set_updates_hint": "Har bir yangi versiyani fonda yuklab oladi va tekshiradi, keyin bir bosishda o'rnatadi. O'chiq bo'lsa, yuklashdan oldin so'raydi.",
    "set_version": "Versiya {v}",
    "set_version_hint": "Zukko yangi versiyani har 6 soatda tekshiradi.",
    "set_check_now": "Hozir tekshirish",
    "set_g_help": "Yordam",
    "help_bug": "Xato topdim", "help_bug_hint": "Nima noto'g'ri ishlaganini dasturchilarga yozing.",
    "help_report": "Xabar berish…",
    "help_idea": "Taklif bildirish", "help_idea_hint": "GitHub'da g'oyangizni yozing — Zukko formani o'zi ochadi.",
    "help_suggest": "Taklif…",
})
EN.update({
    "set_city_hint": "Weather and prayer times use this city.",
    "set_hud_hint": "JARVIS-style clock and system info in the desktop corners.",
    "set_captions_hint": "What you say shows in big letters under the Zukko logo.",
    "set_g_updates": "Updates",
    "set_updates": "Update Zukko automatically",
    "set_updates_hint": "Downloads and verifies each new version in the background, then installs it with one click. When off, Zukko asks before downloading.",
    "set_version": "Version {v}",
    "set_version_hint": "Zukko looks for a new version every 6 hours.",
    "set_check_now": "Check Now",
    "set_g_help": "Help",
    "help_bug": "I found a bug", "help_bug_hint": "Tell the developers what went wrong.",
    "help_report": "Report…",
    "help_idea": "Request a feature", "help_idea_hint": "Suggest an idea on GitHub. Zukko opens the form for you.",
    "help_suggest": "Suggest…",
})
UZ.update({"set_g_permissions": "Ruxsatlar"})
EN.update({"set_g_permissions": "Permissions"})
UZ.update({
    "up_win_title": "Zukko yangilanishi", "up_updating_title": "Zukko yangilanmoqda",
    "up_head": "Zukko {v} chiqdi", "up_downloading_head": "Yangilanish yuklanmoqda…",
    "up_installing_head": "O'rnatilmoqda…", "up_failed_head": "Yangilab bo'lmadi",
    "up_mb": "{done} MB / {total} MB", "up_cancel": "Bekor qilish",
})
EN.update({
    "up_win_title": "Zukko update", "up_updating_title": "Updating Zukko",
    "up_head": "Zukko {v} is out", "up_downloading_head": "Downloading update…",
    "up_installing_head": "Installing…", "up_failed_head": "Update didn't finish",
    "up_mb": "{done} MB of {total} MB", "up_cancel": "Cancel",
})
UZ.update({"set_glass": "Liquid Glass (shaffof oyna)",
           "set_glass_hint": "Oyna, yon panel va orb orqasidagi ish stoli xira shisha ortidan ko'rinadi (macOS 26 da haqiqiy Liquid Glass). Qayta ochilganda kuchga kiradi."})
EN.update({"set_glass": "Liquid Glass (see-through window)",
           "set_glass_hint": "The desktop shows through the window, sidebar and orb like frosted glass (real Liquid Glass on macOS 26). Applies after restart."})
UZ.update({
    "ctx_nothing": "Hozircha ro'yxat yo'q. Avval qidiring yoki papkani so'rang, masalan: \"Yuklamalarda nima bor?\"",
    "yt_playing_title": "Qo'yyapman: {q}.",
    "yt_results": "YouTube'da \"{q}\": {items}. \"Birinchisini och\" yoki \"ikkinchisini qo'y\" deng.",
    "web_results": "\"{q}\" bo'yicha: {items}. \"Birinchisini och\" deng.",
    "web_opened": "Ochyapman: {what}.",
})
EN.update({
    "ctx_nothing": "There's no list yet. Search for something or ask \"what's in Downloads?\" first.",
    "yt_playing_title": "Playing: {q}.",
    "yt_results": "On YouTube for \"{q}\": {items}. Say \"open the first one\" or \"play the second\".",
    "web_results": "For \"{q}\": {items}. Say \"open the first one\".",
    "web_opened": "Opening: {what}.",
})
UZ.update({"did_you_mean": "Tushunmadim. \"{p}\" demoqchimisiz? (ha / yo'q)", "nothing_to_repeat": "Hali hech narsa demadim."})
EN.update({"did_you_mean": "I didn't get that. Did you mean \"{p}\"? (yes / no)", "nothing_to_repeat": "I haven't said anything yet."})
