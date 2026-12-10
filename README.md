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

Xabar, havola va fayl almashish mavjud. Papka fayllari alohida yuboriladi; papka tuzilmasi avtomatik tiklanmaydi. Sessiya va xabarlar RAMda. Yuklash limiti 256 MB; umumiy disk kvotasi yo‘q.

Ekran faqat foydalanuvchi tugmani bosib brauzer ruxsatini berganda ulashiladi. Yashirin kuzatuv yoki masofadan boshqarish yo‘q. EXE fayllari raqamli imzolanmagan. Flask/Werkzeug serveri kichik nazoratli LAN uchun; ko‘p kompyuterli sinf sinovi alohida bajarilishi kerak.
