# Reading Russian-Empire and Romanian-era metric books (Bessarabia)

## Where to crop (fractions of a full two-page spread, for `trio.py --x0 --x1 --y0`)

The column positions shift between volumes: check one page with `heads.py` first, then adjust.

| Book part | Columns, left to right | Crop to read names |
|---|---|---|
| **Births** (Часть первая, о родившихся) | № (boys / girls) · date of birth · date of baptism · child's name · parents (rank, name, patronymic, surname, religion) · godparents · priest · witnesses | parents and godparents: about `0.22 0.50 0.14` (the trio default) |
| **Marriages** (Часть вторая, о бракосочетавшихся) | № · date · groom (rank, name, religion, which marriage, age) · bride (same) · who married them · sureties for the groom · sureties for the bride | groom and bride: about `0.10 0.55 0.12`, then the sureties on the right half |
| **Deaths** (Часть третья, об умерших) | № (m / f) · date of death · burial · deceased (rank, name, relatives) · age (years / months) · cause of death · priest who confessed · who buried · place of burial | `0.12 0.50 0.10` |

- **1830s–1850s colony books:** handwritten, often without a printed grid. Some are bilingual Moldovan/Russian (1838) or use a printed Moldovan form (1858).
- **Confession lists** (исповедные ведомости) list households with each person's age, which is useful for birth years.
- Each volume opens with a title page naming the church, village and year. Multi-village volumes have one title page per village, and **thumbnails show them as pages with large centred text**.

## Old orthography and abbreviations

- Letters: ъ (silent at word end), ѣ = е, і = и, ѳ = ф (Ѳеодоръ = Feodor), ѵ = и.
- `сынъ Чолаковъ` = "son of Cholakov" (an older surname form). `Петко Янчевъ` = Petko, son of Yancho.
- Ranks: колонистъ (colonist), поселянинъ (settler), запасный рядовой (reserve soldier), вдова / вдовецъ (widow / widower), девица (maiden), холостъ (bachelor).
- `первымъ / вторымъ бракомъ` = first / second marriage. `законнаго брака` = legitimate. `незаконнорожденный` = illegitimate.
- Common causes of death: горячка (fever), сухоты / чахотка (wasting / consumption), оспа (smallpox), коклюшъ (whooping cough), поносъ (diarrhoea), отъ старости (old age), родами (childbirth).
- Months: генварь/январь, февраль, мартъ, апрѣль, май, іюнь, іюль, августъ, сентябрь, октябрь, ноябрь, декабрь.

## Romanian-era books (1919 onwards)

- Romanian, sometimes written in Cyrillic in the first years. Names are Romanianised: Afanasie, Ioan, Gheorghe, Nicolae, Vasile, Dumitru/Dimitrie, Pantelei; surname Ciolac/Ciolacov.
- Key words: născut (born), botezat (baptised), părinţii (parents), naşii (godparents), cununat / căsătorit (married), mort / decedat / înmormântat (died / buried), vârsta (age), ani / luni (years / months), soţia (wife), fiul / fiica (son / daughter), văduv(ă) (widower/widow), colonist, Glăvani.

## Name equivalences (one person, several spellings)

Ioann = Ivan = Ioan = Joan = João · Afanasiy = Atanas = Tanas = Afanasie · Feodor = Todor = Teodor · Georgiy = Gheorghe = Georgi · Dimitriy = Mito = Mitya = Dumitru · Nikolai = Nicolae · Vasiliy = Vasile · Panteleimon = Pantelei · Anastasia ↔ Hristina (the same woman appears with both names) · Stefanida, Paraskeva, Zhelya, Dragana, Minka (Bulgarian women's names).

Surname variants must all be searched for: e.g. Чолак, Чолаков, Чолакогло, Чалакогло, Челак, Чулаков, Чолакоглу; Cholak, Ciolac, Ciolacov, Celac. In the 1830s–50s the same family can appear under a different clan name (e.g. Pasev or Yanchev).

## Dates

- Church books use the **Julian calendar**. Gregorian = Julian **+12 days** (1800–1899) or **+13 days** (1900–1923).
- Romania's civil switch was 1919, and the church's in Oct 1924. Romanian-era church entries before 1924 may still be Julian.
- Always record the date as written and note "Julian".
- Age at an event gives only an estimate: write "b. ~1887 (aged 22 in Oct 1909)", not "b. 1887".

## How to transcribe

For each relevant entry give:
1. image/scan number and entry number;
2. event and date (as written, Julian);
3. every name exactly as written, in Cyrillic or Latin script, then the transliteration;
4. ages, the marriage number, godparents or sureties, the priest;
5. a translation into the user's language;
6. any uncertain letters marked `(?)`, and alternative readings.

Never guess a name to make it fit a hypothesis. "Unclear" is a valid answer.
