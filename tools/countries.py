"""Country codes and names (EN, PT). Liquipedia uses ISO codes with a few
quirks (uk) in wikitext and English names in rendered pages; both map here
to an ISO 3166-1 alpha-2 code, which names the flag file."""

C = {
    "ar": ("Argentina", "Argentina"), "au": ("Australia", "Austrália"), "at": ("Austria", "Áustria"),
    "by": ("Belarus", "Belarus"), "be": ("Belgium", "Bélgica"), "ba": ("Bosnia and Herzegovina", "Bósnia e Herzegovina"),
    "br": ("Brazil", "Brasil"), "bg": ("Bulgaria", "Bulgária"), "ca": ("Canada", "Canadá"),
    "cl": ("Chile", "Chile"), "cn": ("China", "China"), "co": ("Colombia", "Colômbia"),
    "hr": ("Croatia", "Croácia"), "cz": ("Czech Republic", "Tchéquia"), "dk": ("Denmark", "Dinamarca"),
    "ee": ("Estonia", "Estônia"), "fi": ("Finland", "Finlândia"), "fr": ("France", "França"),
    "de": ("Germany", "Alemanha"), "gr": ("Greece", "Grécia"), "gt": ("Guatemala", "Guatemala"),
    "hk": ("Hong Kong", "Hong Kong"), "hu": ("Hungary", "Hungria"), "id": ("Indonesia", "Indonésia"),
    "in": ("India", "Índia"), "ie": ("Ireland", "Irlanda"), "il": ("Israel", "Israel"),
    "it": ("Italy", "Itália"), "jp": ("Japan", "Japão"), "kz": ("Kazakhstan", "Cazaquistão"),
    "kr": ("South Korea", "Coreia do Sul"), "xk": ("Kosovo", "Kosovo"), "lv": ("Latvia", "Letônia"),
    "lt": ("Lithuania", "Lituânia"), "my": ("Malaysia", "Malásia"), "mx": ("Mexico", "México"),
    "mn": ("Mongolia", "Mongólia"), "me": ("Montenegro", "Montenegro"), "nl": ("Netherlands", "Países Baixos"),
    "nz": ("New Zealand", "Nova Zelândia"), "mk": ("North Macedonia", "Macedônia do Norte"), "no": ("Norway", "Noruega"),
    "pe": ("Peru", "Peru"), "ph": ("Philippines", "Filipinas"), "pl": ("Poland", "Polônia"),
    "pt": ("Portugal", "Portugal"), "ro": ("Romania", "Romênia"), "ru": ("Russia", "Rússia"),
    "sa": ("Saudi Arabia", "Arábia Saudita"), "rs": ("Serbia", "Sérvia"), "sg": ("Singapore", "Singapura"),
    "sk": ("Slovakia", "Eslováquia"), "si": ("Slovenia", "Eslovênia"), "za": ("South Africa", "África do Sul"),
    "es": ("Spain", "Espanha"), "se": ("Sweden", "Suécia"), "ch": ("Switzerland", "Suíça"),
    "tw": ("Taiwan", "Taiwan"), "th": ("Thailand", "Tailândia"), "tr": ("Turkey", "Turquia"),
    "ua": ("Ukraine", "Ucrânia"), "gb": ("United Kingdom", "Reino Unido"), "us": ("United States", "Estados Unidos"),
    "uy": ("Uruguay", "Uruguai"), "uz": ("Uzbekistan", "Uzbequistão"), "vn": ("Vietnam", "Vietnã"),
    "ae": ("United Arab Emirates", "Emirados Árabes Unidos"), "jo": ("Jordan", "Jordânia"),
    "eg": ("Egypt", "Egito"), "ma": ("Morocco", "Marrocos"), "tn": ("Tunisia", "Tunísia"),
    "ve": ("Venezuela", "Venezuela"), "py": ("Paraguay", "Paraguai"), "do": ("Dominican Republic", "República Dominicana"),
    "pr": ("Puerto Rico", "Porto Rico"), "is": ("Iceland", "Islândia"), "lu": ("Luxembourg", "Luxemburgo"),
    "md": ("Moldova", "Moldávia"), "am": ("Armenia", "Armênia"), "ge": ("Georgia", "Geórgia"),
    "az": ("Azerbaijan", "Azerbaijão"), "kg": ("Kyrgyzstan", "Quirguistão"), "mo": ("Macau", "Macau"),
    "sct": ("Scotland", "Escócia"), "eng": ("England", "Inglaterra"), "wls": ("Wales", "País de Gales"),
}

# Liquipedia codes that are not ISO, and English names used on rendered pages.
ALIAS = {"uk": "gb", "en": "eng", "england": "eng", "scotland": "sct", "wales": "wls",
         "korea": "kr", "republic of korea": "kr", "usa": "us", "czechia": "cz",
         "united states of america": "us", "great britain": "gb", "türkiye": "tr",
         "russian federation": "ru", "bosnia & herzegovina": "ba", "viet nam": "vn"}
BY_NAME = {v[0].lower(): k for k, v in C.items()}

# Flag file for regions without an ISO code of their own (flag-icons names).
FLAG_FILE = {"eng": "gb-eng", "sct": "gb-sct", "wls": "gb-wls"}


def code(x):
    """Liquipedia code or English country name -> our code, or '' if unknown."""
    if not x:
        return ""
    k = x.strip().lower()
    k = ALIAS.get(k, k)
    if k in C:
        return k
    return BY_NAME.get(k, "")


def name(c, lang):
    if c not in C:
        return ""
    return C[c][0 if lang == "en" else 1]
