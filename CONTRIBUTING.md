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

### Qoidalar

- **Python 3.8** bilan mos bo'lsin (Windows 7 foydalanuvchilari uchun). `match`, `list[str]` kabi yangi sintaksisdan qoching yoki `from __future__ import annotations` ishlating.
- **Yangi og'ir kutubxona qo'shmang.** Zukko eski kompyuterlarda ishlashi kerak. Iloji bo'lsa, standart kutubxona.
- **Oflayn birinchi.** Internet kerak bo'lgan imkoniyat internetsiz ham chiroyli xato bersin.
- **Javoblar o'zbek tilida, lotin yozuvida**, qisqa va ovoz chiqarib o'qishga qulay.
- Buyruq qoidalari `normalize()` dan o'tgan matn bilan ishlaydi: kichik harf, apostrofsiz (`o'chir` → `ochir`).

## English

Bug reports, dialect testing, new command ideas and pull requests are all welcome. Please keep code **Python 3.8 compatible**, avoid heavy new dependencies, keep features working **offline**, and add a test in `tests/test_intents.py` for every new command.
