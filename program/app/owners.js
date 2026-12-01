"use strict";
/* Собственники: частные объявления Otodom с оценкой «кому агент нужнее», скрипт звонка и статусы.
   Подключается после clients.js. */

const OW_L = {
ru: {
  m_owners: "Собственники",
  ow_f_calls: "Перезвоны", cl_sub: "Вставь ссылку с Otodom, можно сразу с телефоном и «в пятницу перезвонить». Утром в нужный день придёт напоминание.",
  cl_ph: "Ссылка на объявление, телефон и заметка, например: https://www.otodom.pl/… tel 535 016 721 в пятницу перезвонить",
  cl_add: "Добавить", cl_empty_t: "Перезвонов пока нет", cl_empty_d: "Вставь ссылку и напиши, когда перезвонить. Номер и квартиру подтяну сам:", cl_ex: ["…ID4D1uR 535 016 721 завтра", "…ID4DGdT в пятницу, хочет 50%", "…ID4Cx9a через 3 дня"], cl_adding: "Открываю объявление…", cl_find: "Номер телефона или улица", cl_empty: "Пока пусто. Вставь ссылку выше, как в канал «Перезвоны».",
  cl_sec_today: "Сегодня", cl_sec_later: "Позже", cl_sec_nodate: "Без даты", cl_sec_done: "Сделано",
  cl_today: "сегодня", cl_tomorrow: "завтра", cl_overdue: "с {d}", cl_no_phone: "нет телефона", cl_no_title: "Без названия",
  cl_phone: "Телефон", cl_note: "Заметка", cl_when: "Перезвонить:", cl_w_today: "Сегодня", cl_w_tomorrow: "Завтра", cl_w_fri: "Пятница", cl_w_week: "Через неделю", cl_w_none: "Без даты",
  cl_done: "Позвонил ✓", cl_reopen: "Вернуть", cl_copy_phone: "Копировать номер", cl_delete: "Удалить", cl_to_calls: "В перезвоны", cl_added: "Добавлено в «Перезвоны»",
  ow_title: "Собственники", ow_sub: "Частные объявления Otodom по 18 районам и OLX по всей Варшаве. Сверху те, кому агент нужнее всего. Обновляется раз в день, пока программа открыта.",
  ow_last: "проверено {d}", ow_refresh: "Обновить сейчас", ow_running: "Собираю районы: {n} из {t}…", ow_reading: "Читаю объявления: {n} из {t}…", ow_olx_run: "Собираю OLX: {n} из {t}…", sms_title: "SMS собственнику", st_calls: "звонков за неделю", st_agreed: "согласились", st_refused: "отказ", st_nocall: "не дозвонился", st_best: "Лучше всего идут:", st_of: "{a} из {n}", sms_k_miss: "Не дозвонился", sms_k_after: "После разговора", sms_k_photo: "Прислать фото", sms_copy: "Скопировать SMS", sms_hint: "С адресом и ценой, на языке из списка «Язык текстов». Скопируй и отправь со своего телефона.", ow_open_olx: "Открыть на OLX", ow_src_all: "Otodom и OLX", ow_src_oto: "Только Otodom", ow_src_olx: "Только OLX",
  ow_empty_t: "Список ещё не собран", ow_empty: "Программа пройдёт по частным объявлениям во всех районах Варшавы (5–10 минут) и отсортирует собственников по шансу на сотрудничество.",
  ow_f_new: "К звонку", ow_f_called: "Звонил", ow_f_agreed: "Согласны", ow_f_refused: "Отказ", ow_f_hidden: "Скрытые",
  ow_all: "Все районы", ow_price_all: "Любая цена", ow_price_to: "до {n} zł", ow_price_from: "от {n} zł", ow_find: "Улица или район", ow_more: "Показать ещё", ow_none: "Здесь пока пусто.",
  ow_open: "Открыть на Otodom", ow_script: "Скрипт звонка", ow_close: "Свернуть",
  ow_s_called: "Поговорил", ow_s_nocall: "Не дозвонился", ow_s_agreed: "Согласен на 50%", ow_s_refused: "Отказ", ow_s_hidden: "Скрыть", ow_s_back: "Вернуть в список",
  ow_note: "Заметка: когда перезвонить, что сказал…", ow_photo: "Обработать фото", ow_photo_ok: "Квартира добавлена в обработку фото",
  ow_name: "Имя в скрипте", ow_tl: "Язык текстов", ow_gone: "снято с сайта",
  ow_hot: "горячий", ow_warm: "тёплый", ow_cold: "холодный",
  ow_saved: "Сохранено", ow_copy: "Копировать скрипт", ow_copied: "Скрипт скопирован",
  ow_obj: "Если возражает",
  ls_title: "Цифры для разговора", ls_days: "На сайте ~{n} дн.: если квартира пустует, это ≈ {x} zł потерянной аренды. Уточни у собственника.", ls_ask: "Срок неизвестен: первым делом спроси, как давно сдаёт.",
  ls_day: "Простой стоит ≈ {d} zł в день и {w} zł в неделю, плюс коммуналка (зимой ~1 000 zł в месяц).", ls_fee: "Комиссия 50% = {f} zł + VAT: это всего {k} дн. простоя.",
  ls_more: "В конце спроси про другие квартиры: когда освобождаются, фото. Позвони за месяц до освобождения, пока их нет на сайтах.",
  ow_fu_week: "Перезвонить через неделю", ow_fu_week_note: "Спросить, сдали ли. Напомнить, сколько уже потеряно, и снова предложить 50%.",
  ow_fu_rented: "Сдал сам, договор до:", ow_fu_rented_note: "Договор заканчивается {d}: предложить клиентов до публикации.", ow_fu_ok: "Напомню в «Перезвонах» {d}",
  w_days: "{n} дн. на сайте", w_old: "объявлению {n} мес., выставлено снова", w_drop: "цену снизили на {n} zł", w_relisted: "перевыставлено",
  w_pushed: "платит за поднятие", w_promoted: "платная реклама", w_above: "дороже рынка на {n}%", w_photos: "всего {n} фото",
  w_agency: "у агентств: {n}", w_agency_maybe: "похоже, у агентств: {n}", ag_maybe: "Похоже, эта квартира есть у агентств: та же улица, этаж и площадь, но фото другие. Сверь по ссылке", ag_title: "Агентства", ag_yes: "С агентствами работает: эта квартира уже есть у агентств", ag_no: "Агентства не хочет: пишет «без посредников»",
  ag_pos: "Пишет, что агенты приветствуются", ag_none: "У агентств эту квартиру не нашли (Otodom и OLX)", ag_unk: "У агентств ещё не искали",
  ag_check: "Найти у агентств", ag_again: "Проверить ещё раз", ag_checking: "Ищу на Otodom и OLX…", ag_err: "Сайт не ответил, попробуй позже",
  ag_photo: "фото совпали", ag_place: "улица, этаж и площадь те же, фото другие", ag_ours: "уже у нас", ag_checked: "проверено {d}",
  ag_note: "Копия у агентства не всегда значит договор с собственником: бывает, объявления копируют без спроса.", ow_copies_run: "Ищу у агентств: {n} из {t}…",
  w_neg: "пишет «без посредников»", w_pos: "агенты приветствуются", w_empty: "давно пустует", w_short: "короткое описание", w_others: "{n} объявл. у владельца", w_many: "{n} объявлений: похоже на компанию",
},
uk: {
  m_owners: "Власники",
  ow_f_calls: "Передзвони", cl_sub: "Встав посилання з Otodom, можна одразу з телефоном і «в п'ятницю передзвонити». Зранку в потрібний день прийде нагадування.",
  cl_ph: "Посилання на оголошення, телефон і нотатка, наприклад: https://www.otodom.pl/… tel 535 016 721 в п'ятницю передзвонити",
  cl_add: "Додати", cl_empty_t: "Передзвонів поки немає", cl_empty_d: "Встав посилання і напиши, коли передзвонити. Номер і квартиру підтягну сам:", cl_ex: ["…ID4D1uR 535 016 721 завтра", "…ID4DGdT у пʼятницю, хоче 50%", "…ID4Cx9a через 3 дні"], cl_adding: "Відкриваю оголошення…", cl_find: "Номер телефону або вулиця", cl_empty: "Поки порожньо. Встав посилання вище, як у канал «Перезвоны».",
  cl_sec_today: "Сьогодні", cl_sec_later: "Пізніше", cl_sec_nodate: "Без дати", cl_sec_done: "Зроблено",
  cl_today: "сьогодні", cl_tomorrow: "завтра", cl_overdue: "з {d}", cl_no_phone: "немає телефону", cl_no_title: "Без назви",
  cl_phone: "Телефон", cl_note: "Нотатка", cl_when: "Передзвонити:", cl_w_today: "Сьогодні", cl_w_tomorrow: "Завтра", cl_w_fri: "П'ятниця", cl_w_week: "Через тиждень", cl_w_none: "Без дати",
  cl_done: "Подзвонив ✓", cl_reopen: "Повернути", cl_copy_phone: "Копіювати номер", cl_delete: "Видалити", cl_to_calls: "У передзвони", cl_added: "Додано в «Передзвони»",
  ow_title: "Власники", ow_sub: "Приватні оголошення Otodom по 18 районах і OLX по всій Варшаві. Зверху ті, кому агент потрібен найбільше. Оновлюється раз на день, поки програма відкрита.",
  ow_last: "перевірено {d}", ow_refresh: "Оновити зараз", ow_running: "Збираю райони: {n} з {t}…", ow_reading: "Читаю оголошення: {n} з {t}…", ow_olx_run: "Збираю OLX: {n} з {t}…", sms_title: "SMS власнику", st_calls: "дзвінків за тиждень", st_agreed: "погодились", st_refused: "відмова", st_nocall: "не додзвонився", st_best: "Найкраще йдуть:", st_of: "{a} з {n}", sms_k_miss: "Не додзвонився", sms_k_after: "Після розмови", sms_k_photo: "Попросити фото", sms_copy: "Скопіювати SMS", sms_hint: "З адресою і ціною, мовою зі списку «Мова текстів». Скопіюй і надішли зі свого телефону.", ow_open_olx: "Відкрити на OLX", ow_src_all: "Otodom і OLX", ow_src_oto: "Лише Otodom", ow_src_olx: "Лише OLX",
  ow_empty_t: "Список ще не зібраний", ow_empty: "Програма пройде по приватних оголошеннях у всіх районах Варшави (5–10 хвилин) і відсортує власників за шансом на співпрацю.",
  ow_f_new: "До дзвінка", ow_f_called: "Дзвонив", ow_f_agreed: "Згодні", ow_f_refused: "Відмова", ow_f_hidden: "Приховані",
  ow_all: "Усі райони", ow_price_all: "Будь-яка ціна", ow_price_to: "до {n} zł", ow_price_from: "від {n} zł", ow_find: "Вулиця або район", ow_more: "Показати ще", ow_none: "Тут поки порожньо.",
  ow_open: "Відкрити на Otodom", ow_script: "Скрипт дзвінка", ow_close: "Згорнути",
  ow_s_called: "Поговорив", ow_s_nocall: "Не додзвонився", ow_s_agreed: "Згоден на 50%", ow_s_refused: "Відмова", ow_s_hidden: "Приховати", ow_s_back: "Повернути в список",
  ow_note: "Нотатка: коли передзвонити, що сказав…", ow_photo: "Обробити фото", ow_photo_ok: "Квартиру додано в обробку фото",
  ow_name: "Ім'я в скрипті", ow_tl: "Мова текстів", ow_gone: "знято з сайту",
  ow_hot: "гарячий", ow_warm: "теплий", ow_cold: "холодний",
  ow_saved: "Збережено", ow_copy: "Копіювати скрипт", ow_copied: "Скрипт скопійовано",
  ow_obj: "Якщо заперечує",
  ls_title: "Цифри для розмови", ls_days: "На сайті ~{n} дн.: якщо квартира порожня, це ≈ {x} zł втраченої оренди. Уточни у власника.", ls_ask: "Термін невідомий: спершу спитай, як давно здає.",
  ls_day: "Простій коштує ≈ {d} zł на день і {w} zł на тиждень, плюс комуналка (взимку ~1 000 zł на місяць).", ls_fee: "Комісія 50% = {f} zł + VAT: це лише {k} дн. простою.",
  ls_more: "Наприкінці спитай про інші квартири: коли звільняються, фото. Подзвони за місяць до звільнення, поки їх немає на сайтах.",
  ow_fu_week: "Передзвонити через тиждень", ow_fu_week_note: "Спитати, чи здали. Нагадати, скільки вже втрачено, і знову запропонувати 50%.",
  ow_fu_rented: "Здав сам, договір до:", ow_fu_rented_note: "Договір закінчується {d}: запропонувати клієнтів до публікації.", ow_fu_ok: "Нагадаю в «Передзвонах» {d}",
  w_days: "{n} дн. на сайті", w_old: "оголошенню {n} міс., виставлено знову", w_drop: "ціну знизили на {n} zł", w_relisted: "перевиставлено",
  w_pushed: "платить за підняття", w_promoted: "платна реклама", w_above: "дорожче ринку на {n}%", w_photos: "лише {n} фото",
  w_agency: "в агентств: {n}", w_agency_maybe: "схоже, в агентств: {n}", ag_maybe: "Схоже, ця квартира є в агентств: та сама вулиця, поверх і площа, але фото інші. Звір за посиланням", ag_title: "Агентства", ag_yes: "З агентствами працює: ця квартира вже є в агентств", ag_no: "Агентств не хоче: пише «без посередників»",
  ag_pos: "Пише, що агентів запрошує", ag_none: "В агентств цю квартиру не знайшли (Otodom і OLX)", ag_unk: "В агентств ще не шукали",
  ag_check: "Знайти в агентств", ag_again: "Перевірити ще раз", ag_checking: "Шукаю на Otodom і OLX…", ag_err: "Сайт не відповів, спробуй пізніше",
  ag_photo: "фото збігаються", ag_place: "вулиця, поверх і площа ті самі, фото інші", ag_ours: "вже в нас", ag_checked: "перевірено {d}",
  ag_note: "Копія в агентства не завжди означає договір із власником: буває, оголошення копіюють без дозволу.", ow_copies_run: "Шукаю в агентств: {n} з {t}…",
  w_neg: "пише «без посередників»", w_pos: "агентів запрошують", w_empty: "давно пустує", w_short: "короткий опис", w_others: "{n} оголош. у власника", w_many: "{n} оголошень: схоже на компанію",
},
pl: {
  m_owners: "Właściciele",
  ow_f_calls: "Oddzwonić", cl_sub: "Wklej link z Otodom, od razu z telefonem i np. „w piątek oddzwonić”. Rano w dany dzień przyjdzie przypomnienie.",
  cl_ph: "Link do ogłoszenia, telefon i notatka, np.: https://www.otodom.pl/… tel 535 016 721 w piątek oddzwonić",
  cl_add: "Dodaj", cl_empty_t: "Brak oddzwonień", cl_empty_d: "Wklej link i napisz, kiedy oddzwonić. Numer i mieszkanie pobiorę sam:", cl_ex: ["…ID4D1uR 535 016 721 jutro", "…ID4DGdT w piątek, chce 50%", "…ID4Cx9a za 3 dni"], cl_adding: "Otwieram ogłoszenie…", cl_find: "Numer telefonu lub ulica", cl_empty: "Na razie pusto. Wklej link powyżej.",
  cl_sec_today: "Dziś", cl_sec_later: "Później", cl_sec_nodate: "Bez daty", cl_sec_done: "Zrobione",
  cl_today: "dziś", cl_tomorrow: "jutro", cl_overdue: "od {d}", cl_no_phone: "brak telefonu", cl_no_title: "Bez tytułu",
  cl_phone: "Telefon", cl_note: "Notatka", cl_when: "Oddzwonić:", cl_w_today: "Dziś", cl_w_tomorrow: "Jutro", cl_w_fri: "Piątek", cl_w_week: "Za tydzień", cl_w_none: "Bez daty",
  cl_done: "Zadzwoniłem ✓", cl_reopen: "Przywróć", cl_copy_phone: "Kopiuj numer", cl_delete: "Usuń", cl_to_calls: "Do oddzwonienia", cl_added: "Dodano do „Oddzwonić”",
  ow_title: "Właściciele", ow_sub: "Prywatne ogłoszenia z Otodom w 18 dzielnicach i z OLX w całej Warszawie. Na górze ci, którym agent jest najbardziej potrzebny. Odświeżane raz dziennie, gdy program jest otwarty.",
  ow_last: "sprawdzono {d}", ow_refresh: "Odśwież teraz", ow_running: "Zbieram dzielnice: {n} z {t}…", ow_reading: "Czytam ogłoszenia: {n} z {t}…", ow_olx_run: "Zbieram OLX: {n} z {t}…", sms_title: "SMS do właściciela", st_calls: "telefonów w tygodniu", st_agreed: "zgoda", st_refused: "odmowa", st_nocall: "nie odebrał", st_best: "Najlepiej idą:", st_of: "{a} z {n}", sms_k_miss: "Nie odebrał", sms_k_after: "Po rozmowie", sms_k_photo: "Poproś o zdjęcia", sms_copy: "Kopiuj SMS", sms_hint: "Z adresem i ceną, w języku z listy „Język tekstów”. Skopiuj i wyślij ze swojego telefonu.", ow_open_olx: "Otwórz na OLX", ow_src_all: "Otodom i OLX", ow_src_oto: "Tylko Otodom", ow_src_olx: "Tylko OLX",
  ow_empty_t: "Lista nie jest jeszcze zebrana", ow_empty: "Program przejdzie przez prywatne ogłoszenia we wszystkich dzielnicach Warszawy (5–10 minut) i ułoży właścicieli według szansy na współpracę.",
  ow_f_new: "Do telefonu", ow_f_called: "Dzwoniłem", ow_f_agreed: "Zgoda", ow_f_refused: "Odmowa", ow_f_hidden: "Ukryte",
  ow_all: "Wszystkie dzielnice", ow_price_all: "Każda cena", ow_price_to: "do {n} zł", ow_price_from: "od {n} zł", ow_find: "Ulica lub dzielnica", ow_more: "Pokaż więcej", ow_none: "Na razie pusto.",
  ow_open: "Otwórz na Otodom", ow_script: "Skrypt rozmowy", ow_close: "Zwiń",
  ow_s_called: "Rozmawiałem", ow_s_nocall: "Nie odebrał", ow_s_agreed: "Zgoda na 50%", ow_s_refused: "Odmowa", ow_s_hidden: "Ukryj", ow_s_back: "Przywróć",
  ow_note: "Notatka: kiedy oddzwonić, co powiedział…", ow_photo: "Obrób zdjęcia", ow_photo_ok: "Mieszkanie dodane do obróbki zdjęć",
  ow_name: "Imię w skrypcie", ow_tl: "Język tekstów", ow_gone: "zdjęte z portalu",
  ow_hot: "gorący", ow_warm: "ciepły", ow_cold: "zimny",
  ow_saved: "Zapisano", ow_copy: "Kopiuj skrypt", ow_copied: "Skrypt skopiowany",
  ow_obj: "Jeśli ma obiekcje",
  ls_title: "Liczby do rozmowy", ls_days: "Na portalu ~{n} dni: jeśli mieszkanie stoi puste, to ≈ {x} zł utraconego czynszu. Dopytaj właściciela.", ls_ask: "Nie wiadomo, od kiedy: najpierw zapytaj, od jak dawna wynajmuje.",
  ls_day: "Przestój kosztuje ≈ {d} zł dziennie i {w} zł tygodniowo, plus opłaty (zimą ~1 000 zł miesięcznie).", ls_fee: "Prowizja 50% = {f} zł + VAT: to tylko {k} dni przestoju.",
  ls_more: "Na koniec zapytaj o inne mieszkania: kiedy się zwalniają, zdjęcia. Zadzwoń miesiąc przed zwolnieniem, zanim trafią na portale.",
  ow_fu_week: "Oddzwonić za tydzień", ow_fu_week_note: "Zapytać, czy wynajęte. Przypomnieć, ile już stracił, i znów zaproponować 50%.",
  ow_fu_rented: "Wynajął sam, umowa do:", ow_fu_rented_note: "Umowa kończy się {d}: zaproponować klientów przed publikacją.", ow_fu_ok: "Przypomnę w „Oddzwonić” {d}",
  w_days: "{n} dni na portalu", w_old: "ogłoszenie ma {n} mies., wystawione ponownie", w_drop: "cena obniżona o {n} zł", w_relisted: "wystawione ponownie",
  w_pushed: "płaci za podbicie", w_promoted: "płatna promocja", w_above: "{n}% drożej niż rynek", w_photos: "tylko {n} zdjęć",
  w_agency: "u biur: {n}", w_agency_maybe: "chyba u biur: {n}", ag_maybe: "Chyba to mieszkanie mają biura: ta sama ulica, piętro i metraż, ale inne zdjęcia. Porównaj przez link", ag_title: "Biura", ag_yes: "Współpracuje z biurami: to mieszkanie mają już biura", ag_no: "Nie chce biur: pisze „bez pośredników”",
  ag_pos: "Pisze, że biura mile widziane", ag_none: "Nie znaleziono tego mieszkania u biur (Otodom i OLX)", ag_unk: "Jeszcze nie sprawdzono u biur",
  ag_check: "Znajdź u biur", ag_again: "Sprawdź ponownie", ag_checking: "Szukam na Otodom i OLX…", ag_err: "Portal nie odpowiedział, spróbuj później",
  ag_photo: "te same zdjęcia", ag_place: "ta sama ulica, piętro i metraż, inne zdjęcia", ag_ours: "już u nas", ag_checked: "sprawdzono {d}",
  ag_note: "Kopia u biura nie zawsze oznacza umowę z właścicielem: zdarza się, że ogłoszenia są kopiowane bez zgody.", ow_copies_run: "Szukam u biur: {n} z {t}…",
  w_neg: "pisze „bez pośredników”", w_pos: "biura mile widziane", w_empty: "długo stoi puste", w_short: "krótki opis", w_others: "{n} ogłosz. właściciela", w_many: "{n} ogłoszeń: raczej firma",
},
};
Object.assign(L.ru, OW_L.ru); Object.assign(L.uk, OW_L.uk); Object.assign(L.pl, OW_L.pl);

const OW = { data: null, filter: "new", district: "", q: "", shown: 40, open: "", timer: 0, price: "", agBusy: "" };
try { OW.price = localStorage.getItem("hermea_ow_price") || ""; } catch (e) {}
const OW_PRICES = ["", "0-4000", "0-6000", "0-8000", "8000-999999"];
try { OW.filter = localStorage.getItem("hermea_ow_filter") || "new"; } catch (e) {}
const OW_GROUP = { calls: [], new: ["new"], called: ["called", "nocall"], agreed: ["agreed"], refused: ["refused"], hidden: ["hidden"] };

function owName() {
  try { return localStorage.getItem("hermea_ow_name") || "Paweł"; } catch (e) { return "Paweł"; }
}

async function ownersOpen(quiet) {
  try {
    const [d, c] = await Promise.all([api("/api/owners"), api("/api/calls")]);
    OW.data = d; OW.calls = c; drawOwners(!quiet);
  } catch (e) { toast(e.message, true); }
  clearTimeout(OW.timer);
  if (OW.data && OW.data.state && OW.data.state.state === "running")
    OW.timer = setTimeout(() => { if (SV.mode === "owners") ownersOpen(true); }, 2500);
}

function owWhy(w) {
  const [k, v] = w;
  const txt = k === "days" ? t("w_days", { n: v }) : k === "old" ? t("w_old", { n: v }) : k === "drop" ? t("w_drop", { n: zl(v) })
    : k === "above" ? t("w_above", { n: v }) : k === "photos" ? t("w_photos", { n: v }) : k === "others" ? t("w_others", { n: v }) : k === "many" ? t("w_many", { n: v }) : k === "agency" ? t("w_agency", { n: v }) : k === "agency_maybe" ? t("w_agency_maybe", { n: v })
    : t("w_" + k);
  const cls = k === "neg" ? "bad" : k === "pos" || k === "empty" || k === "drop" || k === "agency" ? "good" : "";
  return `<span class="ow-why ${cls}">${esc(txt)}</span>`;
}

function owPriceLabel(p) {
  if (!p) return t("ow_price_all");
  const [lo, hi] = p.split("-").map(Number);
  return lo ? t("ow_price_from", { n: zl(lo) }) : t("ow_price_to", { n: zl(hi) });
}
function owHeat(s) { return s >= 70 ? "hot" : s >= 50 ? "warm" : "cold"; }

// Потери собственника от простоя (логика семинара): месяц аренды / 30 в день, комиссия 50% одного месяца
function owLoss(a) {
  const month = Math.round(a.total || a.price || 0);
  if (!month) return null;
  const why = Object.fromEntries((a.why || []).map((w) => [w[0], w[1]]));
  const days = why.days || 0;
  const perDay = Math.round(month / 30);
  const fee = Math.round(month / 2);
  return { month, days, perDay, week: perDay * 7, lost: days ? perDay * days : 0, fee, feeDays: Math.max(1, Math.round(fee / perDay)) };
}
function owLossBox(a) {
  const L = owLoss(a);
  if (!L) return "";
  return `<div class="ow-loss"><h4>${t("ls_title")}</h4>
    <p>${L.days ? t("ls_days", { n: L.days, x: zl(L.lost) }) : t("ls_ask")}</p>
    <p>${t("ls_day", { d: zl(L.perDay), w: zl(L.week) })}</p>
    <p><b>${t("ls_fee", { f: zl(L.fee), k: L.feeDays })}</b></p>
    <p class="hint">${t("ls_more")}</p></div>`;
}

// Тексты для собственника (скрипт, SMS, возражения) на выбранном языке: pl / uk / ru / en, один выбор на всю вкладку
const OW_TLS = [["pl", "Polski"], ["uk", "Українська"], ["ru", "Русский"], ["en", "English"]];
function owTl() {
  try { const v = localStorage.getItem("hermea_ow_tl"); return OW_TLS.some((x) => x[0] === v) ? v : "pl"; } catch (e) { return "pl"; }
}
function owCtx(x) {
  const why = Object.fromEntries((x.why || []).map((w) => [w[0], w[1]]));
  const area = x.area ? Math.round(parseFloat(String(x.area).replace(",", "."))) : 0;
  const price = (x.total || x.price || 0) + (x.total ? 0 : (x.rent || 0));
  return { nm: owName(), street: x.street || "", district: x.district || "", why, days: why.days || 0, L: x.why ? owLoss(x) : null,
    rooms: x.rooms || "", area, price };
}
const OW_TEXT = {
  pl: {
    where: (c) => c.street ? `przy ul. ${c.street}` : c.district ? `w dzielnicy ${c.district}` : "w Warszawie",
    script(c) {
      const L = c.L;
      const ask = c.days >= 7 ? `Widzę, że ogłoszenie jest już od około ${c.days} dni. Od jak dawna szuka Pan/Pani najemcy?` : "Od jak dawna szuka Pan/Pani najemcy?";
      const lost = L && L.days >= 7 ? ` Jeśli mieszkanie stoi puste, przez ${L.days} dni to już około ${zl(L.lost)} zł, których nie da się odzyskać.` : "";
      const money = L ? `Każdy dzień bez najemcy to około ${zl(L.perDay)} zł utraconego czynszu, tydzień to ${zl(L.week)} zł, do tego opłaty, które płaci Pan/Pani sam(a).${lost}` : "Każdy miesiąc bez najemcy to cały czynsz plus opłaty, które płaci Pan/Pani sam(a).";
      const hook = c.why.empty ? "\nRozumiem, że mieszkanie już stoi wolne, więc liczy się każdy dzień."
        : c.why.drop ? "\nWidzę, że cena była już obniżana. Zanim zejdzie Pan/Pani jeszcze niżej, warto spróbować z nami."
        : c.why.above ? "\nPomożemy też tak przygotować ofertę, żeby mieszkanie szybko się wynajęło." : "";
      return `Dzień dobry, nazywam się ${c.nm}, agencja nieruchomości Hermea. Dzwonię w sprawie mieszkania na wynajem ${this.where(c)}. Czy jest jeszcze aktualne?

${ask}

Powiem szczerze, jak wygląda rynek: w ostatnich miesiącach mieszkań jest dużo więcej niż najemców, a najemcy nie chcą już płacić prowizji. ${money}${hook}

Mamy klientów, którzy szukają właśnie takiego mieszkania i mogą wprowadzić się szybko.

Pracujemy tak: robimy zdjęcia i wideo, publikujemy ofertę na wszystkich portalach jako „bez prowizji dla najemcy”, sprawdzamy najemców i dokumenty, przygotowujemy umowę, także najem okazjonalny. Nasze wynagrodzenie to 50% jednego czynszu${L ? ` (${zl(L.fee)} zł)` : ""} plus 23% VAT. VAT to podatek dla państwa, nie nasz zarobek. Płatne dopiero po podpisaniu umowy z najemcą, teraz nic Pan/Pani nie płaci.

Jeśli się zgadza: A gdyby trafił się dobry najemca, który w ogóle nie płaci prowizji, czy byłby Pan/Pani gotów na 70–100%?

Kiedy mogę pokazać mieszkanie naszym klientom: jutro czy w czwartek? Zaraz wyślę SMS z warunkami.

Czy ma Pan/Pani jeszcze inne mieszkania, wynajęte albo takie, które wkrótce się zwolnią? Odezwę się miesiąc wcześniej z kandydatami, zanim trafią na portale.`;
    },
    flat: (c) => ["mieszkania", c.rooms ? `${c.rooms}-pok.` : "", c.area ? `${c.area} m²` : ""].filter(Boolean).join(" ")
      + (c.street ? ` przy ul. ${c.street}` : c.district ? ` (${c.district})` : "") + (c.price ? `, ${zl(c.price)} zł` : ""),
    sms(k, c) {
      const f = this.flat(c), sign = `${c.nm}, Hermea Nieruchomości`;
      if (k === "after") return `Dzień dobry, dziękuję za rozmowę w sprawie ${f}. Tak jak mówiłem: przyprowadzamy sprawdzonych najemców z dokumentami, przygotowujemy umowę, a wynagrodzenie to 50% jednego czynszu + 23% VAT, płatne dopiero po podpisaniu umowy z najemcą. Odezwę się z terminem prezentacji. Pozdrawiam, ${sign}`;
      if (k === "photo") return `Dzień dobry, mam klientów zainteresowanych ${f}. Czy mógłby Pan/mogłaby Pani przesłać kilka aktualnych zdjęć i informację, od kiedy mieszkanie jest wolne? Dziękuję, ${sign}`;
      return `Dzień dobry, dzwoniłem w sprawie ogłoszenia ${f}. Mamy klientów, którzy szukają właśnie w tej okolicy. Współpracujemy za 50% jednego czynszu + VAT, płatne dopiero po podpisaniu umowy z najemcą. Kiedy mogę zadzwonić? Pozdrawiam, ${sign}`;
    },
    obj(c) {
      const day = c.L ? `${zl(c.L.perDay)} zł` : "cały czynsz", week = c.L ? `około ${zl(c.L.week)} zł` : "kolejne pieniądze";
      return [
        ["Nie płacę prowizji, niech płaci najemca", `Rozumiem, kiedyś tak było. Dziś najemcy mają setki ofert bez prowizji, dlatego mieszkania stoją. Ile jeszcze chce Pan/Pani czekać? Każdy tydzień to ${week}.`],
        ["Stracę więcej, jeśli Panu zapłacę", `A na czym dokładnie Pan/Pani traci? Teraz nic mi Pan/Pani nie płaci. Płaci Pan/Pani raz, po podpisaniu umowy z najemcą za Pana/Pani cenę, a każdy pusty dzień kosztuje ${day}.`],
        ["50%, ale z VAT w środku", "50% to nasze wynagrodzenie. 23% VAT to podatek, który idzie do państwa, nie do nas. Tak pracują wszystkie polskie agencje."],
        ["Sam/sama sobie poradzę", "Oczywiście, rozmowa do niczego nie zobowiązuje. Ale mam klientów już teraz. Pokażę jednego: jeśli pasuje, oszczędza Pan/Pani czas, jeśli nie, nic Pan/Pani nie traci."],
        ["Dzwoni do mnie mnóstwo agentów", "Dlatego proponuję pracę z jednym: jedna osoba do kontaktu, sprawdzeni kandydaci i spokój w telefonie."],
        ["Wynajmuję tylko Polakom", "Decyzja zawsze należy do Pana/Pani, my tylko przyprowadzamy kandydatów. Ale polskich najemców jest dziś bardzo mało. Porównajmy z tym, ile już kosztował przestój."],
        ["Muszę się zastanowić", "Jasne. Co dokładnie chce Pan/Pani przemyśleć: kwotę czy warunki? Zadzwonię za tydzień i zapytam, jak sytuacja."],
      ];
    },
  },
  uk: {
    where: (c) => c.street ? `на вул. ${c.street}` : c.district ? `у районі ${c.district}` : "у Варшаві",
    script(c) {
      const L = c.L;
      const ask = c.days >= 7 ? `Бачу, що оголошення висить уже близько ${c.days} днів. Як давно ви шукаєте орендаря?` : "Як давно ви шукаєте орендаря?";
      const lost = L && L.days >= 7 ? ` Якщо квартира порожня, за ${L.days} днів це вже близько ${zl(L.lost)} zł, яких не повернути.` : "";
      const money = L ? `Кожен день без орендаря це приблизно ${zl(L.perDay)} zł втраченої оренди, тиждень ${zl(L.week)} zł, плюс комунальні, які ви платите самі.${lost}` : "Кожен місяць без орендаря це вся оренда плюс комунальні, які ви платите самі.";
      const hook = c.why.empty ? "\nРозумію, що квартира вже стоїть порожня, тож важить кожен день."
        : c.why.drop ? "\nБачу, що ціну вже знижували. Перш ніж знижувати ще, варто спробувати з нами."
        : c.why.above ? "\nМи також допоможемо підготувати оголошення так, щоб квартиру швидко здали." : "";
      return `Добрий день, мене звати ${c.nm}, агентство нерухомості Hermea. Телефоную щодо квартири в оренду ${this.where(c)}. Вона ще актуальна?

${ask}

Скажу чесно, який зараз ринок: за останні місяці квартир стало набагато більше, ніж орендарів, і орендарі більше не хочуть платити комісію. ${money}${hook}

У нас є клієнти, які шукають саме таку квартиру і можуть швидко заїхати.

Працюємо так: робимо фото й відео, публікуємо оголошення на всіх порталах як «без комісії для орендаря», перевіряємо орендарів і документи, готуємо договір, зокрема najem okazjonalny. Наша винагорода 50% однієї місячної оренди${L ? ` (${zl(L.fee)} zł)` : ""} плюс 23% VAT. VAT це податок державі, не наш заробіток. Оплата лише після підписання договору з орендарем, зараз ви нічого не платите.

Якщо погоджується: А якщо трапиться хороший орендар, який зовсім не платить комісію, ви готові на 70–100%?

Коли можна показати квартиру нашим клієнтам: завтра чи в четвер? Зараз надішлю SMS з умовами.

У вас є ще інші квартири, здані або такі, що скоро звільняться? Я зв'яжуся за місяць до того з кандидатами, ще до публікації.`;
    },
    flat: (c) => ["квартири", c.rooms ? `${c.rooms}-кімн.` : "", c.area ? `${c.area} м²` : ""].filter(Boolean).join(" ")
      + (c.street ? ` на вул. ${c.street}` : c.district ? ` (${c.district})` : "") + (c.price ? `, ${zl(c.price)} zł` : ""),
    sms(k, c) {
      const f = this.flat(c), sign = `${c.nm}, Hermea`;
      if (k === "after") return `Добрий день, дякую за розмову щодо ${f}. Як і казав: приводимо перевірених орендарів з документами, готуємо договір, а винагорода 50% однієї оренди + 23% VAT, оплата лише після підписання договору з орендарем. Напишу щодо часу показу. З повагою, ${sign}`;
      if (k === "photo") return `Добрий день, у мене є клієнти, яких цікавить ${f}. Чи могли б ви надіслати кілька актуальних фото і з якого числа квартира вільна? Дякую, ${sign}`;
      return `Добрий день, я телефонував щодо оголошення ${f}. У нас є клієнти, які шукають саме в цьому районі. Працюємо за 50% однієї оренди + VAT, оплата лише після підписання договору з орендарем. Коли можна вам зателефонувати? З повагою, ${sign}`;
    },
    obj(c) {
      const day = c.L ? `${zl(c.L.perDay)} zł` : "вся оренда", week = c.L ? `близько ${zl(c.L.week)} zł` : "нові втрати";
      return [
        ["Я не плачу комісію, хай платить орендар", `Розумію, раніше так і було. Зараз в орендарів сотні варіантів без комісії, тому квартири стоять. Скільки ще ви готові чекати? Кожен тиждень це ${week}.`],
        ["Я втрачу більше, якщо вам заплачу", `А в чому саме ви втрачаєте? Зараз ви мені нічого не платите. Платите один раз, після підписання договору з орендарем за вашу ціну, а кожен порожній день коштує ${day}.`],
        ["50%, але з VAT усередині", "50% це наша винагорода. 23% VAT це податок, який іде державі, а не нам. Так працюють усі польські агентства."],
        ["Я сам/сама здам", "Звісно, розмова ні до чого не зобов'язує. Але клієнти в мене є вже зараз. Покажу одного: підійде, заощадите час, ні, нічого не втратите."],
        ["Мені дзвонять десятки агентів", "Саме тому пропоную працювати з одним: одна людина на зв'язку, перевірені кандидати і тиша в телефоні."],
        ["Здаю лише полякам", "Рішення завжди за вами, ми лише приводимо кандидатів. Але польських орендарів зараз дуже мало. Порівняймо з тим, скільки вже коштував простій."],
        ["Мені треба подумати", "Звісно. Що саме хочете обдумати: суму чи умови? Я зателефоную через тиждень і спитаю, як справи."],
      ];
    },
  },
  ru: {
    where: (c) => c.street ? `на ул. ${c.street}` : c.district ? `в районе ${c.district}` : "в Варшаве",
    script(c) {
      const L = c.L;
      const ask = c.days >= 7 ? `Вижу, что объявление висит уже около ${c.days} дней. Как давно вы ищете арендатора?` : "Как давно вы ищете арендатора?";
      const lost = L && L.days >= 7 ? ` Если квартира пустует, за ${L.days} дней это уже около ${zl(L.lost)} zł, которые не вернуть.` : "";
      const money = L ? `Каждый день без арендатора это примерно ${zl(L.perDay)} zł потерянной аренды, неделя ${zl(L.week)} zł, плюс коммуналка, которую вы платите сами.${lost}` : "Каждый месяц без арендатора это вся аренда плюс коммуналка, которую вы платите сами.";
      const hook = c.why.empty ? "\nПонимаю, что квартира уже стоит пустая, так что важен каждый день."
        : c.why.drop ? "\nВижу, что цену уже снижали. Прежде чем снижать ещё, стоит попробовать с нами."
        : c.why.above ? "\nМы также поможем подготовить объявление так, чтобы квартиру быстро сдали." : "";
      return `Добрый день, меня зовут ${c.nm}, агентство недвижимости Hermea. Звоню по квартире в аренду ${this.where(c)}. Она ещё актуальна?

${ask}

Скажу честно, какой сейчас рынок: за последние месяцы квартир стало намного больше, чем арендаторов, и арендаторы больше не хотят платить комиссию. ${money}${hook}

У нас есть клиенты, которые ищут именно такую квартиру и могут быстро заехать.

Работаем так: делаем фото и видео, публикуем объявление на всех порталах как «без комиссии для арендатора», проверяем арендаторов и документы, готовим договор, в том числе najem okazjonalny. Наше вознаграждение 50% одной месячной аренды${L ? ` (${zl(L.fee)} zł)` : ""} плюс 23% VAT. VAT это налог государству, не наш заработок. Оплата только после подписания договора с арендатором, сейчас вы ничего не платите.

Если соглашается: А если попадётся хороший арендатор, который совсем не платит комиссию, вы готовы на 70–100%?

Когда можно показать квартиру нашим клиентам: завтра или в четверг? Сейчас пришлю SMS с условиями.

У вас есть ещё другие квартиры, сданные или которые скоро освободятся? Я свяжусь за месяц до этого с кандидатами, ещё до публикации.`;
    },
    flat: (c) => ["квартиры", c.rooms ? `${c.rooms}-комн.` : "", c.area ? `${c.area} м²` : ""].filter(Boolean).join(" ")
      + (c.street ? ` на ул. ${c.street}` : c.district ? ` (${c.district})` : "") + (c.price ? `, ${zl(c.price)} zł` : ""),
    sms(k, c) {
      const f = this.flat(c), sign = `${c.nm}, Hermea`;
      if (k === "after") return `Добрый день, спасибо за разговор по поводу ${f}. Как и говорил: приводим проверенных арендаторов с документами, готовим договор, а вознаграждение 50% одной аренды + 23% VAT, оплата только после подписания договора с арендатором. Напишу по времени показа. С уважением, ${sign}`;
      if (k === "photo") return `Добрый день, у меня есть клиенты, которых интересует ${f}. Могли бы вы прислать несколько актуальных фото и с какого числа квартира свободна? Спасибо, ${sign}`;
      return `Добрый день, я звонил по объявлению ${f}. У нас есть клиенты, которые ищут именно в этом районе. Работаем за 50% одной аренды + VAT, оплата только после подписания договора с арендатором. Когда вам можно позвонить? С уважением, ${sign}`;
    },
    obj(c) {
      const day = c.L ? `${zl(c.L.perDay)} zł` : "вся аренда", week = c.L ? `около ${zl(c.L.week)} zł` : "новые потери";
      return [
        ["Я не плачу комиссию, пусть платит арендатор", `Понимаю, раньше так и было. Сейчас у арендаторов сотни вариантов без комиссии, поэтому квартиры стоят. Сколько ещё вы готовы ждать? Каждая неделя это ${week}.`],
        ["Я потеряю больше, если вам заплачу", `А в чём именно вы теряете? Сейчас вы мне ничего не платите. Платите один раз, после подписания договора с арендатором за вашу цену, а каждый пустой день стоит ${day}.`],
        ["50%, но с VAT внутри", "50% это наше вознаграждение. 23% VAT это налог, который идёт государству, а не нам. Так работают все польские агентства."],
        ["Я сам/сама сдам", "Конечно, разговор ни к чему не обязывает. Но клиенты у меня есть уже сейчас. Покажу одного: подойдёт, сэкономите время, нет, ничего не потеряете."],
        ["Мне звонят десятки агентов", "Именно поэтому предлагаю работать с одним: один человек на связи, проверенные кандидаты и тишина в телефоне."],
        ["Сдаю только полякам", "Решение всегда за вами, мы только приводим кандидатов. Но польских арендаторов сейчас очень мало. Давайте сравним с тем, сколько уже стоил простой."],
        ["Мне надо подумать", "Конечно. Что именно хотите обдумать: сумму или условия? Я позвоню через неделю и спрошу, как дела."],
      ];
    },
  },
  en: {
    where: (c) => c.street ? `on ${c.street} Street` : c.district ? `in ${c.district}` : "in Warsaw",
    script(c) {
      const L = c.L;
      const ask = c.days >= 7 ? `I can see the listing has been online for about ${c.days} days. How long have you been looking for a tenant?` : "How long have you been looking for a tenant?";
      const lost = L && L.days >= 7 ? ` If the flat is empty, ${L.days} days is already about ${zl(L.lost)} PLN you won't get back.` : "";
      const money = L ? `Every day without a tenant costs about ${zl(L.perDay)} PLN in lost rent, a week is ${zl(L.week)} PLN, plus the bills you pay yourself.${lost}` : "Every month without a tenant costs the full rent plus the bills you pay yourself.";
      const hook = c.why.empty ? "\nI understand the flat is already empty, so every day counts."
        : c.why.drop ? "\nI see the price has already been lowered. Before you go any lower, it's worth trying with us."
        : c.why.above ? "\nWe can also help present the flat so it rents out quickly." : "";
      return `Good afternoon, my name is ${c.nm}, Hermea real estate agency. I'm calling about your flat for rent ${this.where(c)}. Is it still available?

${ask}

To be honest about the market: in recent months there have been far more flats than tenants, and tenants no longer want to pay a commission. ${money}${hook}

We have clients looking for exactly this kind of flat who can move in quickly.

Here is how we work: we take photos and video, list the flat on all portals as "no commission for the tenant", check tenants and their documents, and prepare the contract, including najem okazjonalny. Our fee is 50% of one month's rent${L ? ` (${zl(L.fee)} PLN)` : ""} plus 23% VAT. VAT is a tax that goes to the state, not to us. You pay only after signing the contract with a tenant; right now you pay nothing.

If they agree: And if a good tenant comes along who pays no commission at all, would you be ready for 70–100%?

When could I show the flat to our clients: tomorrow or Thursday? I'll send you a text with the terms right away.

Do you have any other flats, rented out or becoming free soon? I'll get in touch a month before with candidates, before they go on the portals.`;
    },
    flat: (c) => [c.rooms ? `${c.rooms}-room` : "", "flat", c.area ? `${c.area} m²` : ""].filter(Boolean).join(" ")
      + (c.street ? ` on ${c.street} Street` : c.district ? ` (${c.district})` : "") + (c.price ? `, ${zl(c.price)} PLN` : ""),
    sms(k, c) {
      const f = this.flat(c), sign = `${c.nm}, Hermea Real Estate`;
      if (k === "after") return `Hello, thank you for our conversation about the ${f}. As I said: we bring verified tenants with documents and prepare the contract; our fee is 50% of one month's rent + 23% VAT, paid only after the contract with a tenant is signed. I'll be in touch about a viewing time. Best regards, ${sign}`;
      if (k === "photo") return `Hello, I have clients interested in the ${f}. Could you send a few current photos and let me know from when the flat is available? Thank you, ${sign}`;
      return `Hello, I called about your listing: ${f}. We have clients looking in exactly this area. We work for 50% of one month's rent + VAT, paid only after the contract with a tenant is signed. When can I call you? Best regards, ${sign}`;
    },
    obj(c) {
      const day = c.L ? `${zl(c.L.perDay)} PLN` : "the full rent", week = c.L ? `about ${zl(c.L.week)} PLN` : "more money lost";
      return [
        ["I don't pay commission, the tenant should", `I understand, that used to be the case. Today tenants have hundreds of no-commission offers, which is why flats sit empty. How much longer are you willing to wait? Every week is ${week}.`],
        ["I'll lose more if I pay you", `What exactly would you lose? Right now you pay me nothing. You pay once, after signing with a tenant at your price, while every empty day costs ${day}.`],
        ["50%, but VAT included", "50% is our fee. The 23% VAT is a tax that goes to the state, not to us. That's how every Polish agency works."],
        ["I'll rent it out myself", "Of course, this call doesn't commit you to anything. But I have clients right now. Let me show you one: if it fits, you save time; if not, you lose nothing."],
        ["Dozens of agents call me", "That's exactly why I suggest working with one: one contact person, verified candidates and a quiet phone."],
        ["I only rent to Poles", "The decision is always yours; we only bring candidates. But there are very few Polish tenants right now. Let's compare that with what the empty months have already cost."],
        ["I need to think about it", "Sure. What exactly would you like to think over: the amount or the terms? I'll call you in a week to see how things are."],
      ];
    },
  },
};
function owScript(a) { return OW_TEXT[owTl()].script(owCtx(a)); }
// SMS собственнику: не дозвонился / после разговора / попросить фото
const SMS_KINDS = ["miss", "after", "photo"];
function owSms(x, kind) { return OW_TEXT[owTl()].sms(kind, owCtx(x)); }
function owObjections(a) { return OW_TEXT[owTl()].obj(owCtx(a || {})); }
function smsBox(x, key) {
  const k = OW.smsKind || "miss";
  return `<div class="sms-box" data-sms="${esc(key)}">
    <div class="sms-head"><b>${t("sms_title")}</b><div class="seg seg-sm">${SMS_KINDS.map((s) => `<button type="button" data-smsk="${s}" aria-pressed="${s === k}">${t("sms_k_" + s)}</button>`).join("")}</div></div>
    <pre class="sms-txt">${esc(owSms(x, k))}</pre>
    <div class="sms-foot"><button class="btn sm" type="button" data-smscopy="1">${ICON.copy} ${t("sms_copy")}</button><span class="hint">${t("sms_hint")}</span></div></div>`;
}
// одна обработка на весь документ: переключить вид SMS и скопировать
document.addEventListener("click", async (e) => {
  const box = e.target.closest(".sms-box"); if (!box) return;
  const key = box.dataset.sms;
  const x = (OW.data && OW.data.items.find((a) => a.id === key)) || (OW.calls && OW.calls.items.find((c) => c.id === key));
  if (!x) return;
  const kb = e.target.closest("[data-smsk]");
  if (kb) {
    OW.smsKind = kb.dataset.smsk;
    box.querySelectorAll("[data-smsk]").forEach((b) => b.setAttribute("aria-pressed", String(b === kb)));
    box.querySelector(".sms-txt").textContent = owSms(x, OW.smsKind);
    return;
  }
  if (e.target.closest("[data-smscopy]")) {
    try { await navigator.clipboard.writeText(owSms(x, OW.smsKind || "miss")); toast(t("ow_copied")); } catch (err) { toast(err.message, true); }
  }
});

function drawOwners(first) {
  const box = $("#owners"), d = OW.data;
  if (!box || !d) return;
  const st = d.state || {};
  const run = st.state === "running";
  const runTxt = run ? (st.phase === "detail" ? t("ow_reading", { n: st.done, t: st.total }) : st.phase === "olx" ? t("ow_olx_run", { n: st.done, t: st.total }) : st.phase === "copies" ? t("ow_copies_run", { n: st.done, t: st.total }) : t("ow_running", { n: st.done, t: st.total || 18 })) : t("ow_refresh");
  const dd = (s) => (s ? parseIso(s).toLocaleDateString(LOCALE[LANG], { day: "numeric", month: "long" }) : "");
  if (OW.filter === "calls") return drawCalls(first);
  if (!d.last_scan && !d.items.length) {
    box.innerHTML = `<div class="sv-wrap ow-wrap"><div class="cl-head"><div><h1 class="display">${t("ow_title")}</h1><p class="sv-sub">${t("ow_sub")}</p></div></div>
      <div class="ow-bar">${owSegHtml()}</div>
      <div class="mk-empty rise"><b>${t("ow_empty_t")}</b><p>${t("ow_empty")}</p>
      <button class="btn-primary" type="button" id="owGo" ${run ? "disabled" : ""}>${esc(runTxt)}</button></div></div>`;
    $("#owGo").onclick = owScan;
    $("#owSeg").onclick = owSegClick;
    requestAnimationFrame(() => slideSeg($("#owSeg")));
    return;
  }
  const groups = OW_GROUP[OW.filter] || OW_GROUP.new;
  const cnt = (g) => owCnt(g);
  const q = OW.q.trim().toLowerCase();
  let rows = d.items.filter((a) => groups.includes(a.status || "new"));
  if (OW.filter === "new") rows = rows.filter((a) => !a.gone);
  if (OW.district) rows = rows.filter((a) => (a.district || "") === OW.district);
  if (OW.src) rows = rows.filter((a) => (a.src === "olx") === (OW.src === "olx"));
  if (OW.price) { const [lo, hi] = OW.price.split("-").map(Number); rows = rows.filter((a) => { const v = a.total || a.price || 0; return v >= lo && v <= hi; }); }
  if (q) rows = rows.filter((a) => `${a.street} ${a.district} ${a.sub} ${a.title}`.toLowerCase().includes(q));
  const dists = [...new Set(d.items.map((a) => a.district).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  box.innerHTML = `<div class="sv-wrap ow-wrap">
    <div class="cl-head"><div><h1 class="display">${t("ow_title")}</h1>
      <p class="sv-sub"><span>${esc(t("ow_sub"))}</span>${d.last_scan ? `<span class="today-pill">${esc(t("ow_last", { d: dd(d.last_scan) }))}</span>` : ""}</p></div>
      <button class="btn" type="button" id="owGo" ${run ? "disabled" : ""}>${ICON.refresh} ${esc(runTxt)}</button></div>
    <div class="ow-bar">
      <div class="seg" id="owSeg">${Object.keys(OW_GROUP).map((g) => `<button type="button" data-g="${g}" aria-pressed="${g === OW.filter}">${t("ow_f_" + g)} <small>${cnt(g)}</small></button>`).join("")}</div>
      <select class="pop-in ow-sel" id="owDist"><option value="">${t("ow_all")}</option>${dists.map((x) => `<option ${x === OW.district ? "selected" : ""}>${esc(x)}</option>`).join("")}</select>
      <select class="pop-in ow-sel" id="owSrc">${["", "oto", "olx"].map((k) => `<option value="${k}" ${k === (OW.src || "") ? "selected" : ""}>${t("ow_src_" + (k || "all"))}</option>`).join("")}</select>
      <select class="pop-in ow-sel" id="owPrice">${OW_PRICES.map((p) => `<option value="${p}" ${p === OW.price ? "selected" : ""}>${owPriceLabel(p)}</option>`).join("")}</select>
      <input class="pop-in ow-q" id="owQ" type="search" placeholder="${esc(t("ow_find"))}" value="${esc(OW.q)}">
      <label class="ow-name">${t("ow_tl")} <select class="pop-in ow-tl" id="owTl">${OW_TLS.map(([k, n]) => `<option value="${k}" ${k === owTl() ? "selected" : ""}>${n}</option>`).join("")}</select></label>
      <label class="ow-name ow-name2">${t("ow_name")} <input class="pop-in" id="owName" value="${esc(owName())}" maxlength="40"></label>
    </div>
    ${owStats(d.stats)}
    <ol class="ow-list" id="owList">${rows.slice(0, OW.shown).map(owRow).join("") || `<li class="ow-none">${t("ow_none")}</li>`}</ol>
    ${rows.length > OW.shown ? `<button class="btn ow-more" type="button" id="owMore">${t("ow_more")} (${rows.length - OW.shown})</button>` : ""}
  </div>`;
  if (first) enter($("#owList"), ":scope > li");
  requestAnimationFrame(() => slideSeg($("#owSeg")));
  $("#owGo").onclick = owScan;
  $("#owSeg").onclick = owSegClick;
  $("#owDist").onchange = (e) => { OW.district = e.target.value; OW.shown = 40; drawOwners(true); };
  $("#owSrc").onchange = (e) => { OW.src = e.target.value; OW.shown = 40; drawOwners(true); };
  $("#owPrice").onchange = (e) => { OW.price = e.target.value; OW.shown = 40; try { localStorage.setItem("hermea_ow_price", OW.price); } catch (err) {} drawOwners(true); };
  $("#owQ").oninput = (e) => { OW.q = e.target.value; clearTimeout(OW.qt); OW.qt = setTimeout(() => { drawOwners(); const i = $("#owQ"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }, 250); };
  $("#owTl").onchange = (e) => { try { localStorage.setItem("hermea_ow_tl", e.target.value); } catch (err) {} drawOwners(); };
  $("#owName").onchange = (e) => { try { localStorage.setItem("hermea_ow_name", e.target.value.trim() || "Paweł"); } catch (err) {} drawOwners(); };
  if ($("#owMore")) $("#owMore").onclick = () => { OW.shown += 40; drawOwners(); };
  $("#owList").onclick = owClick;
  $("#owList").addEventListener("change", owNote);
}

// статистика звонков за неделю
function owStats(st) {
  if (!st || !st.calls) return "";
  const T = st.total, max = Math.max(1, ...st.days.map((d) => d.called + d.nocall + d.agreed + d.refused));
  const bars = st.days.map((d) => {
    const n = d.called + d.nocall + d.agreed + d.refused;
    const wd = parseIso(d.day).toLocaleDateString(LOCALE[LANG], { weekday: "short" }).replace(".", "");
    return `<div class="ow-bar-d" title="${esc(wd)}: ${n}"><div class="ow-bar-c" style="height:${Math.round(n / max * 100)}%">
      ${d.agreed ? `<i class="ok" style="flex:${d.agreed}"></i>` : ""}${d.called + d.refused + d.nocall ? `<i style="flex:${d.called + d.refused + d.nocall}"></i>` : ""}</div><small>${esc(wd)}</small></div>`;
  }).join("");
  const best = (st.districts || []).filter((x) => x.name !== "?").map((x) => `${esc(x.name)} ${t("st_of", { a: x.agreed, n: x.n })}`).join(" · ");
  return `<section class="ow-stats">
    <div class="ow-st"><b>${st.calls}</b><span>${t("st_calls")}</span></div>
    <div class="ow-st ok"><b>${T.agreed}</b><span>${t("st_agreed")}${st.rate != null ? ` · ${st.rate}%` : ""}</span></div>
    <div class="ow-st"><b>${T.refused}</b><span>${t("st_refused")}</span></div>
    <div class="ow-st"><b>${T.nocall}</b><span>${t("st_nocall")}</span></div>
    <div class="ow-bars">${bars}</div>
    ${best ? `<p class="ow-best">${t("st_best")} ${best}</p>` : ""}
  </section>`;
}
// та же квартира у агентств: итог «работает ли с агентствами» и ссылки на копии
function owOurs(a) { return ((a.copies || {}).items || []).some((c) => c.ours && c.how === "photo"); }
function owAgency(a) {
  const cp = a.copies, items = (cp && cp.items) || [], det = a.detail || {};
  const busy = OW.agBusy === a.id;
  const other = items.filter((c) => !c.ours);
  let v, cls = "";
  if (other.some((c) => c.how === "photo")) { v = t("ag_yes"); cls = "good"; }
  else if (other.length) v = t("ag_maybe");
  else if (det.neg) { v = t("ag_no"); cls = "bad"; }
  else if (det.pos) { v = t("ag_pos"); cls = "good"; }
  else v = cp ? t("ag_none") : t("ag_unk");
  const when = cp && cp.checked ? t("ag_checked", { d: parseIso(cp.checked).toLocaleDateString(LOCALE[LANG], { day: "numeric", month: "long" }) }) : "";
  const list = items.map((c) => `<li><button class="text-btn" type="button" data-act="agurl" data-url="${esc(c.url)}">${esc(c.agency || (c.src === "olx" ? "OLX" : "Otodom"))}</button>${c.src === "olx" ? `<i class="ow-src">OLX</i>` : ""}
    <span>${c.price ? zl(c.price) + " zł" : ""}</span><span class="hint">${esc(t(c.how === "photo" ? "ag_photo" : "ag_place"))}</span>${c.ours && c.how === "photo" ? `<i class="ow-ours">${t("ag_ours")}</i>` : ""}</li>`).join("");
  return `<section class="ow-ag">
    <h4>${t("ag_title")}${when ? ` <small>${esc(when)}</small>` : ""}</h4>
    <p class="ow-ag-v ${cls}">${esc(v)}</p>
    ${list ? `<ul class="ow-ag-list">${list}</ul><p class="ow-ag-note">${t("ag_note")}</p>` : ""}
    <button class="btn sm" type="button" data-act="copies" ${busy ? "disabled" : ""}>${esc(busy ? t("ag_checking") : cp ? t("ag_again") : t("ag_check"))}</button>
  </section>`;
}

function owRow(a) {
  const s = a.score || 0, heat = owHeat(s);
  const open = OW.open === a.id;
  const mk = a.market == null ? "" : `<span class="ow-mk ${a.market > 5 ? "hi" : a.market < -5 ? "lo" : ""}">${a.market > 0 ? "+" : ""}${a.market}%</span>`;
  const rooms = a.rooms ? `${a.rooms} ${LANG === "pl" ? "pok." : LANG === "uk" ? "кімн." : "комн."}` : "";
  const status = a.status || "new";
  const btns = status === "new"
    ? ["called", "nocall", "agreed", "refused", "hidden"]
    : status === "agreed" ? ["photo", "back"] : ["agreed", "called", "refused", "back"].filter((x) => x !== status);
  const btn = (k) => k === "photo" ? `<button class="btn-primary sm" type="button" data-act="photo">${t("ow_photo")}</button>`
    : k === "back" ? `<button class="text-btn" type="button" data-st="new">${t("ow_s_back")}</button>`
    : `<button class="btn ${k === "agreed" ? "ow-yes" : k === "refused" ? "ow-no" : ""}" type="button" data-st="${k}">${t("ow_s_" + k)}</button>`;
  return `<li class="ow-row ${heat}${open ? " open" : ""}${a.gone ? " gone" : ""}" data-id="${esc(a.id)}">
    <div class="ow-main">
      <div class="ow-score" title="${t("ow_" + heat)}"><b>${s}</b><i style="--k:${s / 100}"></i></div>
      ${a.img ? `<img class="ow-img" src="${esc(a.img)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<div class="ow-img"></div>`}
      <div class="ow-info">
        <div class="ow-t"><b>${esc(a.district || "")}${a.street ? ", " + esc(a.street) : ""}</b><span>${esc([rooms, a.area ? Math.round(a.area) + " м²" : ""].filter(Boolean).join(" · "))}</span>${a.src === "olx" ? `<i class="ow-src">OLX</i>` : ""}${owOurs(a) ? `<i class="ow-ours">${t("ag_ours")}</i>` : ""}${a.gone ? `<em>${t("ow_gone")}</em>` : ""}</div>
        ${a.src === "olx" && a.title ? `<div class="cl-sub">${esc(a.title)}</div>` : ""}
        <div class="ow-p"><span class="fact">${zl(a.total || a.price)} zł</span>${mk}${a.name ? `<span class="hint">${esc(a.name)}</span>` : ""}</div>
        <div class="ow-whys">${(a.why || []).map(owWhy).join("")}</div>
      </div>
      <div class="ow-acts">
        <button class="btn" type="button" data-act="url">${ICON.web} ${t(a.src === "olx" ? "ow_open_olx" : "ow_open")}</button>
        <button class="btn" type="button" data-act="script">${open ? t("ow_close") : t("ow_script")}</button>
      </div>
    </div>
    ${open ? `<div class="ow-more-box">
      <div class="ow-script"><pre id="owTxt">${esc(owScript(a))}</pre>
        <button class="text-btn" type="button" data-act="copy">${t("ow_copy")}</button>
        ${smsBox(a, a.id)}</div>
      <div class="ow-side">
        ${a.detail && a.detail.snippet ? `<p class="ow-snip">${esc(a.detail.snippet.replace(/[.\s…]+$/, ""))}…</p>` : ""}
        ${owLossBox(a)}
        ${owAgency(a)}
        <h4>${t("ow_obj")}</h4>
        <dl class="ow-obj">${owObjections(a).map(([q2, r]) => `<dt>${esc(q2)}</dt><dd>${esc(r)}</dd>`).join("")}</dl>
        <textarea class="pop-in ow-note" data-note="${esc(a.id)}" rows="2" placeholder="${esc(t("ow_note"))}">${esc(a.note || "")}</textarea>
        <div class="ow-btns">${btns.map(btn).join("")}<button class="text-btn" type="button" data-act="tocall">${t("cl_to_calls")}</button></div>
        <div class="ow-fu"><button class="btn sm" type="button" data-act="fuweek">${t("ow_fu_week")}</button>
          <label>${t("ow_fu_rented")} <input class="pop-in" type="date" data-fu="rented"></label></div>
      </div></div>` : ""}
  </li>`;
}

async function owClick(e) {
  const li = e.target.closest(".ow-row"); if (!li) return;
  const id = li.dataset.id, a = OW.data.items.find((x) => x.id === id); if (!a) return;
  if (e.target.closest(".sms-box")) return;
  const act = e.target.closest("[data-act]"), stb = e.target.closest("[data-st]");
  if (act) {
    const k = act.dataset.act;
    if (k === "url") return api("/api/open", { what: "url", url: a.url }).catch((err) => toast(err.message, true));
    if (k === "script") { OW.open = OW.open === id ? "" : id; return drawOwners(); }
    if (k === "agurl") return api("/api/open", { what: "url", url: act.dataset.url }).catch((err) => toast(err.message, true));
    if (k === "copies") {
      if (OW.agBusy) return;
      OW.agBusy = id; drawOwners();
      try {
        const r = await api("/api/owners", { op: "copies", id });
        Object.assign(a, { copies: r.copies, score: r.score, why: r.why });
        if (r.copies && r.copies.error && !(r.copies.items || []).length) toast(t("ag_err"), true);
      } catch (err) { toast(err.message, true); }
      OW.agBusy = ""; return drawOwners();
    }
    if (k === "copy") {
      try { await navigator.clipboard.writeText(owScript(a)); toast(t("ow_copied")); } catch (err) { toast(err.message, true); }
      return;
    }
    if (k === "fuweek") return owFollow(id, "za tydzień", t("ow_fu_week_note"));
    if (k === "tocall") {
      try { OW.calls = await api("/api/calls", { op: "from_owner", id }); OW.filter = "calls"; OW.callOpen = ""; drawOwners(true); toast(t("cl_added")); }
      catch (err) { toast(err.message, true); }
      return;
    }
    if (k === "photo") {
      try { await api("/api/create", { text: a.url, force: false, telegram: true, no_fee: true }); toast(t("ow_photo_ok")); setMode("photo"); }
      catch (err) { toast(err.message, true); }
      return;
    }
  }
  if (stb) {
    const st = stb.dataset.st;
    try {
      await api("/api/owners", { op: "status", id, status: st });
      const prev = a.status || "new";
      a.status = st;
      OW.data.counts[prev] = Math.max(0, (OW.data.counts[prev] || 0) - 1);
      OW.data.counts[st] = (OW.data.counts[st] || 0) + 1;
      if (st !== "agreed") OW.open = "";
      if (!RM) { li.classList.add("leaving"); setTimeout(drawOwners, 220); } else drawOwners();
    } catch (err) { toast(err.message, true); }
    return;
  }
  if (!e.target.closest("textarea, input, a, button")) { OW.open = OW.open === id ? "" : id; drawOwners(); }
}

// Перезвон из карточки: через неделю после отказа, или за месяц до конца договора, если сдал сам
async function owFollow(id, when, note) {
  try {
    OW.calls = await api("/api/calls", { op: "from_owner", id, when, note });
    const it = OW.calls.items.find((c) => c.status === "open" && c.url === (OW.data.items.find((x) => x.id === id) || {}).url);
    toast(t("ow_fu_ok", { d: it && it.remind ? clDay(it.remind) : "" }));
  } catch (err) { toast(err.message, true); }
}
function owFuDate(iso) {
  const end = new Date(iso + "T12:00:00");
  const call = new Date(end.getTime() - 30 * 864e5);
  const p = (n) => String(n).padStart(2, "0");
  return { when: `${p(call.getDate())}.${p(call.getMonth() + 1)}.${call.getFullYear()}`, end: end.toLocaleDateString(LOCALE[LANG], { day: "numeric", month: "long", year: "numeric" }) };
}

async function owNote(e) {
  const fu = e.target.closest("[data-fu=rented]");
  if (fu) {
    if (!fu.value) return;
    const id = fu.closest(".ow-row").dataset.id, d = owFuDate(fu.value);
    return owFollow(id, d.when, t("ow_fu_rented_note", { d: d.end }));
  }
  const ta = e.target.closest("[data-note]"); if (!ta) return;
  try {
    await api("/api/owners", { op: "status", id: ta.dataset.note, note: ta.value });
    const a = OW.data.items.find((x) => x.id === ta.dataset.note); if (a) a.note = ta.value;
    toast(t("ow_saved"));
  } catch (err) { toast(err.message, true); }
}

function owCnt(g) {
  if (g === "calls") return (OW.calls && OW.calls.due) || "";
  const d = OW.data || {};
  return OW_GROUP[g].reduce((s, k) => s + ((d.counts || {})[k] || 0), 0);
}
function owSegHtml() {
  return `<div class="seg" id="owSeg">${Object.keys(OW_GROUP).map((g) => `<button type="button" data-g="${g}" aria-pressed="${g === OW.filter}"${g === "calls" && owCnt("calls") ? ' class="due"' : ""}>${t("ow_f_" + g)} <small>${owCnt(g)}</small></button>`).join("")}</div>`;
}
function owSegClick(e) {
  const b = e.target.closest("[data-g]"); if (!b) return;
  OW.filter = b.dataset.g; OW.shown = 40; OW.open = "";
  try { localStorage.setItem("hermea_ow_filter", OW.filter); } catch (err) {}
  drawOwners(true);
}

// ---------------------------------------------------------------- перезвоны
function clDay(iso) {
  if (!iso) return "";
  const d = parseIso(iso), td = parseIso(OW.calls.today);
  const diff = Math.round((d - td) / 86400000);
  if (diff === 0) return t("cl_today");
  if (diff === 1) return t("cl_tomorrow");
  if (diff < 0) return t("cl_overdue", { d: d.toLocaleDateString(LOCALE[LANG], { day: "numeric", month: "short" }) });
  return d.toLocaleDateString(LOCALE[LANG], { weekday: "short", day: "numeric", month: "short" });
}
function clRow(c) {
  const open = OW.callOpen === c.id;
  const rooms = c.rooms ? `${c.rooms} ${LANG === "pl" ? "pok." : LANG === "uk" ? "кімн." : "комн."}` : "";
  const price = (c.price || 0) + (c.rent || 0);
  const place = [c.district, c.street].filter(Boolean).join(", ");
  const due = c.status === "open" && c.remind && c.remind <= OW.calls.today;
  return `<li class="cl-row${due ? " due" : ""}${c.status === "done" ? " done" : ""}${open ? " open" : ""}" data-id="${esc(c.id)}">
    <div class="cb-main">
      ${c.img ? `<img class="ow-img" src="${esc(c.img)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.visibility='hidden'">` : `<div class="ow-img"></div>`}
      <div class="ow-info">
        <div class="ow-t"><b>${esc(place || c.title || t("cl_no_title"))}</b><span>${esc([rooms, c.area ? Math.round(parseFloat(String(c.area).replace(",", "."))) + " м²" : "", price ? zl(price) + " zł" : ""].filter(Boolean).join(" · "))}</span></div>
        ${c.title && place ? `<div class="cl-sub">${esc(c.title)}</div>` : ""}
        ${c.note && !open ? `<div class="cl-note">${esc(c.note)}</div>` : ""}
      </div>
      <div class="cl-phone">${c.phone ? `<a href="tel:+48${esc(c.phone)}" class="cl-tel">${esc(c.phone_pretty)}</a>` : `<span class="hint">${t("cl_no_phone")}</span>`}
        ${c.remind ? `<span class="cl-when${due ? " due" : ""}">${esc(clDay(c.remind))}</span>` : ""}</div>
    </div>
    ${open ? `<div class="cl-edit">
      <label>${t("cl_phone")} <input class="pop-in" data-f="phone" value="${esc(c.phone_pretty || "")}" placeholder="535 016 721" inputmode="tel"></label>
      <label class="cl-n">${t("cl_note")} <textarea class="pop-in" data-f="note" rows="2">${esc(c.note || "")}</textarea></label>
      <div class="cl-dates">${t("cl_when")}
        ${["today", "tomorrow", "fri", "week"].map((k) => `<button class="cl-chip" type="button" data-when="${k}">${t("cl_w_" + k)}</button>`).join("")}
        <input class="pop-in" type="date" data-f="remind" value="${esc(c.remind || "")}">
        ${c.remind ? `<button class="text-btn" type="button" data-when="none">${t("cl_w_none")}</button>` : ""}</div>
      <div class="ow-btns">
        ${c.status === "open" ? `<button class="btn ow-yes" type="button" data-cl="done">${t("cl_done")}</button>` : `<button class="btn" type="button" data-cl="open">${t("cl_reopen")}</button>`}
        ${c.url ? `<button class="btn" type="button" data-cl="url">${ICON.web} Otodom</button>` : ""}
        ${c.phone ? `<button class="btn" type="button" data-cl="copy">${t("cl_copy_phone")}</button>` : ""}
        <button class="text-btn ow-no" type="button" data-cl="del">${t("cl_delete")}</button>
      </div>
      ${smsBox(c, c.id)}</div>` : ""}
  </li>`;
}
function clEmpty() {
  const ex = (OW_L[LANG] || OW_L.ru).cl_ex || [];
  return `<div class="cb-empty">
    <span class="cb-empty-ic"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h3l2 5-2.5 1.5a11 11 0 0 0 6 6L15 14l5 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/><path d="M15 3.5a6 6 0 0 1 5.5 5.5M15 7a2.5 2.5 0 0 1 2 2"/></svg></span>
    <div><b>${esc(t("cl_empty_t"))}</b><p>${esc(t("cl_empty_d"))}</p>
    <div class="cb-ex">${ex.map((x) => `<span>${esc(x)}</span>`).join("")}</div></div></div>`;
}
function drawCalls(first) {
  const box = $("#owners"), c = OW.calls || { items: [], today: "" };
  const q = (OW.cq || "").trim().toLowerCase(), qd = q.replace(/\D/g, "");
  let items = c.items;
  if (q) items = items.filter((x) => (qd.length >= 3 && (x.phone || "").includes(qd)) || `${x.street} ${x.district} ${x.title} ${x.note}`.toLowerCase().includes(q));
  const open = items.filter((x) => x.status === "open");
  const today = open.filter((x) => x.remind && x.remind <= c.today).sort((a, b) => a.remind.localeCompare(b.remind));
  const later = open.filter((x) => x.remind && x.remind > c.today).sort((a, b) => a.remind.localeCompare(b.remind));
  const nodate = open.filter((x) => !x.remind);
  const done = items.filter((x) => x.status === "done");
  const sec = (title, arr, cls) => arr.length ? `<h3 class="cards-h ${cls || ""}">${esc(title)} <small>${arr.length}</small></h3><ol class="ow-list">${arr.map(clRow).join("")}</ol>` : "";
  box.innerHTML = `<div class="sv-wrap ow-wrap">
    <div class="cl-head"><div><h1 class="display">${t("ow_title")}</h1><p class="sv-sub"><span>${esc(t("cl_sub"))}</span></p></div></div>
    <div class="ow-bar">${owSegHtml()}
      <input class="pop-in ow-q" id="clQ" type="search" placeholder="${esc(t("cl_find"))}" value="${esc(OW.cq || "")}"></div>
    <form class="cl-add" id="clAdd">
      <textarea class="pop-in" id="clText" rows="2" placeholder="${esc(t("cl_ph"))}"></textarea>
      <button class="btn-primary" type="submit" id="clGo">${t("cl_add")}</button>
    </form>
    <div id="clList">
      ${sec(t("cl_sec_today"), today, "new")}${sec(t("cl_sec_later"), later)}${sec(t("cl_sec_nodate"), nodate)}
      ${!today.length && !later.length && !nodate.length ? (q || done.length ? `<p class="ow-none">${q ? t("ow_none") : t("cl_empty")}</p>` : clEmpty()) : ""}
      ${done.length ? `<details class="cl-done"><summary>${t("cl_sec_done")} (${done.length})</summary><ol class="ow-list">${done.slice(0, 50).map(clRow).join("")}</ol></details>` : ""}
    </div></div>`;
  if (first) enter($("#clList"), ".cl-row");
  requestAnimationFrame(() => slideSeg($("#owSeg")));
  $("#owSeg").onclick = owSegClick;
  $("#clQ").oninput = (e) => { OW.cq = e.target.value; clearTimeout(OW.qt); OW.qt = setTimeout(() => { drawCalls(); const i = $("#clQ"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); }, 200); };
  const grow = () => { const a = $("#clText"); a.style.height = "auto"; a.style.height = Math.min(180, a.scrollHeight + 2) + "px"; };
  $("#clText").addEventListener("input", grow);
  $("#clText").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#clAdd").requestSubmit(); } });
  $("#clText").addEventListener("paste", () => setTimeout(() => { const v = $("#clText").value; if (/https?:\/\//.test(v) && /\d{3}[\s-]?\d{3}[\s-]?\d{3}|[a-zа-яіїє]{4,}\s*$/i.test(v.replace(/https?:\/\/\S+/, ""))) $("#clAdd").requestSubmit(); }, 30));
  $("#clAdd").onsubmit = async (e) => {
    e.preventDefault();
    const text = $("#clText").value.trim(); if (!text) return;
    $("#clGo").disabled = true; $("#clGo").textContent = t("cl_adding");
    try { OW.calls = await api("/api/calls", { op: "add", text }); OW.callOpen = OW.calls.items[0] && OW.calls.items[0].id; drawCalls(); }
    catch (err) { toast(err.message, true); $("#clGo").disabled = false; $("#clGo").textContent = t("cl_add"); }
  };
  $("#clList").onclick = clClick;
  $("#clList").addEventListener("change", clChange);
}
async function clSave(id, patch) {
  try { OW.calls = await api("/api/calls", Object.assign({ op: "update", id }, patch)); } catch (e) { toast(e.message, true); }
}
async function clClick(e) {
  const li = e.target.closest(".cl-row"); if (!li) return;
  const id = li.dataset.id, c = OW.calls.items.find((x) => x.id === id); if (!c) return;
  const w = e.target.closest("[data-when]"), b = e.target.closest("[data-cl]");
  if (e.target.closest("a.cl-tel, .sms-box")) return;
  if (w) {
    const k = w.dataset.when, td = parseIso(OW.calls.today);
    const add = (n) => { const d = new Date(td); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
    const val = k === "none" ? "" : k === "today" ? OW.calls.today : k === "tomorrow" ? add(1) : k === "week" ? add(7) : add(((5 - td.getDay() + 7) % 7) || 7);
    await clSave(id, { remind: val }); OW.callOpen = ""; return drawCalls();
  }
  if (b) {
    const k = b.dataset.cl;
    if (k === "url") return api("/api/open", { what: "url", url: c.url }).catch((err) => toast(err.message, true));
    if (k === "copy") { try { await navigator.clipboard.writeText(c.phone_pretty); toast(t("copied")); } catch (err) {} return; }
    if (k === "del") { try { OW.calls = await api("/api/calls", { op: "delete", id }); } catch (err) { toast(err.message, true); } return drawCalls(); }
    if (k === "done" || k === "open") { await clSave(id, { status: k }); OW.callOpen = ""; return drawCalls(); }
  }
  if (e.target.closest("input, textarea, button, a, label")) return;
  OW.callOpen = OW.callOpen === id ? "" : id; drawCalls();
}
async function clChange(e) {
  const f = e.target.closest("[data-f]"); if (!f) return;
  const li = e.target.closest(".cl-row");
  await clSave(li.dataset.id, { [f.dataset.f]: f.value });
  if (f.dataset.f === "remind") { OW.callOpen = ""; drawCalls(); } else toast(t("ow_saved"));
}

// счётчик «сегодня перезвонить» на вкладке
setInterval(() => {
  const b = document.querySelector('[data-mode="owners"]'); if (!b || !S.st) return;
  const n = S.st.calls_due || 0;
  b.dataset.due = n ? String(n) : "";
}, 2000);

async function owScan() {
  try { await api("/api/owners", { op: "scan" }); } catch (e) { toast(e.message, true); }
  setTimeout(() => ownersOpen(true), 600);
}

MODE_OPEN.owners = () => ownersOpen();
applyStatic();
if (SV.mode === "owners") setMode("owners", true);
