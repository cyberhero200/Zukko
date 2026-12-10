<p align="center">
  <img src="branding/banner.png" alt="Zukko — o'zbek tilida gapiradigan kompyuter yordamchisi" width="100%">
</p>

<p align="center">
  <a href="https://github.com/cyberhero200/zukko/releases/latest"><img src="https://img.shields.io/github/v/release/cyberhero200/zukko?label=yuklab%20olish&color=0099B5" alt="Release"></a>
  <a href="https://github.com/cyberhero200/zukko/releases"><img src="https://img.shields.io/github/downloads/cyberhero200/zukko/total?color=1EB53A&label=yuklashlar" alt="Downloads"></a>
  <a href="https://github.com/cyberhero200/zukko/stargazers"><img src="https://img.shields.io/github/stars/cyberhero200/zukko?style=flat&color=F2B632" alt="Stars"></a>
  <img src="https://img.shields.io/badge/platforma-Windows%20%7C%20macOS%20%7C%20Linux-10284A" alt="Platforms">
  <img src="https://img.shields.io/badge/internet-kerak%20emas-3FE0D0" alt="Offline">
  <a href="LICENSE"><img src="https://img.shields.io/badge/litsenziya-MIT-blue" alt="MIT"></a>
</p>

<h3 align="center">Siri o'zbekcha bilmaydi. Zukko biladi. 🇺🇿</h3>

<p align="center">
  <b>Zukko</b> (<i>o'zbekcha: "aqlli, ziyrak"</i>) — o'zbek tilida tushunadigan va gapiradigan kompyuter yordamchisi.<br>
  <b>Internetsiz</b> ishlaydi, <b>eski kompyuterlarda</b> ham uchadi, butunlay <b>bepul</b> va <b>ochiq kodli</b>.
</p>

<p align="center">
  <a href="#-yuklab-olish">Yuklab olish</a> ·
  <a href="#-nimalar-qila-oladi">Imkoniyatlar</a> ·
  <a href="#-dasturchilar-uchun">Dasturchilar uchun</a> ·
  <a href="#-hissa-qoshish">Hissa qo'shish</a> ·
  <a href="#english">English</a>
</p>

---

```text
Siz:    Zukko!
Zukko:  Labbay?
Siz:    YouTube'da Sherali Jo'rayev qo'shiqlarini qo'y
Zukko:  YouTube'da qidiryapman: Sherali Jo'rayev qo'shiqlari.
Siz:    Besh daqiqaga taymer qo'y
Zukko:  Taymer qo'yildi: besh daqiqa.
Siz:    Latifa ayt
Zukko:  Afandi kalkulyator sotib olibdi...
```

## ✨ Nega Zukko?

|  | Siri / Alexa / Google | **Zukko** |
|---|:---:|:---:|
| O'zbek tilini tushunadi | ❌ | ✅ |
| Internetsiz ishlaydi | ❌ | ✅ |
| Ovozingiz kompyuterdan chiqmaydi | ❌ | ✅ |
| 10 yillik noutbukda ishlaydi | ❌ | ✅ (~400 MB RAM) |
| Windows 7 | ❌ | ✅ |
| Bepul va ochiq kodli | ❌ | ✅ |
| Afandi latifalarini biladi | ❌ | ✅ 😄 |

- 🔒 **Maxfiylik:** nutqni tanish to'liq kompyuterning o'zida bo'ladi. Hech qanday server, hech qanday kalit.
- 🔤 **Lotin va kirill:** `o'chir`, `oʻchir`, `ochir`, `ўчир` — hammasini bir xil tushunadi.
- 🔢 **O'zbekcha sonlar:** "yigirma besh qo'shuv o'n necha bo'ladi?" → "Javob: 35."
- ✍️ **Xatolarni kechiradi:** "kalkulatrni och", "telegarmni och" — noto'g'ri eshitilgan yoki xato yozilgan so'zlarni o'zi tuzatadi.
- 📂 **Fayllaringizni topadi:** "referat faylini top" — kompyuterdan qidirib, ochib beradi.
- 🇬🇧 **English ham bor:** sozlamalardan tanlang. Lekin asosiy til — o'zbek tili.
- 🧠 **Ixtiyoriy AI miya:** xohlasangiz, lokal (Ollama) yoki bulutli AI (OpenAI-ga mos API, Claude) ulab, istalgan savolga javob oling.
- 🔮 **Zukko Orb:** Jarvis'dek tepada (notch tagida) suzib turuvchi shisha shar — ovozingizga qarab jonlanadi, javobni kichkina kartochkada ko'rsatadi.
- 🗣 **Tabiiy o'zbek ovozi:** internet bo'lsa Sardor/Madina ovozi, internetsiz — oflayn ovoz.
- ⌨️ **Global tugmalar:** `Ctrl+Alt+Z` gapirish, `Ctrl+Alt+X` yozish — istalgan dasturda. Sozlamalardan o'zgartiring.
- 🤖 **ChatGPT, Claude, Gemini ulash:** "Claude'dan so'ra: ..." — vazifa bajarilgach Zukko xabar beradi.
- 🛰 **HUD:** Jarvis'dek ekran burchaklarida soat, tizim holati va skaner halqasi.
- 🖥 **Zukko OS paneli:** tizim holati, ruxsatlar, qizil TO'XTATISH, xotira va faollik jurnali. Batafsil: [ARCHITECTURE.md](ARCHITECTURE.md).
- 🪶 **Yengil:** oyna oddiy tkinter'da, faqat 2 ta kutubxona. Oynasiz konsol rejimi ham bor.

<p align="center"><img src="branding/screenshot.png" alt="Zukko oynasi" width="360"></p>

## 📥 Yuklab olish

[**Releases**](https://github.com/cyberhero200/zukko/releases/latest) sahifasidan o'z tizimingiz uchun faylni oling:

| Tizim | Fayl | O'rnatish |
|---|---|---|
| 🪟 Windows 10 / 11 | `Zukko-Setup-Windows.exe` | Ishga tushiring → *Next* → *Install*. Admin paroli kerak emas. |
| 🪟 Windows 7 / 8 (64-bit) | `Zukko-Setup-Windows7.exe` | Xuddi shunday. |
| 🍎 Mac (M1, M2, M3, M4, M5) | `Zukko-macOS-AppleSilicon-M1-M5.dmg` | Oching va Zukko'ni *Applications* ga sudrang. |
| 🐧 Ubuntu / Debian / Mint | `zukko_X.Y.Z_amd64.deb` | `sudo apt install ./zukko_*.deb` |
| 🐧 Boshqa Linux | `Zukko-Linux-x86_64.AppImage` | `chmod +x` qiling va ishga tushiring. |

**Yangilash:** keyingi versiyalar chiqqanda Zukko o'zi "Yangilaymi?" deb so'raydi — bir tugma, qayta yuklab olish shart emas.

**Birinchi ishga tushirish:** chiroyli yo'riqnoma ochiladi — til tanlash, mikrofonni sinash, o'zbek nutq modelini (49 MB) yuklash va ovozni tekshirish. Bir marta — shundan keyin internet umuman kerak emas.

<details>
<summary><b>"Windows protected your PC" yoki "Mac ochmayapti" chiqsa</b></summary>

Ilova hali raqamli imzoga ega emas (bu yiliga ~100$ turadi — <a href="#-qollab-quvvatlash">yordam bering</a> 🙂).

- **Windows:** *More info* → *Run anyway*.
- **Mac:** *System Settings* → *Privacy & Security* → pastda *Open Anyway*. (Yoki ilovani o'ng tugma bilan bosing → *Open*.)
</details>

<details>
<summary><b>Ovoz chiqmayapti</b></summary>

Zukko ovoz uchun bepul <a href="https://github.com/espeak-ng/espeak-ng">espeak-ng</a> dasturidan foydalanadi (2 MB).

- **Windows:** o'rnatuvchiga qo'shilgan. Ovoz chiqmasa, <a href="https://github.com/espeak-ng/espeak-ng/releases">espeak-ng .msi</a> ni o'rnating.
- **Mac:** ilova ichiga qo'shilgan. Ovoz chiqmasa: <code>brew install espeak-ng</code>
- **Linux:** <code>sudo apt install espeak-ng</code>
</details>

<details>
<summary><b>Internetsiz kompyuterga o'rnatish</b></summary>

Modelni boshqa kompyuterda <a href="https://alphacephei.com/vosk/models/vosk-model-small-uz-0.22.zip">yuklab oling</a>, fleshkada olib keling va <code>~/.zukko/models/</code> papkasiga oching (Windows'da: <code>C:\Users\SIZ\.zukko\models\</code>).
</details>

## 🗣 Nimalar qila oladi?

| Deng... | Zukko nima qiladi |
|---|---|
| *Zukko* | Uyg'onadi: "Labbay?" |
| *Soat necha?* · *Bugun nechanchi sana?* | Vaqt va sanani aytadi |
| *YouTube'ni och* · *Telegramni och* · *Kalkulyatorni och* | Sayt yoki dasturni ochadi |
| *Hujjatlarni och* · *Yuklamalar papkasini och* | Papkani ochadi |
| *Referat faylini top* · *Oxirgi fayllar* | Faylni qidirib ochadi |
| *Batareya necha foiz?* | Batareya holatini aytadi |
| *Navoiy haqida qidir* | Google'da qidiradi |
| *YouTube'da Yulduz Usmonova qo'y* | YouTube'da qidiradi |
| *Besh daqiqaga taymer qo'y* | Taymer qo'yadi va vaqti kelganda aytadi |
| *Non olishni eslab qol* · *Eslatmalarimni o'qi* | Eslatma yozadi va o'qib beradi |
| *15 kunlik IELTS reja tuz* · *Bugungi dars* | Kunma-kun reja hujjatini tuzadi, har kuni eslatadi |
| *Ekologiya haqida insho yoz* · *Fizikadan 10 ta test tuz* | Tayyor hujjat qilib Hujjatlar/Zukko'ga saqlaydi (AI) |
| *Ertaga soat 3 da Ali bilan uchrashuv qo'sh* · *Bugungi rejam* | Kalendar, vazifalar, 10 daqiqa oldin eslatma |
| *Aliga yoz: ertaga kelaman* · *Yangi xabarlar bormi?* | Telegram: tasdiqlab yuboradi, yangi xabarlarni o'qiydi |
| *Uchrashuvni yozib ol* · *Nima deb javob beray?* | Meeting Copilot: matn, xulosa, vazifalar |
| *Ovozni ko'tar* · *pasaytir* · *o'chir* | Ovozni boshqaradi |
| *Skrinshot ol* | Ekran rasmini saqlaydi |
| *Kompyuterni qulfla* · *o'chir* · *qayta yukla* | Tizimni boshqaradi (o'chirishdan oldin so'raydi!) |
| *Samarqandda ob-havo qanday?* | Ob-havo (internet bo'lsa) |
| *Besh karra uch necha bo'ladi?* | Hisoblaydi |
| *Latifa ayt* · *Tanga tashla* · *Zar tashla* | Kayfiyat ko'taradi |
| *Yordam* | Hamma imkoniyatlarni aytadi |
| *Claude'dan so'ra: referat rejasini yoz* | Vazifani AI'ga beradi, tayyor bo'lganda aytadi |
| *Ismim Behruz* · *Men haqimda nima bilasan?* | Siz haqingizda eslab qoladi (faqat kompyuterda) |
| *Yuklamalardagi eng katta 3 ta fayl* · *Ikkinchisini och* | Fayllarni topadi (hech narsani o'zgartirmaydi) |
| *Referat faylini o'qib ber* | Hujjatni o'qib, qisqacha mazmunini aytadi |
| *Tizim holati* · *Ekranda nima bor?* | Kompyuter holati · ekranni AI bilan tushuntiradi (faqat so'raganda) |
| *Internetdan Toshkent aholisi haqida ma'lumot top* | Qidiradi, sahifalarni o'qiydi, manbasi bilan javob beradi |
| *Soat 17:30 da suv ichishni eslat* | Aytilgan vaqtda eslatadi |
| *Hisobla (12.5*4)^2/3* · *sqrt(81)+2* | Murakkab hisob |
| *Spotify'ni och* · *Word'ni och* | Istalgan o'rnatilgan dasturni ochadi |
| *Ingliz tilini o'rganish uchun 7 kunlik reja tuz va saqla* | AI agent: rejani yozadi va Documents/Zukko'ga saqlaydi |
| *Ko'rish rejimini yoq* | Kamera: yuz va qo'l ishoralari bilan boshqarish (✌ tinglash, ✋ to'xtatish, ☝ sichqoncha) |
| *To'xta* | Gapni va bajarilayotgan ishni darhol to'xtatadi |
| *Sozlamalarni och* | Sozlamalar oynasi |
| *Uxla* · *Xayr* | Tinglashni to'xtatadi · dasturni yopadi |

🧠 **Aqlli agent (ixtiyoriy):** AI ulansa (Sozlamalar → AI → *Bir bosishda o'rnatish* — kompyuterdagi bepul Ollama, yoki ChatGPT/Claude/Gemini kaliti), Zukko tanimagan vazifani qadam-baqadam o'zi bajaradi: qidiradi, o'qiydi, hisoblaydi, faylga yozadi. Xavfli qadamdan oldin so'raydi.

⌨️ **● Gapiring** tugmasi yoki `Ctrl + Space` — "Zukko" demasdan buyruq berish. Yozib ham buyruq berish mumkin.

## 🛠 Dasturchilar uchun

```bash
git clone https://github.com/cyberhero200/zukko.git
cd zukko
pip install -r requirements.txt
python -m zukko              # oyna
python -m zukko --cli        # konsol (eng yengil)
python -m zukko --no-voice   # faqat matn
python -m zukko --lang en    # English
python -m pytest             # 93 ta test
```

Sozlamalar: `~/.zukko/config.json` — til (`uz`/`en`), ism, uyg'otish so'zlari, shahar, ovoz tezligi va AI.

<details>
<summary><b>🧠 AI miyani ulash (ixtiyoriy)</b></summary>

Zukko o'z buyruqlarini AI'siz bajaradi. Boshqa savollar uchun (masalan, "Amir Temur kim?") `config.json` dagi `"ai"` bo'limini to'ldiring:

```json
"ai": { "provider": "ollama", "model": "qwen2.5:3b" }
```
```json
"ai": { "provider": "openai", "url": "https://api.openai.com/v1", "model": "gpt-4o-mini", "api_key": "sk-..." }
```
```json
"ai": { "provider": "anthropic", "model": "claude-haiku-5-5", "api_key": "sk-ant-..." }
```

`ollama` — kompyuterning o'zida, bepul (4+ GB RAM kerak). `openai`/`anthropic` — bulutda, internet va API kalit kerak.
</details>

### Yangi versiya chiqarish

`Actions` → **Build & release** → **Run workflow** → versiyani yozing (masalan `0.2.0`). 10–15 daqiqada Releases sahifasida barcha o'rnatuvchilar paydo bo'ladi. (Yoki `git tag v0.2.0 && git push --tags`.)

### Qanday ishlaydi

```text
 🎤 mikrofon ─▶ Vosk (oflayn, o'zbekcha) ─▶ "Zukko" so'zini kutish ─▶ buyruqni tushunish ─▶ bajarish ─▶ espeak-ng 🔊
                listener.py                   assistant.py             intents.py           skills.py    speaker.py
```

| Fayl | Vazifasi |
|---|---|
| `text.py` | O'zbek matnini tozalash, kirill → lotin, sonlar ↔ so'zlar |
| `intents.py` | Buyruqni tushunish (o'zbekcha + inglizcha qoidalar, xatolarni tuzatish) |
| `i18n.py` | Barcha matnlar: o'zbekcha (asosiy) va inglizcha |
| `skills.py` | Kompyuterda bajariladigan ishlar (faqat standart kutubxona) |
| `brain.py` | Buyruq → javob, tasdiqlash ("Rostdan o'chiraymi?") |
| `listener.py` · `speaker.py` | Quloq (Vosk) va og'iz (espeak-ng) |
| `gui.py` · `__main__.py` | Oyna va konsol |
| `llm.py` | Ixtiyoriy AI miya: Ollama, OpenAI-ga mos API yoki Claude |

### 5 daqiqada yangi buyruq qo'shish

```python
# 1. zukko/intents.py
if _has(r"\bkofe\b", t):
    return Intent("coffee")

# 2. zukko/skills.py
def coffee(self):
    return "Kofe qaynata olmayman, lekin sizga omad tilayman!"

# 3. zukko/brain.py  ->  "coffee" ni ro'yxatga qo'shing
# 4. tests/test_intents.py  ->  ("kofe qayerda", "coffee", {})
```

## 🗺 Reja

- [x] Oflayn o'zbek nutqini tanish va ovozli javob
- [x] 25+ buyruq, uyg'otish so'zi, oyna va konsol
- [x] Windows, macOS, Linux o'rnatuvchilari
- [x] English tili, fayl qidirish, xatolarni tuzatish, ixtiyoriy AI miya
- [x] Ilova ichida bir tugmada yangilash
- [x] Zukko Orb, tabiiy ovoz, bir tugmada o'rnatish
- [x] Global tugmalar, ChatGPT/Claude/Gemini ulash, sozlamalar oynasi
- [x] Zukko OS: AI agent, ruxsatlar, faollik jurnali, gapini bo'lish, hujjat va ekran tahlili, xotira
- [x] Kamera rejimi: yuz va qo'l ishoralari, havo sichqonchasi
- [x] Shaxsiy agent: o'qish rejasi, insho, test, xat; kalendar va vazifalar; notchdan chiquvchi javoblar
- [x] 📱 Telefon brauzeridan boshqarish (Wi-Fi)
- [x] Telegram bilan ishlash, Meeting Copilot
- [ ] Aqlli uy (Home Assistant)
- [ ] To'liq oflayn tabiiy o'zbek ovozi (yengil neyron TTS)
- [ ] Plaginlar: o'z buyruqlaringizni kodsiz qo'shish
- [ ] Shevalarni yaxshiroq tushunish (Xorazm, Farg'ona, Surxondaryo...)

Asosiy dastur **doim bepul** qoladi.

## 🤝 Hissa qo'shish

Kod yozmasangiz ham yordam bera olasiz:

- 🗣 **Sinab ko'ring** va qaysi gaplar tushunilmaganini [issue](https://github.com/cyberhero200/zukko/issues/new/choose) da yozing — ayniqsa o'z shevangizda.
- 💡 **Yangi buyruq taklif qiling.**
- 😄 **Latifa qo'shing** — `zukko/skills.py` dagi `JOKES` ro'yxatiga.
- 🌍 **Do'stlaringizga ulashing.**

Dasturchi bo'lsangiz, [good first issue](https://github.com/cyberhero200/zukko/labels/good%20first%20issue) yorlig'idagi oson vazifalardan boshlang.

Batafsil: [CONTRIBUTING.md](CONTRIBUTING.md).

### 🧰 `ozbek` — o'zbek tili uchun Python kutubxonasi

Zukko'dagi o'zbek tiliga oid vositalar alohida kutubxonaga ajratilgan, ulardan istalgan loyihada foydalanish mumkin:
- lotin ⇄ kirill transliteratsiya;
- matnni normallashtirish;
- sonlarni so'z bilan yozish ("ikki ming yigirma olti");
- internetsiz o'zbekcha nutqni tanish.

```python
import ozbek
ozbek.to_cyrillic("O'zbekiston")   # "Ўзбекистон"
ozbek.num_to_words(2026)           # "ikki ming yigirma olti"
```

Batafsil: [ozbek/README.md](ozbek/README.md).

## ☕ Qo'llab-quvvatlash

Zukko foydali bo'lsa:

1. ⭐ **Yulduzcha bosing** — bu bepul va boshqalarga loyihani topishga yordam beradi.
2. Ilovaga raqamli imzo olish va Android versiyasi uchun xayriya qilishingiz mumkin (havola tez orada).

---

## English

**Zukko** (Uzbek for *"clever"*) is a free, open-source voice assistant for PCs whose main language is **Uzbek** — the language big assistants like Siri, Alexa and Google Assistant don't support.

- **100% offline:** speech recognition with [Vosk](https://alphacephei.com/vosk/) (small Uzbek model, 49 MB) and speech output with [espeak-ng](https://github.com/espeak-ng/espeak-ng). No cloud, no API keys, your voice never leaves your computer.
- **Runs on old hardware:** ~400 MB RAM, any dual-core CPU, Windows 7+ (64-bit), macOS, Linux.
- **Uzbek-first, English too:** Latin and Cyrillic script, every apostrophe variant, Uzbek number words and case suffixes, plus fuzzy correction of misheard words. Switch to English in the top-right menu.
- **30+ commands:** files and folders ("find my essay file"), battery, apps, websites, Google/YouTube search, timers, notes, volume, screenshots, lock/shutdown (with confirmation), weather, math, jokes. Optional free-form chat through a local [Ollama](https://ollama.com) model.
- **Optional AI brain:** local (Ollama) or cloud (any OpenAI-compatible API, or Claude) for everything else.
- **Installers** for Windows (`.exe`), macOS (`.dmg`) and Linux (`.deb`, `.AppImage`) are built automatically by GitHub Actions on every release.

```bash
pip install -r requirements.txt
python -m zukko          # window
python -m zukko --cli    # console mode
```

Contributions are very welcome, especially testing with different Uzbek dialects. See [CONTRIBUTING.md](CONTRIBUTING.md).

## 📄 License

[MIT](LICENSE) © Behruz Rustamov. The Uzbek speech model is by [Alpha Cephei](https://alphacephei.com/vosk/) (Apache 2.0). espeak-ng is GPLv3 and is shipped as a separate program next to Zukko.

<p align="center"><sub>O'zbekistonda ❤️ bilan yaratilgan</sub></p>

## Credits

Some 2.0 features (window arranging, voice shortcuts, learned tasks, routines, dictation anywhere,
circle-and-ask) are inspired by [Atticus](https://github.com/SaarthurR/atticus-mac) by SaarthurR (MIT).
Zukko re-implements them in Python for macOS, Windows and Linux, Uzbek-first.
