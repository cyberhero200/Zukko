# O'zgarishlar · Changelog

## 2.10.0 — 2026-12-12 · Zukko gapni yaxshiroq eshitadi

- 👂 **Gap ikkiga bo'linmaydi:** "Zukko, Spotifyni… och" deb o'rtada to'xtab olsangiz, Zukko yarim gapni bajarib yubormaydi, davomini 1 soniya kutadi va ikkalasini qo'shib tushunadi. Bu faqat chala qolgan qisqa bo'laklarga taalluqli; to'liq buyruqlar avvalgidek darhol bajariladi
- 🔇 **Shovqinni gap deb o'ylamaydi:** ventilyator, televizor shitirlashi yoki tinch xonadagi shovqindan Whisper avval gap "o'ylab topardi". Endi ovoz balandligi o'zgarib turmasa (odam gapirmasa), u matnga o'girilmaydi
- 🎧 **Whisper'ga toza ovoz boradi:**
  - 80 Hz dan past g'uvillash (elektr tarmog'i, ventilyator) olib tashlanadi
  - gap oldi va keyingi jimlik kesiladi, uzoqdagi mikrofonning past ovozi tekislanadi
  - shu tufayli Whisper yo'q so'zlarni kamroq qo'shadi
- ⚖️ **Ikki "quloq"ning eng yaxshisi tanlanadi:** Zukko gapni ikki usulda eshitadi: tez Vosk va aniq Whisper. Endi Whisper o'z natijasiga qanchalik ishonchini ham aytadi. Agar Whisper ishonchsiz bo'lsa yoki uning matni ma'nosiz chiqsa-yu, Vosk'niki aniq buyruq bo'lsa, Vosk'niki olinadi. Avval har doim Whisper'niki olinardi, adashganda ham

## 2.9.0 — 2026-12-12 · Zukko yaxshiroq tushunadi, eslatmalar yo'qolmaydi

- 🧠 **Tushunish o'lchab yaxshilandi:** Zukko'ga 129 ta odatiy gap yuborib tekshirildi. Avval 98 tasini to'g'ri tushunardi, endi deyarli hammasini tushunadi. Bu gaplar doimiy testga aylantirildi, keyingi o'zgarishlar ularni buzmaydi. Tuzatilganlar:
  - "telegramni yop", "spotifyni yop", "close spotify" — endi ilovani **yopadi**; avval ba'zan ochib yuborardi
  - "25 ni 4 ga ko'paytir", "100 ni 4 ga bo'l", "12 plus 30", "200 ning 15 foizi", "what is 15 percent of 200"
  - "salomni inglizchaga tarjima qil", "how do you say thank you in uzbek"
  - "ertaga yomg'ir yog'adimi", "will it rain tomorrow", "soyabon olaymi"
  - "vaqt qancha", "sal balandroq", "pastroq", "mute", "tinch", "bomdod qachon", "ertalabki brifing", "internet tezligini tekshir", "Amir Temur haqida"
  - "Aliga yoz: kechikaman" (ikki nuqta bilan qisqa xabar ham) Telegram'ga ketadi
  - "oxirgi fayllarni ko'rsat" endi ro'yxat ko'rsatadi, oxirgi faylni ochib yubormaydi
  - xato eshitilgan "balantlat" va shunga o'xshash so'zlar
- ⏰ **Eslatmalar endi yo'qolmaydi:** "soat 18:30 da dorini eslat" diskka saqlanadi. Zukko qayta ishga tushsa yoki yangilansa ham vaqtida eslatadi; avval bunday holda yo'qolib ketardi
  - Sanali eslatmalar: "ertaga soat 9 da onamga qo'ng'iroq qilishni eslat", "juma kuni 10:00 da hisobotni eslat", "remind me at 7pm to call mom"
  - Eslatmalar "bugungi rejam" javobida ham chiqadi
- 🛟 Fon ishlarida (Studio, uchrashuv qaydlari, yuklamalar) chiqqan xatolar ham jurnalga yoziladi, bu ularni topib tuzatishni osonlashtiradi
- 🧩 `ozbek` kutubxonasiga `date_to_words()` qo'shildi ("o'n beshinchi dekabr, seshanba") — birinchi tashqi hissa qo'shuvchimiz **@Himanshu-singh04**'ga rahmat!
- Reja nomlarida IELTS, SAT, DTM kabi qisqartmalar katta harf bilan yoziladi

## 2.8.1 — 2026-12-09 · Notch yonidagi tugmalar

- 🔘 **Notch panelining ikki yonida tugmalar paydo bo'ldi.** Ularning orqasida fon yo'q, shaffof: faqat belgining o'zi turadi, har qanday fon rasmida ko'rinishi uchun atrofida ingichka qora hoshiya bor (2.7.2'dagi tezlik, tiniqlik va Liquid Glass ham shu versiyada):
  - Kamera rejimi — bitta bosishda yoqiladi yoki o'chadi
  - Eslatma — "Nimani va qachon eslatay?" deb so'raydi. "soat 18:30 da dorini" yoki "10 daqiqadan keyin choyni" deb yozasiz
  - Vazifa, Qidiruv, Telegram, Qayd — avval nima kerakligini so'raydi, keyin bajaradi
  - Diktovka — bosgan zahoti boshlanadi
  - Sichqonchani tugma ustiga olib borsangiz, nomi chiqadi
- ➕ **O'z tugmangiz:** "+" ni bosing va buyruqni yozing (masalan, "Spotifyni och" yoki "bugungi dars"). Tugma qo'shiladi, 8 tagacha bo'lishi mumkin. O'chirish uchun tugmani o'ng tugma bilan bosing. Asl holiga qaytarish: Sozlamalar → Umumiy → Notch tugmalari
- ⏰ "10 daqiqadan keyin choy ichishni eslat" endi vaqt kelganda "Eslatma: choy ichish!" deydi, oddiy "taymer tugadi" emas

## 2.7.2 — 2026-12-09 · Notch: tez, tiniq, Liquid Glass

- ⚡ **Notch ancha tezlashdi:**
  - animatsiya vaqtida oyna har kadrda qayta o'lchanmaydi, shakl qaytadan qurilmaydi, faqat joyidan suriladi
  - kadr ~2 ms va 60 fps; panel ~0.3 soniyada to'liq ochiladi
  - sichqonchani notchga olib borganda darhol javob beradi
- 🔍 **Tiniqroq:**
  - chetdagi xira keng nur olib tashlandi, o'rniga ingichka aniq chiziq qo'yildi; u faqat tinglash, o'ylash va gapirish paytida Zukko ranglarida yonadi
  - matn sof oq, harflar kattaroq
- 🧊 **Liquid Glass:** macOS'da panel, javob kartasi va tinglash kapsulasi haqiqiy shisha ustida chiqadi (macOS 26 — Liquid Glass, oldingi versiyalarda muzli shisha). O'qish oson bo'lishi uchun shisha qoraytirilgan. Notch yonidagi kichik "quloqlar" qora bo'lib qoladi, notch bilan qo'shilib ketadi

## 2.7.1 — 2026-12-09 · Notch — Zukko'ning boshqaruv markazi

- 🎛 Notch paneli endi musiqa pleyeriga o'xshamaydi, Zukko'ning o'zi uchun qurilgan:
  - **Bugun** kartasi: navbatdagi uchrashuv (masalan, 15:00 — Ali bilan uchrashuv), ochiq vazifalar soni va o'qish rejasining oltin rangli progress chizig'i (3/15). Bossangiz, bugungi rejani aytadi
  - **Musiqa** kartasi ixcham bo'ldi: qo'shiq, ⏮ ⏯ ⏭ tugmalari va ovoz slayderi
  - **Zukko tugmalari:**
    - Dars — bugungi dars
    - Taymer
    - Uchrashuv — Meeting Copilot; yozilayotganda qizil bo'ladi
    - Ekran — ekranning bir qismini belgilab so'rash
    - Uyg'oq — kompyuter uxlab qolmaydi
  - Tepada Zukko belgisi, soat va sana; o'ng tomonda yorqinlik va firuza mikrofon tugmasi
  - Javob paneldagi kartada Zukko belgisi bilan chiqadi; kartani bossangiz, yopiladi
- 🌈 Notch chetidagi nur endi Zukko ranglarida: firuza → ko'k → binafsha → oltin

## 2.7.0 — 2026-12-09 · Zukko notchda yashaydi

- 🏝 **Tepadagi shar o'rniga notch:**
  - Gapirganingizda notchdan qora kapsula yengil "prujina" bilan chiqadi. Unda 🎙 va aytayotgan so'zlaringiz jonli ko'rinadi, chetida Siri ranglaridagi nur aylanadi
  - So'ng o'ylash animatsiyasi, keyin javob chiqadi: qisqasi kapsulada, uzuni kartada. Javob tugagach, notchga qaytib yo'qoladi
  - Notchi yo'q ekranda (Windows) ham tepada xuddi shunday qora kapsula
- 🎛 **Notch paneli:** sichqonchani notchga olib borsangiz, panel ochiladi:
  - ovoz va yorqinlik slayderlari (ovoz belgisini bossangiz, o'chadi), mikrofon tugmasi
  - "Hozir o'ynayapti" kartasi: Spotify yoki Music'dagi qo'shiq, ⏮ ⏯ ⏭ tugmalari
  - tugmalar: Ovoz (sozlamalar), Uyg'oq tut (kompyuter uxlab qolmaydi), Taymer (1/5/10/25 daqiqa), Bugun (bugungi reja)
  - "Zukko'dan so'rang…" maydoni: yozgan savolingizga javob shu panelning o'zida chiqadi
  - Sichqoncha chiqib ketsa, panel yopiladi
- Eski sharni qaytarish uchun: Sozlamalar → Umumiy → Ko'rinish → "Shar (Orb)"
- 🐛 Yozish maydonlaridagi kulrang ko'rsatma yozuvi ("Zukko'dan so'rang…") endi haqiqatan ko'rinadi

## 2.6.0 — 2026-12-09 · Telegram va Meeting Copilot

- ✈️ **Telegram:**
  - "Aliga yoz: ertaga kelaman", "Telegramda onamga yoz men yo'ldaman", "send a message to John saying I'll be late". Yuborishdan oldin xabarni o'qib beradi va "ha"ni kutadi
  - "Yangi xabarlar bormi?" — qaysi chatda nechta xabar borligini aytadi. "Onam nima yozdi?" — oxirgi xabarlarni o'qiydi
  - Kontaktlardagi kirill yozuvli ismlarni ham topadi ("Али" = Ali)
  - Sozlash bir marta qilinadi: Sozlamalar → Avtomatlashtirish → Telegram (my.telegram.org'dan api_id/api_hash, telefon raqam va kod). Sessiya faqat sizning kompyuteringizda saqlanadi
  - Ulanmagan bo'lsa, xabarni nusxalab Telegram'ni ochadi
- 🎧 **Meeting Copilot:**
  - "Zukko, uchrashuvni yozib ol" — Zoom, Meet yoki dars paytida eshitib, matnga o'giradi. Bu vaqtda Zukko jim turadi, notch yonida qizil nuqta va vaqt ko'rinib turadi
  - "Zukko, nima deb javob beray?" — oxirgi daqiqalardan kelib chiqib 3 ta javob variantini ekranda ko'rsatadi, ovoz chiqarmaydi (AI)
  - "Zukko, uchrashuvni tugat":
    - o'zbekcha Whisper o'rnatilgan bo'lsa, butun yozuvni qaytadan aniq matnga o'giradi
    - AI xulosa yozadi: asosiy fikrlar, qarorlar, vazifalar, ishtirokchilarga yuborish uchun xabar
    - vazifalar ro'yxatingizga qo'shiladi, hujjat Hujjatlar/Zukko papkasiga saqlanadi
    - ovoz fayli o'chiriladi (saqlab qolish mumkin)
- 🐛 Zukko savol bergandan keyin (masalan, "eslatib turaymi?") boshqa buyruq bersangiz, endi "Bekor qilindi" deb yutib yubormaydi — yangi buyruqni bajaradi

## 2.5.0 — 2026-12-09 · Shaxsiy agent, notch, kalendar, telefon

- 🧑‍🏫 **Zukko Studio — tayyor hujjat qilib beradi:**
  - "15 kunlik IELTS reja tuz" / "create me a 15 day study plan for GP English": kunma-kun reja, har kuni 3–5 aniq vazifa va vaqti bilan, takrorlash va sinov kunlari
  - "Ekologiya haqida insho yoz", "Fizikadan 10 ta test tuz" (javoblari bilan), "Direktorga ariza yozib ber", "Telegram uchun post yoz"
  - "Uy vazifamni tekshir": nusxalangan matnni yoki Finder'da belgilangan faylni tekshiradi (baho, xatolar jadvali, to'g'rilangan variant)
  - "Nyuton qonunlarini tushuntir": oddiy tushuntirish, misol va o'zini tekshirish savollari
  - Hujjat chiroyli, chop etiladigan sahifa qilib **Hujjatlar/Zukko** papkasiga saqlanadi (.html + .md) va o'zi ochiladi. Inglizcha so'rasangiz, inglizcha yozadi. Uzun ishlar fonda: bu orada boshqa buyruq berishingiz mumkin
  - AI ulanmagan bo'lsa ham o'qish rejasining oddiy shabloni tuziladi
- 📅 **Reja bo'yicha har kuni eslatadi:** reja tuzilgach "Har kuni soat 9 da eslatib turaymi?" → "ha". "Bugungi dars" — bugungi kun vazifalari, "bugungi darsni tugatdim" — kun yopiladi, progress: 3/15
- 🗓 **Kalendar va vazifalar (internetsiz):**
  - "Ertaga soat 3 da Ali bilan uchrashuv qo'sh" (soat 3 = 15:00; "ertalab soat 8" = 08:00), "juma kuni 10:30 da majlis", "add a meeting tomorrow at 4pm". 10 daqiqa oldin eslatadi; macOS'da Calendar ilovasiga ham qo'shadi
  - "Vazifa qo'sh: sut sotib olish", "non olishni vazifalarga qo'sh", "vazifalarim", "birinchi vazifani bajardim"
  - "Bugungi rejam": bugungi uchrashuvlar, vazifalar va o'qish rejasidagi dars bir javobda. "Ertangi reja" ham bor
- 🏝 **Javoblar notchdan chiqadi (Siri/Tahoe uslubida):**
  - MacBook'da qora "orol" notchning o'zidan o'sib chiqadi; notchi yo'q ekranda tepada qora kapsula
  - O'ylayotganda chetlarida Siri ranglaridagi (ko'k, binafsha, pushti, to'q sariq) yumshoq nur aylanadi
  - Qisqa javob kapsulada, uzun javob kartaga aylanadi; hujjat tayyor bo'lsa, "Ochish" tugmasi chiqadi
  - Sichqoncha ustida tursa yopilmaydi. Sozlamalar → Umumiy'da o'chiriladi
- 📱 **Telefondan boshqarish:** Sozlamalar → Avtomatlashtirish → "Telefon orqali buyruq berish". Telefon brauzerida manzilni ochib, 6 xonali PIN kiritasiz, so'ng buyruqlarni yozasiz yoki klaviatura mikrofonida aytasiz. Tez tugmalar ham bor: "Bugungi rejam", "Musiqani to'xtat"
  - Faqat uydagi Wi-Fi tarmog'ida ishlaydi
  - 5 marta noto'g'ri PIN kiritilsa, 1 daqiqaga bloklanadi
  - Odatda o'chiq turadi

## 2.4.0 — 2026-12-08 · Sizni tushunadi, gapni davom ettiradi

- 💬 **Davomli suhbat:** Zukko hozirgina ko'rsatgan narsasini eslab qoladi:
  - "YouTube'da Yulduz Usmonova qidir" → 5 ta video nomini aytadi → "ikkinchisini och" / "boshqasini qo'y"
  - "Yuklamalarda nima bor?" → "birinchisini och"
  - "Navoiy haqida qidir" → sayt nomlarini aytadi → "uchinchisini och"
  - "Google'da shuni och" — "shuni" = hozir gaplashgan mavzu (AI'ga bergan savolingiz ham)
  - ruscha va inglizcha ham: "open the first one", "vtoroy"
- ▶️ **"YouTube'da X och"** endi birinchi videoni ochadi (qidirmaydi). **"Google'da X och"** — eng mos saytni darhol ochadi; "qidir" desangiz — natijalar sahifasi
- 👂 **Noto'g'ri eshitilgan so'zlarni tushunadi:** "gül gül aç" → Google'ni ochadi, "yu tub", "spotifay", "teligram"; turkcha harflar (ç, ş, ü, ğ) ham tushuniladi
- 🤔 **"Shuni demoqchimisiz?":** AI ulanmagan bo'lsa ham, tushunmagan gapga eng yaqin buyruqni taklif qiladi — "ha" desangiz bajaradi
- 🔁 **"Qayta ayt"** — oxirgi javobni takrorlaydi

## 2.3.0 — 2026-12-08 · Liquid Glass

- 🫧 **Liquid Glass (macOS):** asosiy oyna (sarlavha, chat, pastki panel), Sozlamalarning yon paneli, yangilash oynasi va orb ortida haqiqiy shisha effekti — macOS 26 da Apple'ning yangi Liquid Glass'i (NSGlassEffectView), eskiroq macOS'da xira shisha (NSVisualEffectView). Kartochkalar va matn o'qilishi uchun qattiq qoladi
- Sozlamalar → Umumiy → "Liquid Glass" bilan o'chirib-yoqiladi (qayta ochilganda); biror narsa ishlamasa, avtomatik oddiy ko'rinishga qaytadi. Windows va Linux'da o'zgarish yo'q

## 2.2.0 — 2026-12-08 · Yangi ko'rinish

- 🎨 **macOS uslubidagi interfeys:** grafit (to'q kulrang) ranglar, tugma va o'chirgichlar tizim ko'k rangida; Zukko'ning firuza rangi logo va orbda qoladi
- ⚙️ **Sozlamalar qayta chizildi:** chapda rangli belgili bo'limlar, katta sarlavhalar ("Asosiy", "Ko'rinish", "Yangilanishlar", "Yordam"), yumaloq kartochkalar; har bir qatorda rangli belgi, nom, kulrang izoh va o'ngda boshqaruv. Yangi bo'limlar: **Yangilanishlar** (avtomatik yangilash, versiya, "Hozir tekshirish") va **Yordam** ("Xato topdim → Xabar berish…", "Taklif bildirish → Taklif…")
- 🔄 **Yangilash oynasi:** chapda Zukko belgisi, o'ngda "Yangilanish yuklanmoqda…", progress chizig'i, "27,3 MB / 37,4 MB" va "Bekor qilish" tugmasi; bekor qilsangiz yuklash to'xtaydi (keyin qolgan joyidan davom etadi)

## 2.1.0 — 2026-12-07 · Aniq o'zbekcha tanish

- 🎙 **Ancha aniq o'zbekcha nutq tanish (offline):** "Zukko"dan keyingi gap endi o'zbek tiliga o'rgatilgan Whisper modeli ([OvozifyLabs/whisper-small-uz-v1](https://huggingface.co/OvozifyLabs/whisper-small-uz-v1), Apache-2.0) bilan qayta o'qiladi — real o'zbekcha Telegram ovozli xabarlarida o'rgatilgan, o'zbekcha + inglizcha + ruscha aralash gaplarni tushunadi ("Jarvis deb qidir", "Spotifyni och"). Ism va dasturlaringiz nomlari unga "maslahat" qilib beriladi. Internetsiz ishlaydi; bir marta ~210 MB yuklanadi (6 GB+ RAM'li kompyuterlarda fonda o'zi), SHA-256 bilan tekshiriladi; xotira faqat gapirganingizda ishlatiladi (10 daqiqa jim tursangiz bo'shatiladi). Vosk "Zukko"ni eshitish va jonli subtitr uchun qoladi. Windows 7 versiyasida yo'q
- 🎯 **"Ekranda X qayerda?":** AI ekraningizga qarab, kerakli tugma yoki belgini topadi va o'sha joyda yonib turuvchi halqa ko'rsatadi (AI kerak)
- ✍️ Diktovka ham aniq tanishdan foydalanadi

## 2.0.0 — 2026-12-07 · Atticus'dan ilhomlangan kuch

[Atticus](https://github.com/SaarthurR/atticus-mac) (MIT) g'oyalari asosida, Zukko'ning o'zbekcha, kross-platforma uslubida qayta yozildi:

- 🪟 **Oynalarni joylashtirish:** "Spotify chapda, Chrome o'ngda", "Telegramni to'liq ekran qil", "Terminal chap tepada" (Mac / Windows / Linux-wmctrl)
- ❌ **Dasturni yopish:** "Slackni yop", "quit Spotify" — muloyim yopadi (saqlanmagan ishni so'raydi)
- ⚡ **O'z buyruqlaringiz:** "Fokus rejimi desam, Telegramni yop va eslatmalarni och" — keyin ikki so'z yetadi
- 🧠 **O'rganadi:** AI bir marta hal qilgan vazifa keyingi safar darhol, AI'siz bajariladi (30 kun ishlatilmasa unutiladi; "shu/bu" kabi vaziyatga bog'liq gaplar o'rganilmaydi)
- ⏰ **Rejalashtirish:** "Har kuni soat 8 da ob-havoni ayt", "Ish kunlari 9:30 da dollar kursini ayt", "Har 45 daqiqada suv ichishni eslat". Kutish bepul; kompyuter uxlab, vaqt 10 daqiqadan ko'p o'tib ketsa — o'tkazib yuboriladi
- ✍️ **Istalgan joyga diktovka:** Ctrl+Alt+D → gapiring → so'zlaringiz kursor turgan joyga yoziladi ("vergul", "nuqta", "so'roq belgisi", "yangi qator" belgiga aylanadi). Clipboard'ingiz joyiga qaytariladi
- ⭕ **Belgilang va so'rang:** Ctrl+Alt+S → ekranning bir qismini aylantiring → savol bering (AI kerak)
- 🔎 **Fayllarni ichidagi matn bo'yicha qidirish:** "Tokio safari haqidagi eslatmalarni top" (txt, md, docx, pdf...)
- 📄 **Rasmlar → bitta PDF, PDF'larni birlashtirish** (Finder'da belgilanganlar yoki bugungi fayllar)
- 🐞 **"Xato haqida xabar berish":** GitHub'da tayyor xabar oynasi (o'zingiz yuborasiz)
- ⚙️ Sozlamalar → **Avtomatlashtirish:** buyruqlar, rejalar va o'rganilganlar ro'yxati, × bilan o'chirish

## 1.6.0 — 2026-12-06 · Sichqoncha trackpad kabi

- 🖱 **Kursor endi turgan joyidan boshlaydi:** ko'rsatkich barmoqni ko'rsatsangiz, kursor sakramaydi — qo'lni qancha sursangiz, shuncha yuradi (trackpad kabi). Qo'lni tushirsangiz yoki barmoqni yig'sangiz — to'xtaydi, yana ko'rsatsangiz o'sha joydan davom etadi. Qo'l kadrga kirganda burchakka uchib ketib bosib yuborish muammosi yo'qoldi
- 🚀 **Tezlanish:** sekin harakat — aniq, tez harakat — uzoqqa; kichik harakat bilan butun ekranni bosib o'tasiz (qo'l charchamaydi)
- 🛡 **Tasodifiy bosish yo'q:** bosish faqat bir zum ko'rsatib turgandan keyin ishlaydi
- 📜 **Bitta silkish = bitta scroll:** ikki yoki uch barmoqni bir marta yuqoriga silkib qaytarsangiz — bitta qadam (YouTube'da bitta Shorts, Telegram'da bir ekran), uzoqqa ketib qolmaydi. Chapga/o'ngga silkish — bitta surish (Telegram'da javob)
- 🔄 **"Yangilanishni tekshirish" tugmasi:** Sozlamalar → Umumiy → Dastur va orb menyusida

## 1.5.0 — 2026-12-06 · Barmoq-sichqoncha: aniq, silliq, trackpad kabi

- 🎯 **Bosishda kursor endi surilmaydi:** kursor barmoq uchiga emas, ko'rsatkich barmoq bo'g'imiga ergashadi (chimdiganda bo'g'im qimirlamaydi); barmoqlar yaqinlasha boshlashi bilan kursor qotadi, bosish esa chimdishdan ~0,2 s oldingi joyga tushadi — kichik tugmalarni ham aniq bosasiz
- 🧈 **Silliqroq:** One Euro filtri — qo'l tinch tursa titramaydi, tez yursa kechikmaydi; sichqoncha tezligi sozlanadi (sekin / o'rtacha / tez)
- ✌️ **Ikki barmoq — trackpad kabi:** yuqoriga/pastga — scroll, chapga/o'ngga — yon tomonga surish (Telegram'da javob berish/forward, brauzerda orqaga/oldinga). Ikki barmoqni qimirlatmay ushlab tursangiz — avvalgidek tinglaydi
- 🆕 **Yangi ishoralar:** ikki marta chimdish — ikki marta bosish; chimdib ushlab turish — sudrash (drag & drop); bosh barmoq + o'rta barmoq — o'ng tugma; kaftni tez surish — oldingi/keyingi (slayd, rasm); musht — musiqa pauza/davom; savol bo'lmasa bosh barmoq yuqoriga/pastga — ovoz +/−
- 🛡 Qo'l kadrdan chiqsa, sudrash avtomatik qo'yib yuboriladi (tugma bosilib qolmaydi)

## 1.4.0 — 2026-12-06 · Istalgan dastur, bir nechta buyruq, faqat egasining ovozi

- 📱 **Istalgan o'rnatilgan dasturni ochadi:** "Spotifyni och", "vatsapni och", "xromni och", "vordni ishga tushir", "otkroy zoom" — kompyuterdagi dasturlar ro'yxatidan o'xshashlik bo'yicha topadi (o'zbekcha/ruscha talaffuz ham). Avval "Spotifyni och" topilmay qolardi, "Zoomni och" esa ovozni o'chirardi — tuzatildi
- 🔗 **Bir gapda bir nechta buyruq (AI'siz):** "Spotifyni och va keyingi qo'shiqni qo'y", "ovozni 30 foizga qo'y, keyin YouTube'ni och"
- ▶️ **"YouTube'da ... qo'y" endi darhol qo'yadi** (birinchi videoni ochadi), ro'yxat emas. "Qidir/top" desangiz — ro'yxat
- ⬇️ "Qo'shiqni yuklab ol" — YouTube qoidalari va mualliflik huquqi sababli yuklamaydi, o'rniga "ha" desangiz o'sha zahoti qo'yib beradi
- 🎙 **Faqat mening ovozim:** Sozlamalar → Ovoz → "Ovozimni tanit" (5 ta qisqa gap). Shundan so'ng boshqa odamlar, televizor yoki videodagi gaplar e'tiborsiz qoldiriladi. Ovoz izi faqat shu kompyuterda (Vosk x-vector, ~13 MB model). Qat'iylik: yumshoq / o'rtacha / qattiq
- 🗣 Ruscha so'zlar: "pesnyu", "skachay", "otkroy", "zapusti"

## 1.3.0 — 2026-12-06 · "Zukko" — Siri kabi

- 👂 **"Zukko" desangiz darhol tinglaydi:** alohida kichik "kalit so'z eshitgichi" faqat "Zukko" so'zini kutadi — so'z aytilishi bilan signal chalinadi va orb tinglash holatiga o'tadi (gapni tugatishingizni kutmaydi). Har qanday rejimda ishlaydi, Zukko gapirayotganda ham uni to'xtatib tinglaydi. "Zukko, soat necha" bir nafasda aytilsa ham boshi kesilmaydi. O'z gapidagi "Zukko"ga uyg'onmaydi
- 🇬🇧 **Inglizcha ham tushunadi:** ikkinchi kichik model (~40 MB) fonda o'zi yuklanadi; inglizcha aytilgan buyruq inglizcha tushuniladi ("open YouTube", "what time is it")
- 🎯 **Aniq tanish (ixtiyoriy):** Sozlamalar → Ovoz → "Aniq tanish" — "Zukko"dan keyingi gap ElevenLabs Scribe'da qayta tekshiriladi: o'zbek-ingliz aralash gaplar va nomlar (Jarvis, iPhone) to'g'ri chiqadi
- 🔎 "Jarvis deb qidir" endi "jarvis"ni qidiradi ("deb", "haqida", "degan narsani" kabi so'zlar olib tashlanadi)
- 🧠 Uzun yoki chalkash gaplarda ham ma'noni topadi ("iltimos menga hozir soat necha bo'ldi aytib yubor" → vaqt); Buyruqlar sahifasidagi har bir misol ham tanish naqshi

## 1.2.1 — 2026-12-06

- 🔐 **"Ruxsat berilgan, lekin ruxsat yo'q" tuzatildi:** macOS ruxsatni ilovaning aniq imzosiga bog'laydi, har yangi versiyada esa imzo o'zgarardi — eski "Zukko" yoqilgan bo'lib qolsa ham yangi versiyaga tegishli emas edi. Endi "Ruxsat berish" tugmasi eskirgan yozuvni o'zi tozalab, joriy Zukko'ni qayta qo'shadi: bitta yoqish kifoya. Ko'rish rejimi ruxsatni qayta ishga tushirmasdan sezadi
- ✍️ Doimiy imzo uchun tayyorgarlik (`packaging/macos/make_signing_cert.sh`): bir marta ishga tushirilsa, keyingi yangilanishlarda ruxsat umuman qayta so'ralmaydi
- 🔄 Yangilovchi: imzo tekshiruvi endi yangilanishni to'xtatmaydi (SHA-256 asosiy himoya), Mac build imzoni o'zi tekshiradi

## 1.2.0 — 2026-12-06 · Avtomatik yangilanish, barmoq-sichqoncha, o'z ovozingiz

- 🔄 **Yangilanish endi o'zi yuklanadi:** yangi versiya chiqsa, Zukko uni fonda jim yuklab oladi, so'ng "Yangilanish tayyor — Hozir yangilash" deydi: bir bosish, Zukko o'zi qayta ochiladi. GitHub'ga kirish shart emas. Har 6 soatda tekshiradi
- 🔒 **Xavfsiz:** har bir fayl GitHub'dagi SHA-256 nazorat summasi bilan tekshiriladi (buzilgan yoki o'zgartirilgan fayl o'chiriladi, o'rnatilmaydi); Mac'da yangi ilovaning imzosi va identifikatori tekshiriladi; uzilib qolgan yuklash davom ettiriladi (5 marta qayta urinadi); o'rnatishda xato bo'lsa, eski versiya joyida qoladi. macOS "Ilovalarni boshqarish" ruxsatini so'rasa, kerakli sozlama o'zi ochiladi va Zukko ruxsatni kutib, qayta urinadi
- 🖱 **Barmoq-sichqoncha tuzatildi:** Mac'da kursor endi tizimning o'z vositasi bilan yuradi (ruxsatsiz ham), Windows'da SetCursorPos; chimdishda kursor qotadi — aniq bosish uchun. Bosishga Accessibility ruxsati kerak bo'lsa, oynada aytadi va so'raydi
- 🗣 **O'z ovozingizda gapiradi:** Sozlamalar → Ovoz → "Mening ovozim": ElevenLabs kalitini kiriting, matnni 1 daqiqa o'qing — Zukko sizning ovozingizda javob beradi (internet va ElevenLabs pullik tarifi kerak; ishlamay qolsa Sardor/Madina ovoziga qaytadi)
- 📖 **Yaxshiroq o'qiydi:** sanalar ("6-dekabr 2026-yil"), vaqt ("o'n yetti o'ttiz"), foiz, daraja, GB, valyuta kodlari, katta sonlar so'z bilan; havolalar, emoji va belgilar o'qilmaydi

## 1.1.0 — 2026-12-06 · Sozlamalar va yangi buyruqlar

- 🛠 **Mac'da bo'sh Sozlamalar tuzatildi.** Sabab topildi: 0.9.1 dan beri tugma chizadigan kodda shrift funksiyasi import qilinmagan edi — Sozlamalar oynasi ochilishi bilan xato berib, bo'sh qolardi. Bunday xatolar endi testda avtomatik ushlanadi
- ⚙️ **Yangi Sozlamalar:** alohida oyna emas, asosiy oyna ichida sahifa — chapda bo'limlar (Umumiy, Ovoz, Tugmalar, AI, Ko'rish, Buyruqlar), guruhlangan kartochkalar, iOS uslubidagi o'chirgichlar, sichqoncha g'ildiragi bilan aylantirish
- 📖 **Buyruqlar sahifasi:** 50+ buyruq toifalar bo'yicha, qidiruv bilan; ▶ bosib darhol sinab ko'rish mumkin
- 🆕 **Yangi buyruqlar:** "Dollar kursi qancha?", "100 dollar necha so'm" (Markaziy bank), "Namoz vaqtlari" (shahringiz bo'yicha), "Musiqani to'xtat" / "Keyingi qo'shiq", "Ekranni yorqinroq qil", "Ovozni 40 foizga qo'y", "Ish stolida Loyiha nomli papka yarat", "Ish stolini ko'rsat", "Oynani yop", "IP manzilim", "Diskda qancha bo'sh joy bor", "Qaysi dastur ko'p xotira yeyapti", "Kompyuter qachondan beri ishlayapti", "Parol yarat", "1 dan 50 gacha tasodifiy son", "Tarjima qil: ...", "Vikipediyada ...", "Xaritada ...", "Xayrli tong" (kunlik xulosa)
- 👁 Ko'rish rejimi sozlamalari: yoqish tugmasi, barmoq-sichqoncha, ishoralar ro'yxati

## 1.0.0 — 2026-12-06 · Aqlli agent

- 🧠 **Vazifani qadam-baqadam bajaradi (local AI kabi):** o'ylaydi → bitta asbob tanlaydi → natijani o'qiydi → keyingi qadam → yakuniy javob (≤8 qadam). Har qanday AI bilan ishlaydi: kompyuterdagi Ollama, ChatGPT, Claude, Gemini. Xavfli qadamlar "Ha" so'raydi, STOP to'xtatadi, har qadam audit jurnaliga yoziladi. Model ishlamasa — oddiy rejimga qaytadi
- 🌐 **Internetdan izlash:** "Internetdan Toshkent aholisi haqida ma'lumot top" — qidiradi, 1-2 sahifani o'qiydi, manbalari bilan javob beradi. Panelda "Internetdan qidirish" ruxsati
- 🧰 **Yangi asboblar:** matnni faylga saqlash (Documents/Zukko, hech qachon ustidan yozmaydi), nusxa olish, istalgan o'rnatilgan dasturni ochish ("Spotify'ni och"), "Soat 17:30 da suv ichishni eslat", murakkab hisob ("hisobla (12.5*4)^2/3", sqrt, sin, log)
- 💻 **Bir bosishda kompyuterdagi AI:** Sozlamalar → AI → "Bir bosishda o'rnatish": Ollama'ni topadi, ishga tushiradi, RAM'ga mos kichik modelni yuklaydi (1–2 GB). Zukko'ning o'zi yengilligicha qoladi — model alohida, ixtiyoriy
- 🔇 **O'z gapini buyruq deb o'ylamaydi:** gapirib bo'lgandan keyin ham mikrofonda qolgan "dumi" tashlanadi, o'z gaplari noaniq (buzilgan) eshitilsa ham taniladi
- 👂 **Yaxshiroq eshitadi:** Vosk bir nechta variant beradi — Zukko ma'noli (bajarsa bo'ladigan) variantni tanlaydi; past ovozli mikrofonlar uchun avtomatik kuchaytirish
- 🖐 **Ko'rish rejimi (Zukko Vision):** "Ko'rish rejimini yoq" yoki orb menyusi → kamera oynasi JARVIS uslubida: yuz to'ri (478 nuqta) va qo'l skeleti. Ishoralar: ✌ ikki barmoq — tinglaydi, ✋ kaft — to'xtatadi, bosh barmoq yuqoriga/pastga — ha/yo'q, ☝ ko'rsatkich barmoq — sichqoncha, chimdish — bosish; qaytib kelsangiz salomlashadi. Hammasi kompyuterda (MediaPipe), hech narsa yozilmaydi/yuborilmaydi, yoqilmaguncha xotira sarflamaydi. Yuzni *aniqlaydi*, kimligingizni *tanimaydi*. Windows 7 versiyasida yo'q
- ⚡ **Javob tezroq eshitiladi:** ovoz endi gap-gap qilib tayyorlanadi — birinchi gap tayyor bo'lishi bilan o'qiy boshlaydi (avval butun javob tayyor bo'lishini kutardi). Ilgari aytilgan gaplar keshdan darhol o'qiladi; tabiiy ovoz 3.5 soniyada kelmasa, oflayn ovoz darhol gapiradi
- 💬 **Subtitrlar:** aytganingiz Zukko logosi tagida katta, qalin, konturli harflarda ko'rinadi — qorong'i rejimda oq matn qora chiziq bilan, yorug' rejimda qora matn oq chiziq bilan (Sozlamalar → Umumiy'da o'zgartiriladi)

## 0.9.2 — 2026-12-05

- 🔤 **Shriftlar qayta qilindi:** avval hamma joyda Windows shrifti (Segoe UI) yozilgan edi — Mac'da u yo'q, shuning uchun tasodifiy xunuk shrift chiqardi. Endi har tizimning o'z shrifti: Mac'da **SF Pro** (Apple'ning tizim shrifti) va SF Mono, Windows'da Segoe UI va Consolas, Linux'da Inter/Noto Sans
- 📏 Bitta o'lchamlar tizimi (caption · small · body · lead · title · display) — hamma oynada izchil
- 👆 Tugmalar bosilganda to'qroq bo'ladi (bosish hissi), faqat tugma ustida qo'yib yuborilganda ishlaydi
- 🛰 HUD Windows'da dasturlar orqasida turadi; Linux'da standart o'chiq (shaffoflik yo'q)

## 0.9.0 — 2026-12-05 · HUD

- 🛰 **JARVIS uslubidagi HUD** ekran burchaklarida: chap tepada `Z . U . K . K . O .`, tizim va rejim; o'ng tepada katta soat va sana; chap pastda "Tizim ko'rsatkichlari" (protsessor, xotira); o'ng pastda holatga qarab aylanadigan skaner halqasi. Mac'da ish stoli qatlamida (dasturlar orqasida, sichqonchaga xalaqit bermaydi)
- ⚛️ **Arc-reactor shar:** tinch turganda segmentli halqa sekin aylanadi
- ⚙️ Sozlamalar → Umumiy: "Ekran burchaklarida HUD" yoqish/o'chirish

## 0.8.0 — 2026-12-05 · Zukko OS

- 🔐 **Accessibility ruxsati har safar so'ralmaydi.** Faqat Sozlamalar → Tugmalar'dagi "Ruxsat berish" tugmasi bilan, bir marta
- 🗣 **Gapini bo'lish (barge-in):** Zukko gapirayotganda "Zukko, ..." desangiz, "to'xta" desangiz, yozsangiz yoki tugmani bossangiz — darhol jim bo'lib, yangi buyruqni bajaradi. O'z ovozini "eshitib" qolmasligi uchun filtr bor
- 🧰 **Asboblar ro'yxati:** har bir amalning xavf darajasi va ruxsati bor; AI faqat ro'yxatdagi asboblarni chaqira oladi, argumentlar tekshiriladi; har bir amal `~/.zukko/audit.log` ga yoziladi
- 🧠 **AI agent:** murakkab so'rovni qadamlarga bo'ladi (≤6), rejani ko'rsatadi, xavfli yoki uzun rejalar uchun "Ha" so'raydi, bajaradi va natijani tekshirib yakuniy javob beradi. STOP bilan to'xtatiladi
- 📂 **Yangi buyruqlar:** "Yuklamalardagi eng katta 3 ta fayl", "Yuklamalarda nima bor", "Ikkinchisini och", "Referat faylini o'qib ber" (txt, md, pdf, docx), "Tizim holati", "Ekranda nima bor?" (faqat so'raganda, AI orqali)
- 🖥 **Zukko OS paneli:** yadro holati, protsessor/xotira/disk/batareya, ruxsatlar (fayllar, ekran, tizim, sinov rejimi), qizil TO'XTATISH tugmasi, xotirani ko'rish/o'chirish/eksport, faollik jurnali
- 🔔 **O'zi ogohlantiradi:** batareya ≤15% yoki diskda <3 GB qolsa; kuniga bir marta ertalab/kechqurun salomlashadi
- 📐 `ARCHITECTURE.md`: sxema, ma'lumot oqimi, ishonch chegaralari, ruxsatlar jadvali, xavf modeli, imkoniyatlar holati

## 0.7.0 — 2026-12-05

- 🛡 **Mac'da barqarorlik:** "quit unexpectedly" ning ehtimoliy sababi — global tugmalar kutubxonasi Mac'da fon oqimida ishlab, ilovani yiqitardi. Endi Mac'da tugmalar macOS'ning o'z vositasi (AppKit) bilan asosiy oqimda ishlaydi. macOS shisha effekti standart holatda o'chiq
- 🩺 **Xavfsiz rejim va xatolar jurnali:** Zukko kutilmaganda yopilsa, keyingi safar xavfsiz rejimda ochiladi; har qanday xato `~/.zukko/zukko.log` ga yoziladi
- 🔍 **Retina tiniqligi:** Mac'da butun ilova endi to'liq aniqlikda chiziladi (avval ikki baravar past aniqlikda — xira edi)
- 🧩 **Dock ikonkasi:** Apple standartidagi o'lchamda (chetlarida joy bilan) va tiniq
- 🔄 **Yangilash va o'rnatish Terminal'siz:** Zukko o'zini o'zi o'rnatadi/yangilaydi — endi "bash/Terminal" ruxsati so'ralmaydi
- 🧠 **Yanada yaxshi tushunish:** "app yordan" → yordam, "iltimos soat nechi", "bro latifa aytchi", "sozlamalani och" — ortiqcha so'zlar va noto'g'ri eshitilgan so'zlar kechiriladi
- 💾 **Xotira:** "Ismim Behruz", "Men Samarqandda yashayman", "Men haqimda nima bilasan?", "...ni unut". Ism bilan salomlashadi, ob-havo shahringizni o'zi biladi, AI suhbati qayta ochilganda ham davom etadi. Hammasi faqat kompyuteringizda
- 🎨 Ranglar yangilandi (o'qilishi tekshirilgan kontrast)

## 0.6.0 — 2026-12-05

- 🔮 **Shar qaytadan chizildi:** endi vektor bilan — Mac'da ko'rinadi, Retina ekranda tiniq. Shisha ko'rinishi (yorug' yuqori qism, ingichka chegara, turkuaz yog'du) va Mac'da haqiqiy macOS "frosted glass" xiralashtirish effekti
- 💬 Javob kartochkasi: tepasida Zukko logosi va ismi, yumaloq tugmalar, chiroyli yozish maydoni
- 🟢 **Hamma joy yumaloq:** tugmalar, yozish maydonlari, progress chiziqlari, sozlamalar
- 🗨 **Yangi chat oynasi:** iMessage'dek yumaloq pufakchalar, dumaloq mikrofon va yuborish tugmalari
- 🪟 Yangilanish va sozlamalar oynalari shar rejimida ham ko'rinadi (avval yashirin qolishi mumkin edi)

## 0.5.0 — 2026-12-05

- 👂 **Doim eshitib turmaydi:** faqat "Zukko" deganingizdan keyingi gapni oladi. Yoki "Faqat tugma bilan" rejimi — tugmani bosmaguningizcha hech narsa qabul qilinmaydi
- ⌨️ **Global tugmalar** (istalgan dasturda ishlaydi): `Ctrl+Alt+Z` — ovoz rejimi, `Ctrl+Alt+X` — yozish rejimi. Sozlamalardan o'zingizga moslab o'zgartiring (tugmalarni bosib yozib olinadi)
- 🤖 **ChatGPT, Claude, Gemini, Ollama va boshqalar** (OpenRouter, Groq, DeepSeek...): "Claude'dan so'ra: ...", "ChatGPT'ga ayt ...", "ask Gemini to ..." — vazifa orqa fonda bajariladi, tayyor bo'lganda Zukko aytadi va bildirishnoma chiqaradi
- ⚙️ **Sozlamalar oynasi:** til, ko'rinish (shar/oyna), shar joyi, animatsiya, yangilanish, shahar, tinglash rejimi, ovoz sifati, Sardor/Madina, tezlik, tugmalar, AI kalitlari va modellari. Mac'da ⌘, bilan ham ochiladi
- 🗣 "Sozlamalarni och" buyrug'i

## 0.4.0 — 2026-12-05

- 🔮 **Zukko Orb:** tepada (notch tagida) yoki pastda kichkina shisha shar. Tinch turganda "nafas oladi", tinglaganda ovozingizga qarab to'lqinlanadi, o'ylaganda oltin halqa aylanadi, gapirganda to'lqinlar jonlanadi
- 💬 Javob kichkina shisha kartochkada chiqadi, ichida yozish maydoni bor. ⤢ tugmasi to'liq oynani ochadi, "Kichraytirish" yana sharga qaytaradi
- 🖱 Sharni bosing — tinglaydi; ikki marta bosing — chat; o'ng tugma — menyu (tepada/pastda, chiqish); yon tomonga suring — joyini o'zgartiradi
- 🗣 **Tabiiy o'zbek ovozi** (Sardor / Madina) internet bo'lsa; internetsiz — oflayn ovoz. Faqat javob matni yuboriladi, mikrofoningiz hech qachon
- 🧠 **Yaxshiroq tushunish:** kundalik va ruscha aralash gaplar ("brauzerni otkroy", "pogoda qanaqa", "gromche"), "musiqa qo'y"; AI ulangan bo'lsa noto'g'ri eshitilgan gaplarni ham buyruqqa aylantiradi
- 📦 **Bir tugmada o'rnatish (Mac):** disk obrazidan ochilsa, o'zi Applications'ga o'rnatadi; keyin disk obrazini chiqaradi (eject) va yuklangan faylni Bin'ga tashlaydi. Windows'da o'rnatuvchi fayl Recycle Bin'ga tushadi

## 0.3.0 — 2026-12-05

- 🔄 **Ilova ichida yangilash:** Zukko yangi versiya chiqqanini o'zi tekshiradi, "Yangilaymi?" deb so'raydi va bir tugmada yuklab, o'rnatib, qayta ochiladi
- 🗣 "Yangilanish bormi?" / "Check for updates" buyrug'i
- ⏭ "Bu versiyani o'tkazish" tugmasi
- 📝 GitHub Releases'da o'zgarishlar ro'yxati avtomatik chiqadi

## 0.2.2 — 2026-12-05

- 🔐 Mac: model yuklashdagi `CERTIFICATE_VERIFY_FAILED` xatosi tuzatildi
- 🌐 Model yuklanmasa: "Brauzerda yuklab olish" va "tekshir" tugmalari (Terminal kerak emas)
- 🔊 Mac: ovoz dasturi (espeak-ng) ilova ichiga qo'shildi, `brew` kerak emas
- ✍️ Apple Developer imzosi uchun tayyorgarlik: sertifikat qo'shilsa, Mac ogohlantirishsiz ochiladi

## 0.2.1 — 2026-12-05

- 👋 **Birinchi ishga tushirishda yo'riqnoma:** til tanlash, mikrofonni sinash (ruxsat bo'yicha yordam bilan), modelni yuklash, ovozni sinash, qanday ishlatish
- 🍎 Mac: chiroyli "Applications'ga sudrang" oynasi, mikrofon ruxsati so'rovi, M1–M5 uchun aniq nom
- 🪟 Windows: Zukko dizaynidagi o'rnatuvchi, o'zbekcha xush kelibsiz sahifasi
- 🎨 Tugmalar Mac'da ham to'g'ri ko'rinadi

## 0.2.0 — 2026-12-05

- 🇬🇧 **English tili** sozlamalarda (oynaning yuqori o'ng burchagi). O'zbek tili asosiy bo'lib qoladi
- 📂 **Fayl va papkalar:** "referat faylini top", "yuklamalar papkasini och", "oxirgi fayllar"
- 🔋 Batareya: "batareya necha foiz"
- ✍️ **Xatolarni tushunish:** noto'g'ri eshitilgan yoki xato yozilgan so'zlarni tuzatadi ("kalkulatrni och" → Kalkulyator)
- 🧠 **Ixtiyoriy AI miya:** lokal (Ollama) yoki bulutli (OpenAI-ga mos API, Claude) — oddiy buyruqlardan tashqari savollar uchun
- ⬆️ Oxirgi yozgan buyruqni qaytarish uchun `↑` tugmasi

## 0.1.0 — 2026-12-05

Birinchi versiya! 🎉

- Oflayn o'zbek nutqini tanish (Vosk) va ovozli javob (espeak-ng)
- "Zukko" uyg'otish so'zi, **● Gapiring** tugmasi va `Ctrl + Space`
- 25+ buyruq: vaqt, sana, saytlar, dasturlar, Google va YouTube qidiruvi, taymer, eslatmalar, ovoz, skrinshot, qulflash, o'chirish, ob-havo, hisob-kitob, latifalar
- Lotin va kirill yozuvi, o'zbekcha sonlar
- Windows (.exe), macOS (.dmg), Linux (.deb, .AppImage) o'rnatuvchilari
