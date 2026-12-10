# Zukko'ga hissa qo'shish · Contributing

Rahmat! Zukko hamma uchun, va har qanday yordam qadrli. 🙌

## Kod yozmasdan yordam berish

- **Sinab ko'ring.** Zukko biror gapni tushunmasa, [issue](https://github.com/cyberhero200/zukko/issues/new/choose) oching: nima dedingiz, Zukko nima javob berdi, qaysi shevada gapirasiz.
- **Yangi buyruq taklif qiling.** "Yangi buyruq" shablonidan foydalaning.
- **Latifa yozing.** Qisqa, hammaga mos, ovoz chiqarib o'qishga qulay bo'lsin.

## Kod bilan yordam berish

```bash
git clone https://github.com/cyberhero200/zukko.git
cd zukko
pip install -r requirements.txt pytest
python -m pytest
```

1. Fork qiling va yangi branch oching: `git checkout -b yangi-buyruq-kofe`
2. O'zgartiring. Har bir yangi buyruq uchun `tests/test_intents.py` ga kamida bitta test qo'shing.
3. `python -m pytest` — hammasi yashil bo'lsin.
4. Pull Request yuboring.

### 15 daqiqada birinchi hissa

Yangi kelganlar uchun eng oson ishlar ([good first issue](https://github.com/cyberhero200/zukko/labels/good%20first%20issue) yorlig'i bilan):

| Nima qilish | Qayerda |
|---|---|
| Ilova nomining o'zbekcha aytilishini qo'shish ("vatsap" → WhatsApp) | `zukko/apps.py` → `SPOKEN` |
| Zukko eshitib, noto'g'ri yozadigan so'zni tuzatish ("gul gul" → google) | `zukko/intents.py` → `_ALIASES` |
| Yangi latifa | `zukko/skills.py` → `JOKES` |
| Buyruqlar ro'yxatiga misol | `zukko/commands_catalog.py` |
| Interfeys matnlari (o'zbekcha/inglizcha) | `zukko/i18n.py` |

### Kod xaritasi

```
zukko/
  listener.py    mikrofon: "Zukko" so'zini kutish, Vosk orqali nutqni tanish, egasining ovozini aniqlash
  whisper_stt.py aniq oflayn tanish (o'zbekcha Whisper)
  assistant.py   eshitilgan gap → brain → javob, ovoz chiqarish
  brain.py       buyruqni aniqlash va bajarish (follow-up, reja, Telegram, Studio...)
  intents.py     gap → Intent("open_app", {...}) qoidalari
  skills.py      buyruqlarning o'zi (ilova ochish, ob-havo, taymer...)
  agent.py, llm.py   AI ulangan bo'lsa, murakkab vazifalar
  notch.py       notchdan chiqadigan javoblar va panel
  gui.py, settings.py, widgets.py   oynalar (Tkinter)
ozbek/           alohida kutubxona: lotin⇄kirill, sonlar, nutqni tanish (PyPI: ozbek)
tests/           pytest — har bir yangi narsaga test
```

### `ozbek` kutubxonasi

O'zbek tiliga oid umumiy vositalar `ozbek/` papkasida turadi. Ular boshqa loyihalarda ham ishlatilishi mumkin: transliteratsiya, normallashtirish, sonlar, nutqni tanish. Testlarni shunday yurgizasiz:

```bash
cd ozbek && pip install -e ".[stt]" pytest && python -m pytest
```

Bu yerdagi o'zgarishlar boshqa dasturchilarga ham kerak bo'ladi, shuning uchun API'ni (funksiya nomlarini) o'zgartirmang. Yangi funksiya qo'shish mumkin.

### Qoidalar

- **Python 3.8** bilan mos bo'lsin (Windows 7 foydalanuvchilari uchun). `match`, `list[str]` kabi yangi sintaksisdan qoching yoki `from __future__ import annotations` ishlating.
- **Yangi og'ir kutubxona qo'shmang.** Zukko eski kompyuterlarda ishlashi kerak. Iloji bo'lsa, standart kutubxona.
- **Oflayn birinchi.** Internet kerak bo'lgan imkoniyat internetsiz ham chiroyli xato bersin.
- **Javoblar o'zbek tilida, lotin yozuvida**, qisqa va ovoz chiqarib o'qishga qulay.
- Buyruq qoidalari `normalize()` dan o'tgan matn bilan ishlaydi: kichik harf, apostrofsiz (`o'chir` → `ochir`).

## English

Bug reports, dialect testing, new command ideas and pull requests are all welcome. Easy first tasks carry the
[good first issue](https://github.com/cyberhero200/zukko/labels/good%20first%20issue) label. The reusable Uzbek
language tools (transliteration, normalization, number words, offline speech recognition) live in `ozbek/`
and are published to PyPI as `ozbek`. Please keep code **Python 3.8 compatible**, avoid heavy new dependencies, keep features working **offline**, and add a test in `tests/test_intents.py` for every new command.
