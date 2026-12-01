/* Тексты для собственника на четырёх языках: скрипт звонка, три SMS, ответы на возражения.
   Язык — список «Язык текстов» во вкладке «Собственники» (owTl), цифры простоя — owLoss из owners.js.
   Чтобы поправить формулировку, достаточно этого файла: логика окна в owners.js.
   Грузится перед owners.js; owName и owLoss из owners.js вызываются только при показе. */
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
function owSms(x, kind) { return OW_TEXT[owTl()].sms(kind, owCtx(x)); }
function owObjections(a) { return OW_TEXT[owTl()].obj(owCtx(a || {})); }
