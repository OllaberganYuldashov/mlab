# M13. Ierarxik klasterlash — test banki kaliti (o'qituvchi uchun, public repoga qo'yilmaydi)

Savollar: 25. O'quv natijalari: N1 — agglomerativ algoritm qadamlarini bajarish; N2 — linkage usullari farqi va hisoblash; N3 — dendrogrammani o'qish va kesish; N4 — AgglomerativeClustering natijasini baholash; N5 — qo'llash chegaralari va usul tanlash.

Bloom darajasi: E — eslash, T — tushunish, Q — qo'llash, A — tahlil.

Bloom taqsimoti: {'E': 4, 'Q': 8, 'T': 8, 'A': 5}.

1. [E, N1] Agglomerativ ierarxik klasterlash qaysi holatdan boshlanadi?
   To'g'ri: A) Har bir nuqta alohida klaster hisoblanadi
   Izoh: Ikkinchi distraktor bo'luvchi (divisive) usul, uchinchisi k-means, to'rtinchisi DBSCAN g'oyasi.

2. [Q, N1] 50 ta nuqtadan agglomerativ klasterlash bitta klaster qolguncha necha marta birlashtirish bajaradi?
   To'g'ri: D) 49
   Izoh: Har birlashish klasterlar sonini bittaga kamaytiradi. 1225 = 50·49/2 juftliklar soni.

3. [T, N1] Bir xil ma'lumot va sozlamada agglomerativ klasterlash ikki marta ishga tushirildi. Natijalar haqida nima deyish mumkin?
   To'g'ri: C) Aynan bir xil chiqadi, algoritmda tasodif yo'q
   Izoh: Tasodifiy boshlang'ich markazlarga bog'liqlik k-means ga xos.

4. [Q, N1] SciPy linkage natijasida 6 ta nuqta uchun Z ning bir qatori [2, 7, 3.5, 4]. Bu qator nimani bildiradi?
   To'g'ri: C) 2-nuqta va 7-klaster 3.5 balandlikda birlashib, 4 nuqtali klaster hosil qildi
   Izoh: 6 ta nuqta 0..5 raqamlanadi, yangi klasterlar 6, 7, ... Oxirgi son yangi klasterdagi nuqtalar soni.

5. [E, N2] Single linkage ikki klaster orasidagi masofani qanday aniqlaydi?
   To'g'ri: B) Ikki klasterning eng yaqin ikki nuqtasi orasidagi masofa
   Izoh: Distraktorlar mos ravishda complete, average va ward ta'riflari.

6. [E, N2] Ward linkage har qadamda qaysi juftlikni birlashtiradi?
   To'g'ri: C) Birlashganda klaster ichidagi SSE (inertia) eng kam oshadigan juftlikni
   Izoh: Oxirgi distraktor complete linkage qoidasi.

7. [Q, N2] Bitta belgili 1, 4, 5, 11 nuqtalarga complete linkage qo'llandi. Birlashish balandliklari qanday chiqadi?
   To'g'ri: D) 1, 4, 10
   Izoh: Avval 4 va 5 (1). Keyin max(|1−4|, |1−5|) = 4. Oxiri max(10, 7, 6) = 10. 1, 3, 6 — single, 1, 3.5, 7.67 — average.

8. [Q, N2] P = {0, 4} va Q = {7, 9} klasterlari (bitta belgili nuqtalar) uchun average linkage masofasi qancha?
   To'g'ri: A) 6
   Izoh: Juftliklar 7, 9, 3, 5, o'rtachasi 6. 3 — single, 9 — complete.

9. [Q, N2] {0, 2} va {6} klasterlari birlashganda ward bo'yicha SSE qanchaga oshadi? ΔSSE = (|P|·|Q| / (|P|+|Q|)) · ‖μP − μQ‖²
   To'g'ri: B) 16.67
   Izoh: μP = 1, μQ = 6, koeffitsiyent 2·1/3. 25 — koeffitsiyentsiz, 18.67 — birlashgan klasterning to'liq SSE si (oshishi emas).

10. [A, N2] Ikki zich guruh orasida bir nechta siyrak "ko'prik" nuqtalar bor. Qaysi linkage ularni bitta klasterga qo'shib yuborishga eng moyil?
   To'g'ri: D) single
   Izoh: Single faqat eng yaqin juftlikka qaraydi, ko'prik nuqtalar zanjir bo'lib guruhlarni ulaydi.

11. [T, N2] Nega complete linkage chetlanuvchi nuqtalarga sezgir?
   To'g'ri: D) Klasterdagi bitta uzoq nuqta uning boshqa klasterlarga masofasini oshirib yuboradi
   Izoh: Complete eng uzoq juftlikni oladi, shuning uchun bitta uzoq nuqta hal qiluvchi bo'ladi.

12. [T, N2] AgglomerativeClustering(linkage="ward", metric="manhattan") nega ishlamaydi?
   To'g'ri: A) Ward kvadratik og'ishlarga tayanadi va faqat Evklid masofasi bilan aniqlangan
   Izoh: ΔSSE formulasi markazlar orasidagi Evklid masofasi kvadratidan iborat.

13. [E, N3] Dendrogrammada ikki shoxni ulovchi gorizontal chiziqning balandligi nimani bildiradi?
   To'g'ri: C) Shu ikki klaster birlashgan masofani
   Izoh: Nuqtalar soni Z ning to'rtinchi ustunida, balandlik uchinchisida.

14. [T, N3] Dendrogrammani balandroq joydan gorizontal kesish qanday natija beradi?
   To'g'ri: B) Kamroq va kattaroq klasterlar
   Izoh: Yuqorida ko'proq birlashish bajarilgan bo'ladi, chiziq kamroq shoxni kesadi.

15. [Q, N3] Oxirgi beshta birlashish balandligi 2.0, 2.3, 5.9, 6.4, 7.0. Eng katta sakrash joyidan kesilsa nechta klaster olinadi?
   To'g'ri: C) 4
   Izoh: Eng katta sakrash 2.3 → 5.9. Undan keyingi uchta birlashish bajarilmaydi: 1 + 3 = 4 klaster.

16. [T, N3] fcluster(Z, t=3, criterion="maxclust") nima qaytaradi?
   To'g'ri: A) Ko'pi bilan 3 ta klasterga bo'linganda har nuqtaning klaster raqamini
   Izoh: Balandlik bo'yicha kesish criterion="distance" bilan bo'ladi.

17. [A, N3] Dendrogrammada oxirgi birlashish balandligi 40, undan oldingisi 4. Bundan qanday xulosa chiqadi?
   To'g'ri: A) Ma'lumotda bir-biridan uzoq ikki aniq guruh bor
   Izoh: Juda katta oxirgi sakrash ikki guruhni majburan qo'shilganini ko'rsatadi. Bitta chetlanuvchi bo'lishi ham mumkin, buni o'lchamlar aytadi, balandlikning o'zi emas.

18. [Q, N4] model = AgglomerativeClustering(n_clusters=None, distance_threshold=20).fit(X) dan keyin topilgan klasterlar soni qayerda saqlanadi?
   To'g'ri: B) model.n_clusters_
   Izoh: n_clusters parametri None bo'lib qoladi. children_ uzunligi birlashishlar soni (n − 1).

19. [T, N4] AgglomerativeClustering ni o'qitgandan so'ng model.predict(X_new) chaqirildi. Nima bo'ladi?
   To'g'ri: A) Xato chiqadi, bu sinfda predict metodi yo'q
   Izoh: Yangi nuqta daraxtni o'zgartirishi mumkin, shuning uchun faqat fit_predict bor.

20. [T, N4] Wine klasterlari crosstab da tekshirilganda 2-klaster asosan class_0 ga to'g'ri keldi. Bu xatomi?
   To'g'ri: D) Yo'q, klaster raqamlari ixtiyoriy va nav nomlari bilan bog'liq emas
   Izoh: Algoritm yorliqni ko'rmaydi, raqamlarni o'zi beradi. Crosstab hech narsani qayta raqamlamaydi.

21. [A, N4] Wine da n_clusters=3 bilan single linkage silhouette 0.183, average 0.158 berdi, ikkalasining o'lchamlari [174, 3, 1]. To'g'ri xulosa qaysi?
   To'g'ri: A) Ikkalasi ham foydali bo'linish bermagan
   Izoh: Ward shu ma'lumotda [64, 58, 56] beradi. Silhouette ni o'lchamlar bilan birga o'qish kerak.

22. [A, N4] Ikki yarim oy shaklidagi ma'lumotda single linkage guruhlarni 100% to'g'ri ajratdi, lekin uning silhouette bahosi complete nikidan past. Nega?
   To'g'ri: B) Silhouette yumaloq klasterlarni afzal ko'radi, yarim oylar esa egri
   Izoh: Yarim oyning ikki uchidagi nuqtalar uzoq, boshqa oyga yaqin, shuning uchun ularning a qiymati katta.

23. [T, N5] Nega ierarxik klasterlashdan oldin belgilar standartlashtiriladi?
   To'g'ri: C) Masofalar katta birlikdagi belgi tomonidan belgilanib qolmasligi uchun
   Izoh: Wine da proline yuzlab birlikda, qolganlari birliklar atrofida.

24. [Q, N5] 1 000 ta nuqta uchun agglomerativ klasterlash nechta juftlik masofasini saqlaydi?
   To'g'ri: B) 499 500
   Izoh: n(n − 1)/2. 999 000 — har juftlikni ikki marta sanash, 999 — birlashishlar soni.

25. [A, N5] Bank 400 000 mijozni segmentlarga ajratmoqchi, segmentlar soni taxminan ma'lum va ular yumaloq. Qaysi tanlov eng o'rinli?
   To'g'ri: D) k-means yoki MiniBatchKMeans
   Izoh: 400 000 qatorda juftlik masofalari yuzlab GB xotira talab qiladi. Dendrogrammani ham shu sababli qurib bo'lmaydi.
