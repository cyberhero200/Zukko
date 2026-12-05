<p align="center">
  <img src="branding/banner.png" alt="Zukko" width="100%">
</p>

<p align="center">
  <b>Zukko</b> (o'zbekcha "aqlli, ziyrak") — o'zbek tilida gapiradigan, <b>internetsiz</b> ishlaydigan kompyuter yordamchisi.<br>
  Eski kompyuterlarda ham ishlaydi. Ochiq kodli va bepul.
</p>

<p align="center">
  <a href="#ozbekcha">O'zbekcha</a> · <a href="#english">English</a>
</p>

---

## O'zbekcha

### Nima bu?

Zukko — Jarvis'ga o'xshagan yordamchi, lekin uning ona tili **o'zbek tili**. Siz gapirasiz, u tushunadi va bajaradi:

> **Siz:** Zukko, YouTube'da Sherali Jo'rayev qo'shiqlarini qo'y
> **Zukko:** YouTube'da qidiryapman: Sherali Jo'rayev qo'shiqlari.

- 🔒 **Internetsiz ishlaydi.** Ovozingiz kompyuterdan tashqariga chiqmaydi.
- 🐢 **Eski kompyuterda ham.** ~400 MB RAM, 2 yadroli protsessor yetarli. Windows 7 (64-bit) ham qo'llab-quvvatlanadi.
- 🇺🇿 **O'zbekcha birinchi o'rinda.** Lotin va kirill yozuvini tushunadi (`o'chir`, `oʻchir`, `ўчир` — hammasi bir xil).
- 🧩 **Ochiq kodli.** O'zingiz yangi buyruq qo'shishingiz mumkin.

<p align="center"><img src="branding/screenshot.png" alt="Zukko oynasi" width="360"></p>

### Nimalar qila oladi?

| Buyruq (misol) | Nima qiladi |
|---|---|
| *Zukko* | Uyg'onadi: "Labbay?" |
| *Soat necha?* / *Bugun nechanchi sana?* | Vaqt va sanani aytadi |
| *YouTube'ni och* / *Telegramni och* / *Kalkulyatorni och* | Sayt yoki dasturni ochadi |
| *Navoiy haqida qidir* | Google'da qidiradi |
| *YouTube'da Yulduz Usmonova qo'y* | YouTube'da qidiradi |
| *Besh daqiqaga taymer qo'y* | Taymer qo'yadi |
| *Non olishni eslab qol* / *Eslatmalarimni o'qi* | Eslatma yozadi va o'qiydi |
| *Ovozni ko'tar* / *pasaytir* / *o'chir* | Ovozni boshqaradi |
| *Skrinshot ol* | Ekran rasmini saqlaydi |
| *Kompyuterni qulfla* / *o'chir* / *qayta yukla* | Tizimni boshqaradi (o'chirishdan oldin so'raydi) |
| *Samarqandda ob-havo qanday?* | Ob-havo (faqat shu buyruq internet so'raydi) |
| *Yigirma besh qo'shuv o'n necha bo'ladi?* | Hisoblaydi |
| *Latifa ayt* / *Tanga tashla* | Kayfiyat ko'taradi |
| *Yordam* | Hamma imkoniyatlarni aytadi |
| *Uxla* / *Xayr* | Tinglashni to'xtatadi / dasturni yopadi |

Mikrofon tugmasi: **● Gapiring** yoki `Ctrl + Space` — shunda "Zukko" demasdan ham buyruq berasiz.

### O'rnatish (oddiy foydalanuvchilar uchun)

1. [Releases](../../releases/latest) sahifasidan o'z tizimingiz uchun faylni yuklab oling:

   | Tizim | Fayl |
   |---|---|
   | Windows 10 / 11 | `Zukko-Setup-Windows.exe` |
   | Windows 7 / 8 (64-bit) | `Zukko-Setup-Windows7.exe` |
   | Mac (M1, M2, M3, M4) | `Zukko-macOS-AppleSilicon.dmg` |
   | Mac (Intel, eski) | `Zukko-macOS-Intel.dmg` |
   | Ubuntu / Debian / Mint | `zukko_X.Y.Z_amd64.deb` |
   | Boshqa Linux | `Zukko-Linux-x86_64.AppImage` |

2. O'rnating:
   - **Windows:** `.exe` ni ishga tushiring → *Keyingi* → *O'rnatish*. Admin paroli kerak emas. "Windows protected your PC" chiqsa: *More info* → *Run anyway*.
   - **Mac:** `.dmg` ni oching, Zukko'ni *Applications* papkasiga sudrang. Birinchi marta: o'ng tugma → *Open* (ilova hali Apple tomonidan imzolanmagan).
   - **Linux:** `sudo apt install ./zukko_*.deb` yoki AppImage'ga `chmod +x` qilib ishga tushiring.
3. Birinchi marta ishga tushganda Zukko o'zbek nutqi modelini (49 MB) yuklab olishni so'raydi. Bir marta yuklanadi — keyin internet kerak emas.

> Ovozli javob uchun **espeak-ng** kerak (2 MB). Windows o'rnatuvchisiga u avtomatik qo'shiladi; agar ovoz chiqmasa, [espeak-ng'ni o'rnating](https://github.com/espeak-ng/espeak-ng/releases) (`.msi` fayl). macOS: `brew install espeak-ng`. Linux: `sudo apt install espeak-ng`.

### Dasturchilar uchun

```bash
git clone https://github.com/cyberhero200/zukko.git
cd zukko
pip install -r requirements.txt
python -m zukko              # oyna
python -m zukko --cli        # konsol rejimi (eng yengil)
python -m zukko --no-voice   # faqat matn
python -m pytest             # testlar
```

Internetsiz kompyuterga o'rnatish: modelni boshqa kompyuterda [yuklab oling](https://alphacephei.com/vosk/models/vosk-model-small-uz-0.22.zip) va `~/.zukko/models/` papkasiga oching.

Sozlamalar `~/.zukko/config.json` faylida: ism, uyg'otish so'zlari, shahar, ovoz tezligi va h.k.

### Loyiha tuzilishi

```
zukko/
  text.py       o'zbek matnini tozalash, kirill → lotin, sonlarni so'z bilan
  intents.py    buyruqlarni tushunish (qoidalar asosida, AI kerak emas)
  skills.py     kompyuterda bajariladigan ishlar
  brain.py      buyruq → javob
  listener.py   quloq: Vosk (oflayn nutqni tanish)
  speaker.py    og'iz: espeak-ng (oflayn ovoz)
  assistant.py  hammasini birlashtiradi, "Zukko" so'zini kutadi
  gui.py        oyna (tkinter)
  llm.py        ixtiyoriy: lokal Ollama bilan erkin suhbat
```

### Yangi buyruq qo'shish

1. `zukko/intents.py` ichida qoida qo'shing: `if _has(r"\bkofe\b", t): return Intent("coffee")`
2. `zukko/skills.py` ichida funksiya yozing: `def coffee(self): return "Kofe tayyor emas, lekin men tayyorman!"`
3. `zukko/brain.py` ichida ulang va `tests/test_intents.py` ga test qo'shing.

### Reja

- [x] Oflayn o'zbek nutqini tanish va ovozli javob
- [x] 25+ buyruq, uyg'otish so'zi, oyna va konsol rejimi
- [ ] Tabiiyroq o'zbek ovozi (yengil neyron TTS)
- [ ] Ilova ichida sozlamalar oynasi
- [ ] Plaginlar: foydalanuvchilar o'z buyruqlarini qo'shishi
- [ ] Zukko Pro (keyinchalik): qo'shimcha imkoniyatlar. Asosiy dastur doim bepul qoladi.

### Hissa qo'shish

Xato topdingizmi yoki yangi g'oya bormi? [Issue](../../issues) oching yoki Pull Request yuboring. Ayniqsa kerak: turli shevalarda buyruqlarni sinab ko'rish, yangi buyruqlar va latifalar 😄

Loyiha yoqqan bo'lsa, ⭐ bosib qo'ying — bu boshqalarga ham topishga yordam beradi.

---

## English

**Zukko** is an offline, lightweight voice assistant for PCs whose main language is **Uzbek**.

- **Fully offline:** speech recognition with [Vosk](https://alphacephei.com/vosk/) (small Uzbek model, 49 MB) and speech output with [espeak-ng](https://github.com/espeak-ng/espeak-ng). No cloud, no API keys.
- **Runs on old hardware:** ~400 MB RAM, any dual-core CPU, Windows 7+ (64-bit), macOS, Linux. The UI is plain tkinter.
- **Uzbek-first:** understands Latin and Cyrillic script, all apostrophe variants, Uzbek number words and case suffixes.
- **Rule-based brain:** 25+ commands (apps, websites, search, timers, notes, volume, screenshots, lock/shutdown with confirmation, weather, math, jokes). Optional free chat through a local [Ollama](https://ollama.com) model.

```bash
pip install -r requirements.txt
python -m zukko           # window
python -m zukko --cli     # console mode
```

Tagging a release (`git tag v0.1.0 && git push --tags`) builds installers via GitHub Actions: `.exe` (Windows 10/11 and Windows 7), `.dmg` (Apple Silicon and Intel Macs), `.deb` and `.AppImage` (Linux).

## License

[MIT](LICENSE). The Uzbek speech model is by Alpha Cephei (Apache 2.0); espeak-ng is GPLv3 and is shipped as a separate program next to Zukko.
