# Ustoz LAN

Teacher va Student uchun Windows dasturi. Teacher bir marta umumiy sinf parolini belgilaydi. Student shu parol orqali Teacherni avtomatik topadi; IP yozish kerak emas.

## O‘rnatish

1. `installers/UstozLAN-Teacher-Setup.exe` ni o‘qituvchi kompyuteriga administrator sifatida o‘rnating.
2. Teacher dasturini odatdagi o‘qituvchi Windows hisobida oching. 2–6 belgilik umumiy kodni ikki marta kiriting. Raqamlar va harflar qabul qilinadi. Teacher oynasini ochiq qoldiring.
3. `installers/UstozLAN-Student-Setup.exe` ni o‘quvchi kompyuterlariga administrator sifatida o‘rnating. Student dasturida umumiy parolni kiriting.
4. Student Teacherni qidiradi, sertifikatini tekshiradi va brauzerni ochadi. Kompyuter nomi bilan avtomatik kiradi; parol faqat dastur boshida bir marta kiritiladi.
5. Teacher oynasidagi tugma boshqaruv sahifasini ochadi. Teacher kirish kodi shu oynada ko‘rinadi va har ishga tushganda yangilanadi. Umumiy sinf paroli esa saqlanadi.

Avvalgi versiya sozlamalari mavjud bo‘lsa, yangilangan Teacher birinchi ochilishda 2–6 belgilik yangi kodni so‘raydi. Student dasturida ham shu yangi koddan foydalaning. Teacherning vaqtinchalik boshqaruv kodi 6 belgidan iborat.

Barcha kompyuterlar bir LAN/Wi-Fi tarmog‘ida, Windows tarmoq turi **Private** bo‘lishi kerak. Teacher o‘rnatgichi faqat Private tarmoq uchun TCP 8765 va UDP 38765 firewall qoidalarini yaratadi. Routerdagi client/AP isolation yoki alohida VLAN avtomatik qidiruvga to‘sqinlik qilishi mumkin.

Teacher va Student brauzer bilan vaqtinchalik localhost ko‘prigi orqali ishlaydi; ko‘prikning Teacher bilan aloqasi sertifikati tekshirilgan TLS orqali o‘tadi. Dastur oynalari ochiq turishi kerak. Dastur tugmasi orqali ochilganda sertifikat ogohlantirishi chiqmaydi.

## Sinf ekranlari va faoliyat

Student dasturi oynasida **Ekran va faoliyatni ulashish** tugmasini bosing va tasdiqlang. Oynada ulashish holati va **Ulashishni to‘xtatish** tugmasi doim mavjud. Dastur avtomatik yoki yashirin kuzatuvni boshlamaydi.

Teacher sahifasidagi **Sinf ekranlari** bo‘limida har bir ulangan Student alohida kartochkada ko‘rinadi. Asosiy monitor ekrani taxminan har 2 soniyada yangilanadi. Kartochka ustiga kursor olib borsangiz, faol dastur nomi (masalan, `chrome.exe`), oyna sarlavhasi, mavjud bo‘lsa faol sahifa havolasi va oxirgi 6 faoliyat yozuvi chiqadi. Kartochkani bosing yoki klaviaturada Enter bosing — katta ko‘rinish ochiladi. Faoliyat taxminan har 2 soniyada olinadi; juda tez ochilib yopilgan oynalar qayd etilmasligi mumkin.

Ekran tasvirlari diskka yozilmaydi. Har bir Student sessiyasi uchun oxirgi 50 faoliyat o‘zgarishi Teacher RAMida saqlanadi. Bir xil faoliyat takroriy yozuv hosil qilmaydi. Ulashish to‘xtatilganda joriy ekran va faoliyat uzatilmaydi; avvalgi qisqa faoliyat ro‘yxati Teacher sessiyasi davomida qoladi. Aloqa uzilsa, eskirgan tasvir 5 soniyadan, faoliyat 8 soniyadan keyin jonli deb ko‘rsatilmaydi. Boshqa Student’lar bu ma’lumotlarni ko‘ra olmaydi.

### Chrome yoki Edge’da aniq havolani ulashish

1. Student kompyuterida `chrome://extensions` yoki `edge://extensions` sahifasini oching va **Developer mode** ni yoqing.
2. **Load unpacked** orqali loyiha ichidagi `browser-extension` papkasini tanlang. O‘rnatilgan nusxada bu papka Student dasturining Program Files ichidagi katalogida bo‘ladi.
3. Student oynasida **Brauzer kengaytmasi uchun tokenni nusxalash** tugmasini bosing.
4. Brauzerdagi Ustoz LAN kengaytmasini oching, tokenni joylang va **Ulash** ni bosing. So‘ng veb-sahifaga o‘ting.
5. Student’da ekran ulashishni yoqing. Kengaytmaning `ON` belgisi faol havola yuborilayotganini bildiradi; holat davriy yangilanadi. Student qayta ishga tushirilganda yangi tokenni kengaytmaga joylang.

Kengaytma faqat fokusdagi brauzerning faol sahifa manzilini yuboradi; inkognito oynalari, sahifa tarkibi va brauzerning avvalgi tarixi olinmaydi. URL ichidagi login/parol, so‘rov parametrlari va `#fragment` yuborilmaydi. Kengaytmasiz ekran, dastur va oyna sarlavhasi ishlaydi, aniq URL o‘rnida kengaytmani ulash xabari ko‘rinadi. Ushbu kengaytma Chrome/Edge uchun tayyorlangan; Firefox qo‘llanmaydi.

Kengaytma Student bilan faqat `127.0.0.1:38766` orqali va alohida tasodifiy token bilan gaplashadi; bu port uchun LAN firewall qoidasi ochilmaydi. Student’da ulashish o‘chirilganida havola qabul qilinmaydi.

## Kamera tasvirini ko‘rish

Student brauzer sahifasidagi **📷 Kamerani ulashish** bo‘limida o‘quvchi ism-familiyasini kiritib saqlashi mumkin. Bu o‘quvchi kiritgan ism sifatida ko‘rsatiladi; shaxs avtomatik tasdiqlanmaydi. Yuzni tanish, yuzlarni solishtirish va biometrik ma’lumotlar bazasi mavjud emas.

O‘quvchi **Kamerani ulashish** tugmasini bosib, brauzer kamera ruxsatini bergach, mahalliy ko‘rinish va ulashish holati chiqadi. Teacher kartochkasidagi **📷 Kamera** tugmasi faollashadi. Uni bosganda kamera tasviri va kiritilgan ism ko‘rinadi. Tasvir taxminan har 2 soniyada yangilanadi, ovoz uzatilmaydi, suratlar diskka yozilmaydi.

**Kamerani to‘xtatish** kamera treklarini yopadi va serverdagi oxirgi tasvirni o‘chiradi. Sahifa yopilganda kamera ham to‘xtaydi. Aloqa uzilsa, eski tasvir 5 soniyadan keyin ko‘rsatilmaydi. Teacher kamerani masofadan yoqa olmaydi, boshqa Student’lar kamera tasvirini ko‘ra olmaydi. Har bir ulashish uchun alohida vaqtinchalik token ishlatiladi; to‘xtatilgan kamera uchun kechikib kelgan so‘rovlar rad etiladi.

Brauzer sahifasini Student dasturidagi **Sinfni ochish** tugmasi orqali oching: kamera uchun localhost yoki HTTPS talab qilinadi. Kamera bo‘lmasa yoki ruxsat berilmasa, sahifada sabab ko‘rsatiladi.

## O‘chirish himoyasi

O‘rnatish va olib tashlash Windows administrator ruxsatini talab qiladi. Dastur Program Files ichiga o‘rnatiladi. O‘quvchilarga **Standard user** hisobini bering va administrator parolini bermang. Sinf paroli Windows administrator parolidan boshqa bo‘lsin.

Administrator dasturni olib tashlay oladi. Dastur oynasini yopish yoki jarayonni to‘xtatish bloklanmaydi. O‘chirishga alohida sinf paroli so‘ralmaydi: himoya Windows administrator hisobiga tayanadi. Avtomatik yuklanish va Windows xizmati bu versiyada yo‘q.

Teacher boshqaruviga faqat localhost orqali va alohida vaqtinchalik kod bilan kiriladi. Student paroli Teacher huquqini bermaydi. Login urinishlari bir manzil uchun daqiqasiga 5 ta bilan cheklangan, boshqa saytdan POST so‘rovlari bloklanadi. Discovery javobi paroldan hosil qilingan HMAC bilan tasdiqlanadi. Umumiy parolni biladigan foydalanuvchi ishonchli sinf a’zosi hisoblanadi; bu alohida qurilma sertifikatlari bilan ro‘yxatga olish emas.

Teacher sozlamalari, shaxsiy TLS kaliti va fayllar `%LOCALAPPDATA%\UstozLAN` ichida. Bu Windows hisobini o‘quvchilarga bermang. Parolni almashtirish: Teacherni yoping, shu katalogdagi `teacher.json` ni o‘chiring va qayta oching. Fayllar o‘chmaydi. Parolning o‘zi diskka yozilmaydi, lekin discovery kaliti maxfiy hisoblanadi.

## Yig‘ish va tekshirish

Python 3.11+ va Inno Setup 6 bilan:

```powershell
powershell -ExecutionPolicy Bypass -File .\BUILD.ps1
python -m unittest -v
```

EXE fayllari `dist`, o‘rnatgichlar `installers` katalogida. O‘rnatilgan nusxalar Python yoki internet talab qilmaydi. Ishlab chiqishda `START_TEACHER.bat` va `START_STUDENT.bat` ishlatiladi; ular Python paketlarini yuklaydi, firewall qoidalarini yaratmaydi.

Brauzer interfeysi testini ham bajarish uchun ixtiyoriy `playwright` paketini va Chromium’ni o‘rnating: `python -m pip install playwright`, so‘ng `python -m playwright install chromium`. Ular bo‘lmasa brauzer testi o‘tkazib yuboriladi; qolgan server va agent testlari bajariladi.

Xabar, havola va fayl almashish mavjud. Papka fayllari alohida yuboriladi; papka tuzilmasi avtomatik tiklanmaydi. Sessiya va xabarlar RAMda. Yuklash limiti 256 MB; umumiy disk kvotasi yo‘q.

Ekran Student dasturidagi tasdiq bilan yoki alohida brauzer ekran tanlash ruxsati bilan ulashiladi. Masofadan sichqoncha/klaviatura boshqarish yo‘q. EXE fayllari raqamli imzolanmagan. Flask/Werkzeug serveri kichik nazoratli LAN uchun; ko‘p kompyuterli sinf sinovi alohida bajarilishi kerak.
