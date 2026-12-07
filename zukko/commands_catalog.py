"""Every command Zukko understands without AI, grouped for the Settings → Commands page.

(category, uz example, en example, uz description, en description, safe_to_try)
"""

CATALOG = [
    ("basic", "Soat necha?", "What time is it?", "Vaqt", "Time", True),
    ("basic", "Bugun nechanchi sana?", "What's the date?", "Sana", "Date", True),
    ("basic", "Xayrli tong", "Good morning", "Kunlik xulosa: sana, ob-havo, batareya", "Briefing: date, weather, battery", True),
    ("basic", "Samarqandda ob-havo qanday?", "Weather in London", "Ob-havo", "Weather", True),
    ("basic", "Besh daqiqaga taymer qo'y", "Set a timer for 5 minutes", "Taymer", "Timer", False),
    ("basic", "Soat 17:30 da suv ichishni eslat", "Remind me at 17:30 to drink water", "Vaqtli eslatma", "Reminder at a time", False),
    ("basic", "Non olishni eslab qol", "Remember to buy bread", "Eslatma yozish", "Save a note", False),
    ("basic", "Eslatmalarimni o'qi", "Read my notes", "Eslatmalarni o'qish", "Read notes", True),

    ("money", "Dollar kursi qancha?", "What is the dollar rate?", "Markaziy bank kursi", "Central Bank rate", True),
    ("money", "100 dollar necha so'm?", "Convert 100 euro", "Valyuta hisoblash", "Convert currency", True),
    ("money", "Namoz vaqtlari", "Prayer times", "Bugungi namoz vaqtlari (shahringiz)", "Today's prayer times", True),
    ("money", "Hisobla (12.5*4)^2/3", "Calculate sqrt(81)+2", "Murakkab hisob", "Math expression", True),
    ("money", "Besh karra uch necha?", "What is 5 times 3?", "Oddiy hisob", "Simple math", True),

    ("apps", "YouTube'ni och", "Open YouTube", "Sayt ochish", "Open a website", False),
    ("apps", "Telegramni och", "Open Telegram", "Dastur ochish", "Open an app", False),
    ("apps", "Spotify'ni och", "Open Spotify", "Istalgan o'rnatilgan dastur", "Any installed app", False),
    ("apps", "Navoiy haqida qidir", "Search for Navoi", "Google'da qidirish", "Google search", False),
    ("apps", "Vikipediyada Amir Temur", "Wikipedia Amir Timur", "Vikipediya", "Wikipedia", False),
    ("apps", "Xaritada Chorsu bozori", "On the map Registan", "Xarita", "Maps", False),
    ("apps", "Tarjima qil: kitob o'qiyman", "Translate: good night", "Google Tarjimon", "Google Translate", False),
    ("apps", "YouTube'da Yulduz Usmonova qo'y", "Play Coldplay on YouTube", "YouTube'da qo'shiq", "Play on YouTube", False),

    ("media", "Musiqani to'xtat", "Pause the music", "Pauza", "Pause", False),
    ("media", "Keyingi qo'shiq", "Next song", "Keyingi trek", "Next track", False),
    ("media", "Ovozni ko'tar", "Volume up", "Ovoz +", "Volume up", False),
    ("media", "Ovozni 40 foizga qo'y", "Set volume to 40 percent", "Aniq ovoz", "Exact volume", False),
    ("media", "Ekranni yorqinroq qil", "Brightness up", "Yorqinlik", "Brightness", False),

    ("files", "Yuklamalarda nima bor?", "What's in Downloads?", "Papka ichi", "List a folder", True),
    ("files", "Yuklamalardagi eng katta 3 ta fayl", "Largest 3 files in Downloads", "Katta fayllar", "Largest files", True),
    ("files", "Referat faylini top", "Find my essay file", "Faylni topib ochish", "Find and open a file", False),
    ("files", "Referat faylini o'qib ber", "Read my essay file", "Hujjatni o'qib, xulosa", "Read & summarise", True),
    ("files", "Ish stolida Loyiha nomli papka yarat", "Create a folder called Photos", "Yangi papka", "New folder", False),
    ("files", "Hujjatlarni och", "Open Documents", "Papkani ochish", "Open a folder", False),
    ("files", "Oxirgi fayllar", "Recent files", "Oxirgi o'zgargan fayllar", "Recent files", True),

    ("pc", "Tizim holati", "System status", "Protsessor, xotira, disk", "CPU, memory, disk", True),
    ("pc", "Batareya necha foiz?", "Battery level", "Batareya", "Battery", True),
    ("pc", "Diskda qancha bo'sh joy bor?", "How much free disk space?", "Bo'sh joy", "Free space", True),
    ("pc", "Qaysi dastur ko'p xotira yeyapti?", "What's using the most memory?", "Og'ir dasturlar", "Top apps", True),
    ("pc", "Kompyuter qachondan beri ishlayapti?", "Uptime", "Yoqilganiga qancha bo'ldi", "Uptime", True),
    ("pc", "IP manzilim", "My IP address", "IP manzil", "IP address", True),
    ("pc", "Ish stolini ko'rsat", "Show desktop", "Hamma oynani yig'ish", "Show desktop", False),
    ("pc", "Skrinshot ol", "Take a screenshot", "Ekran rasmi", "Screenshot", False),
    ("pc", "Kompyuterni qulfla", "Lock the computer", "Qulflash", "Lock", False),
    ("pc", "Ekranda nima bor?", "What's on my screen?", "Ekranni AI bilan tushuntirish", "Explain the screen (AI)", False),

    ("fun", "Latifa ayt", "Tell me a joke", "Latifa", "Joke", True),
    ("fun", "Tanga tashla", "Flip a coin", "Tanga", "Coin", True),
    ("fun", "1 dan 50 gacha tasodifiy son", "Random number 1 to 50", "Tasodifiy son", "Random number", True),
    ("fun", "Parol yarat", "Generate a password", "Kuchli parol (nusxa olinadi)", "Strong password (copied)", False),

    ("auto", "Spotify chapda, Chrome o'ngda", "Spotify on the left, Chrome on the right", "Oynalarni joylashtirish", "Arrange windows", False),
    ("auto", "Telegramni to'liq ekran qil", "Make Terminal full screen", "To'liq ekran", "Full screen", False),
    ("auto", "Slackni yop", "Quit Slack", "Dasturni yopish", "Quit an app", False),
    ("auto", "Fokus rejimi desam, Telegramni yop va eslatmalarni och", "When I say focus mode, quit Slack and open Notes",
     "O'z buyrug'ingizni yaratish", "Make your own shortcut", False),
    ("auto", "Har kuni soat 8 da ob-havoni ayt", "Every weekday at 8 tell me the weather", "Rejalashtirish", "Routines", False),
    ("auto", "Har 45 daqiqada suv ichishni eslat", "Every 30 minutes remind me to stretch", "Takroriy eslatma", "Repeating reminder", False),
    ("auto", "Rejalashtirilgan ishlarni ko'rsat", "Show my routines", "Rejalar ro'yxati", "List routines", True),
    ("files", "Tokio safari haqidagi eslatmalarni top", "Find my notes about the Tokyo trip", "Ichidagi matn bo'yicha qidirish", "Search inside files", True),
    ("files", "Rasmlarni bitta PDF qil", "Turn these photos into one PDF", "Rasmlar → PDF", "Photos → PDF", False),
    ("files", "PDF'larni birlashtir", "Merge these PDFs", "PDF birlashtirish", "Merge PDFs", False),
    ("smart", "Diktovka", "Dictate", "Gapiring — kursor turgan joyga yoziladi", "Speak — it types where the cursor is", False),
    ("smart", "Xato haqida xabar berish", "Report a bug", "GitHub'da xabar", "GitHub issue draft", False),
    ("smart", "Ismim Behruz", "My name is Alex", "Ismingizni eslab qoladi", "Remembers your name", False),
    ("smart", "Men haqimda nima bilasan?", "What do you know about me?", "Xotira", "Memory", True),
    ("smart", "Internetdan Toshkent aholisi haqida ma'lumot top", "Research best laptops 2026", "Internetdan izlab, o'qib javob (AI)", "Web research (AI)", False),
    ("smart", "Claude'dan so'ra: referat rejasini yoz", "Ask ChatGPT: write a poem", "Vazifani AI'ga berish", "Delegate to an AI", False),
    ("smart", "Ko'rish rejimini yoq", "Vision mode on", "Kamera + qo'l ishoralari", "Camera + hand gestures", False),
    ("smart", "To'xta", "Stop", "Hammasini to'xtatish", "Stop everything", True),
    ("smart", "Sozlamalarni och", "Open settings", "Sozlamalar", "Settings", False),
]

CATEGORIES = {
    "basic": ("Kundalik", "Everyday"), "money": ("Pul va hisob", "Money & math"),
    "apps": ("Dasturlar va internet", "Apps & web"), "media": ("Musiqa, ovoz, ekran", "Media & screen"),
    "files": ("Fayllar", "Files"), "pc": ("Kompyuter", "Computer"), "fun": ("Ko'ngilochar", "Fun"),
    "smart": ("Aqlli", "Smart"), "auto": ("Avtomatlashtirish", "Automation"),
}
