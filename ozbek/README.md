# ozbek

O'zbek tili uchun Python vositalari — **lotin ⇄ kirill**, matnni **normallashtirish**, **sonlarni so'z bilan** yozish va **internetsiz nutqni tanish**.
Python tools for the Uzbek language — Latin ⇄ Cyrillic, text normalization, numbers in words and offline speech recognition.

```bash
pip install ozbek            # matn vositalari (hech qanday qo'shimcha kutubxonasiz)
pip install "ozbek[stt]"     # + nutqni tanish
```

## Lotin ⇄ kirill

```python
import ozbek

ozbek.to_latin("Ўзбекистон Республикаси")        # "O'zbekiston Respublikasi"
ozbek.to_latin("маъно", fancy=True)               # "maʼno"   (ʻ va ʼ belgilari bilan)
ozbek.to_cyrillic("G'ayrat shahar markaziga bordi")  # "Ғайрат шаҳар марказига борди"
ozbek.to_cyrillic("oʻzbek tili")                  # "ўзбек тили"  — ʻ ’ ` ' hammasi tushuniladi
```

Rasmiy 1995-yilgi qoidalar bo'yicha:
- е so'z boshida va unlidan keyin "ye" bo'ladi;
- ц so'z boshida va undoshdan keyin "s", unlidan keyin "ts" bo'ladi;
- Is'hoq → Исҳоқ, ma'no → маъно;
- katta harflar saqlanadi: ШАҲАР → SHAHAR.

## Normallashtirish

```python
ozbek.normalize("Oʻchir!")         # "ochir"
ozbek.normalize("Ютубни оч")       # "yutubni och"   — kirill, turkcha harflar, tutuq belgilari
ozbek.fix_apostrophes("O'zbekiston ma'no")   # "Oʻzbekiston maʼno"  (to'g'ri ʻ va ʼ)
ozbek.strip_suffix("kitoblarni")   # "kitob"
```

Ovozli buyruqlar, qidiruv va matnlarni solishtirish uchun qulay. Ovoz tanish dasturi yoki foydalanuvchi qanday yozgan bo'lishidan qat'i nazar, matn bir xil ko'rinishga keladi.

## Sonlar

```python
ozbek.num_to_words(2026)                          # "ikki ming yigirma olti"
ozbek.ordinal(5)                                  # "beshinchi"
ozbek.words_to_number("bir ming to'qqiz yuz qirq besh")   # 1945
ozbek.find_number("menga yigirma beshta olma")    # 25
ozbek.spell_numbers("Soat 17:30 da, 3-qavatda")   # "Soat o'n yetti o'ttiz da, uchinchi qavatda"
```

`spell_numbers` matnni ovozli o'qishdan (TTS) oldin ishlatish uchun.

## Internetsiz nutqni tanish

```python
from ozbek.stt import Transcriber

stt = Transcriber()                       # birinchi marta modelni yuklaydi (~210 MB), keyin internet kerak emas
print(stt.transcribe_file("ovoz.wav"))    # istalgan uzunlikdagi .wav
print(stt.transcribe(pcm16_bytes, language="auto"))   # 16 kHz mono PCM, ≤30 s; "uz", "en", "ru" yoki "auto"
```

- Model: [OvozifyLabs/whisper-small-uz-v1](https://huggingface.co/OvozifyLabs/whisper-small-uz-v1) (Apache-2.0), CTranslate2 int8 formatiga o'tkazilgan.
- Faqat numpy + ctranslate2 + tokenizers kerak: PyTorch ham, ffmpeg ham kerak emas, shuning uchun eski kompyuterlarda ham ishlaydi.
- Uzun yozuvlarni pauzalardan 25 soniyalik bo'laklarga kesadi.
- Stereo va boshqa chastotali (masalan, 44.1 kHz) .wav fayllarni o'zi o'giradi.
- Model saqlanadigan joy: `~/.cache/ozbek`. Uni `OZBEK_HOME` muhit o'zgaruvchisi bilan o'zgartirish mumkin.

## Buyruq qatori

```bash
ozbek lat "Салом дунё"          # Salom dunyo
ozbek cyr "Salom dunyo"         # Салом дунё
ozbek son 2026                  # ikki ming yigirma olti
ozbek son yigirma besh          # 25
ozbek stt majlis.wav            # matn
```

## Kim ishlatadi

[Zukko](https://github.com/cyberhero200/zukko) — o'zbekcha ovozli yordamchi. ozbek undan ajratib chiqarilgan.

Python 3.8+ talab qilinadi. Litsenziya: MIT. Xatolar va takliflarni [issues](https://github.com/cyberhero200/zukko/issues) bo'limiga yozing, "ozbek" yorlig'i bilan.
