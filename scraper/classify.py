"""Keyword rules that sort each article into categories, actors and topics.

Edit the lists below to tune what the site picks up. Patterns are
case-insensitive regular expressions matched against title + summary.
"""
import re

# Article must match one of these to be kept at all.
RELEVANCE = [
    r"somaliland", r"hargeisa", r"hargeysa", r"berbera", r"burao", r"burco",
    r"borama", r"erigavo", r"ceerigaabo", r"las anod", r"laascaanood", r"zeila",
    r"أرض الصومال", r"صوماليلاند", r"هرجيسا", r"بربرة",
]

CATEGORIES = {
    "International Relations": [
        r"recogni[sz]", r"diplomat", r"ambassador", r"embass", r"envoy",
        r"foreign minist", r"foreign affairs", r"bilateral", r"\bmou\b",
        r"memorandum", r"official visit", r"state visit", r"summit", r"delegation",
        r"(?-i:\bU\.?N\.?\b)", r"united nations", r"african union", r"\bigad\b",
        r"congress", r"senat", r"state department", r"white house", r"parliament",
        r"treaty", r"agreement", r"accord", r"sovereign", r"statehood",
        r"independence", r"liaison office", r"representative office", r"consulate",
        r"talks", r"dialogue", r"relations", r"partnership", r"cooperation",
        r"اعتراف", r"سفير", r"reconnaissance", r"ambassadeur", r"tanıma", r"büyükelçi",
    ],
    "Geopolitics & Security": [
        r"red sea", r"bab[ -]el[ -]mandeb", r"gulf of aden", r"geopolit",
        r"strategic", r"naval", r"\bnavy\b", r"military", r"\bbase\b", r"security",
        r"houthi", r"al[ -]?shabaab", r"piracy", r"pirat", r"troops", r"defen[cs]e",
        r"conflict", r"clash", r"fighting", r"war\b", r"las anod", r"laascaanood",
        r"ssc[ -]khatumo", r"khatumo", r"rivalry", r"sea access", r"access to the sea",
        r"maritime", r"coast guard", r"weapon", r"arms", r"terror", r"border",
        r"influence", r"great power", r"البحر الأحمر", r"عسكري", r"قاعدة",
        r"mer rouge", r"militaire", r"kızıldeniz", r"askeri",
    ],
    "Economics & Trade": [
        r"econom", r"\btrade\b", r"trading", r"invest", r"\bport\b", r"corridor",
        r"dp world", r"export", r"import", r"livestock", r"camel", r"goats",
        r"remittance", r"shilling", r"currency", r"inflation", r"\bbank",
        r"budget", r"\btax", r"revenue", r"customs", r"\boil\b", r"\bgas\b",
        r"mining", r"mineral", r"lithium", r"energy", r"electricity", r"solar",
        r"telecom", r"telesom", r"zaad", r"dahabshiil", r"world bank", r"\bimf\b",
        r"\bgdp\b", r"business", r"free zone", r"airport", r"infrastructure",
        r"\broad\b", r"fisher", r"agricultur", r"drought", r"market", r"price",
        r"loan", r"grant", r"funding", r"aid\b", r"development",
        r"اقتصاد", r"استثمار", r"ميناء", r"تجارة", r"économ", r"investiss",
        r"ekonomi", r"yatırım", r"liman",
    ],
}

ACTORS = {
    "Somalia": [r"somalia\b", r"mogadishu", r"villa somalia", r"federal government of somalia"],
    "Ethiopia": [r"ethiopia", r"addis ababa", r"abiy"],
    "United States": [r"united states", r"\bu\.s\.", r"(?-i:\bUS\b)", r"\busa\b", r"washington", r"pentagon",
                      r"state department", r"congress", r"trump", r"americ", r"africom"],
    "United Kingdom": [r"united kingdom", r"\bu\.k\.", r"britain", r"british", r"london"],
    "UAE": [r"\buae\b", r"emirat", r"abu dhabi", r"dubai", r"dp world"],
    "Saudi Arabia": [r"saudi", r"riyadh"],
    "Qatar": [r"qatar", r"doha"],
    "Turkey": [r"turkey", r"türkiye", r"turkiye", r"turkish", r"ankara", r"erdogan", r"erdoğan"],
    "Egypt": [r"egypt", r"cairo"],
    "Djibouti": [r"djibouti"],
    "Eritrea": [r"eritrea", r"asmara"],
    "Kenya": [r"kenya", r"nairobi"],
    "Israel": [r"israel"],
    "Taiwan": [r"taiwan", r"taipei"],
    "China": [r"china", r"chinese", r"beijing"],
    "Russia": [r"russia", r"moscow", r"kremlin"],
    "Iran": [r"\biran", r"tehran"],
    "European Union": [r"european union", r"(?-i:\bEU\b)", r"brussels"],
    "African Union": [r"african union", r"(?-i:\bAU\b)"],
    "United Nations": [r"united nations", r"(?-i:\bUN\b)", r"security council"],
    "IGAD": [r"\bigad\b"],
    "Arab League": [r"arab league"],
    "World Bank / IMF": [r"world bank", r"\bimf\b", r"international monetary fund"],
    "Houthis": [r"houthi"],
}

TOPICS = {
    "Recognition": [r"recogni[sz]", r"statehood", r"sovereign", r"اعتراف", r"reconnaissance", r"tanıma"],
    "Ethiopia sea-access MoU": [r"\bmou\b", r"memorandum", r"sea access", r"access to the sea"],
    "Berbera port & corridor": [r"berbera port", r"port of berbera", r"berbera corridor", r"dp world", r"berbera"],
    "Military bases": [r"military base", r"naval base", r"\bbase\b"],
    "Red Sea security": [r"red sea", r"bab[ -]el[ -]mandeb", r"gulf of aden", r"houthi", r"piracy"],
    "Las Anod / SSC-Khatumo": [r"las anod", r"laascaanood", r"ssc[ -]khatumo", r"khatumo", r"\bsool\b"],
    "Taiwan ties": [r"taiwan"],
    "Elections & governance": [r"election", r"\bvote", r"guurti", r"parliament", r"president irro", r"cabinet"],
    "Livestock & agriculture": [r"livestock", r"camel", r"goats", r"agricultur", r"fisher"],
    "Finance, banking & remittances": [r"remittance", r"\bbank", r"shilling", r"currency", r"inflation", r"dahabshiil", r"zaad"],
    "Energy & mining": [r"\boil\b", r"\bgas\b", r"mining", r"mineral", r"lithium", r"energy", r"solar", r"electricity"],
    "Aid & development": [r"world bank", r"\bimf\b", r"\baid\b", r"donor", r"humanitarian", r"development"],
    "Investment & business": [r"invest", r"business", r"free zone", r"company", r"contract"],
}


def _compile(d):
    return {k: [re.compile(p, re.I) for p in v] for k, v in d.items()}


_REL = [re.compile(p, re.I) for p in RELEVANCE]
_CAT = _compile(CATEGORIES)
_ACT = _compile(ACTORS)
_TOP = _compile(TOPICS)


def is_relevant(text: str) -> bool:
    return any(p.search(text) for p in _REL)


def _score(text, table):
    out = {}
    for name, pats in table.items():
        n = sum(1 for p in pats if p.search(text))
        if n:
            out[name] = n
    return out


def classify(title: str, summary: str):
    text = f"{title} \n {summary}"
    cat_scores = _score(text, _CAT)
    # Title hits count double so the headline drives the category.
    for name, n in _score(title, _CAT).items():
        cat_scores[name] = cat_scores.get(name, 0) + n
    if cat_scores:
        top = max(cat_scores.values())
        # Keep every category that scores at least half the top score.
        categories = sorted([c for c, s in cat_scores.items() if s * 2 >= top],
                            key=lambda c: -cat_scores[c])
    else:
        categories = ["Other Somaliland news"]
    actors = sorted(_score(text, _ACT).keys())
    topics = sorted(_score(text, _TOP).keys())
    return categories, actors, topics


# ------------------------------------------------------------------ tone
# Event types (several can apply).
TYPES = {
    "recognition": [r"recogni[sz]", r"statehood", r"sovereign"],
    "diplomatic": [r"embass", r"ambassador", r"envoy", r"visit", r"summit", r"talks",
                   r"delegation", r"liaison", r"minister", r"meeting", r"\bmet\b"],
    "military": [r"military", r"\bbase\b", r"naval", r"troops", r"defen[cs]e", r"drone",
                 r"security cooperation", r"coast guard", r"airfield"],
    "economic": [r"invest", r"\btrade\b", r"\bport\b", r"corridor", r"export", r"loan",
                 r"grant", r"\baid\b", r"concession", r"energy", r"business", r"bank"],
    "condemnation": [r"condemn", r"reject", r"denounc", r"protest", r"violat", r"unlawful",
                     r"illegal", r"null and void", r"warn"],
    "threat": [r"threat", r"attack", r"strike", r"missile", r"clash", r"fighting", r"killed"],
}

# Cooperation (+) / conflict (−) lexicon, Goldstein-style. A story's tone is
# the clamped sum of matching weights (−10 … +10).
COOP = [
    (r"recogni[sz]e[sd]? somaliland|recogni[sz]ing somaliland|formal(ly)? recogni", 4),
    (r"\bsign(s|ed|ing)?\b|agreement|\bmou\b|accord", 2),
    (r"partnership|cooperat|collaborat|alliance|strategic ties", 2),
    (r"invest|loan|grant|fund(s|ed|ing)\b|financ", 2),
    (r"open(s|ed|ing)? (an? )?(embassy|office|consulate)|ambassador|envoy", 2),
    (r"welcome|support|praise|back(s|ed|ing)? somaliland", 1),
    (r"visit|talks|meet|delegation", 1),
]
CONF = [
    (r"condemn|denounc|reject|violat|unlawful|illegal|null and void|protest", -2),
    (r"cancel|expel|sever|annul|suspend|ban(s|ned)?\b|withdraw|recall", -3),
    (r"threat|attack|strike|missile|clash|fighting|killed", -4),
    (r"warn", -1),
]
_TYP = _compile(TYPES)
_COOP = [(re.compile(p, re.I), w) for p, w in COOP]
_CONF = [(re.compile(p, re.I), w) for p, w in CONF]

# Actors that have publicly opposed Somaliland's recognition or threatened it.
# When a negative story names one of them, its score is booked against that
# actor's relationship with Somaliland, not against the partner it criticises
# (e.g. "Somalia condemns Israel's recognition" lowers Somalia, not Israel).
OPPOSERS = {"Somalia", "Egypt", "Turkey", "African Union", "Saudi Arabia", "China",
            "Houthis", "Iran", "IGAD", "Arab League"}


def tone(title: str, summary: str, actors):
    text = f"{title} \n {summary}"
    types = sorted(_score(text, _TYP).keys())
    neg = sum(w for p, w in _CONF if p.search(text))
    pos = sum(w for p, w in _COOP if p.search(text))
    if neg and "condemnation" in types:
        pos = 0  # "rejects recognition" is not cooperation
    score = max(-10, min(10, pos + neg))
    dyad = {}
    opp = [a for a in actors if a in OPPOSERS]
    if score < 0 and opp and ({"condemnation", "threat"} & set(types)):
        for a in actors:
            dyad[a] = score if a in opp else 0
        if any(a not in opp for a in actors):
            types.append("outside-pressure")
    else:
        for a in actors:
            dyad[a] = score
    return score, sorted(set(types)), dyad
