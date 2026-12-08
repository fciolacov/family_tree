/* Shared sample data: the public direct line, Ahnentafel-numbered (1 = João, 2n = father, 2n+1 = mother).
   status: proven | probable | ghost (inferred from a patronymic). Cyrillic is always paired with its Latin form. */
window.FAM = {
  1:{n:"João (Ioann) Cholak / Ciolacov", cy:"Иоанн Чолак", lat:"Ioann Cholak", d:"1 mar 1912 – 9 jan 1987", y:"1912–1987", p:"Glavan → São Paulo", s:"proven",
     t:"Nasceu em Glavan (Bessarábia) e foi batizado em 2 mar 1912 pelo padre Nikolai Stoykov. Chegou a Santos em 5 jan 1926 (\"Joan, 13\"). Casou com Carmen Sanchez em 18 dez 1937 e morreu em São Paulo."},
  2:{n:"Afanasiy (Atanas) Ivanov Cholak", cy:"Афанасий Иванов Чолак", lat:"Afanasiy Ivanov Cholak", d:"n. 12 ago 1887", y:"1887–", p:"Glavan → São Paulo", s:"proven",
     t:"Aparece nos róis de confissão de Glavan de 1911 (22 anos) e 1916 (27). Emigrou com a família em 1926 pelo navio Atlanta (Trieste → Santos)."},
  3:{n:"Anastasia (Hristina) Nikolaeva Topal", cy:"Анастасия Николаева", lat:"Anastasia Nikolaeva", d:"n. ~1887", y:"~1887–", p:"Glavan", s:"proven",
     t:"Primeira esposa de Afanasiy e mãe de Dimitriy (1910–1911) e de João. Ainda viva em 1916."},
  4:{n:"Ivan Ivanov Cholak", cy:"Иванъ Ивановъ Чолакъ", lat:"Ivan Ivanov Cholak", d:"n. 19 out 1861", y:"1861–", p:"Glavan → Nova Bessarábia, SP?", s:"proven",
     t:"49 anos em 1911 e 54 em 1916; o \"Joan Ciolacov, 64\" da lista do navio de 1926."},
  5:{n:"Anna Afanasieva", cy:"Анна Афанасьева", lat:"Anna Afanasieva", d:"n. ~1863", y:"~1863–", p:"Glavan → São Paulo?", s:"proven",
     t:"48 anos em 1911 e 52 em 1916; a \"Anna, 63\" do navio de 1926."},
  6:{n:"Nikolai Topal", cy:"Николай Топал", lat:"Nikolai Topal", d:"?", y:"?", p:"Glavan", s:"ghost",
     t:"Conhecido só pelo patronímico de Anastasia (Nikolaeva) e pelo sobrenome Topal."},
  8:{n:"Yanko (Ioann) Doychev Cholakov", cy:"Янко Дойчевъ Чолаковъ", lat:"Yanko Doychev Cholakov", d:"n. ~1823", y:"~1823–", p:"Staryi Troyan → Glavan (1847)", s:"probable",
     t:"Batismo de Ioann, out 1861: filho do colono Ioann Doychev Cholakov. No censo de 1850, família 92, \"transferido de Staryi Troyan em 1847\"."},
  9:{n:"Stoya (Stefanida) Staneva", cy:"Стоя Станева", lat:"Stoya Staneva", d:"n. ~1825", y:"~1825–", p:"Glavan", s:"probable",
     t:"Esposa de Yanko no censo de 1850 (25 anos) e mãe no batismo de 1861."},
  10:{n:"Afanasiy", cy:"Афанасий", lat:"Afanasiy", d:"?", y:"?", p:"?", s:"ghost", t:"Pai de Anna, deduzido do patronímico Afanasieva."},
  16:{n:"Doycho (Docho) Cholakov", cy:"Дойчо Чолаков", lat:"Doycho Cholakov", d:"~1800?", y:"~1800?", p:"Staryi Troyan?", s:"ghost",
     t:"Deduzido do patronímico Doychev de Yanko."}
};
window.STATUS = {proven:"Comprovado", probable:"Muito provável", ghost:"Deduzido do patronímico", none:"A pesquisar"};
