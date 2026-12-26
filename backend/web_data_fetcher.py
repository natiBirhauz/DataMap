# backend/web_data_fetcher.py
"""
100% Live Internet Data Engine for DataMap (Zero Fake Projections, Zero Hardcoded Fact-Hoarding).
Pulls real country-level data directly from:
  1. World Bank Open Data REST API (official global statistics)
  2. Wikipedia Live Search + Wikitable Parser (English & Hebrew Wikipedia!)
"""
import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

# Country name (English & Hebrew) -> ISO-3 mapping for parsing live web/Wikipedia tables
COUNTRY_NAME_TO_ISO: Dict[str, str] = {
    "afghanistan": "AFG", "אפגניסטן": "AFG",
    "angola": "AGO", "אנגולה": "AGO",
    "albania": "ALB", "אלבניה": "ALB",
    "united arab emirates": "ARE", "uae": "ARE", "איחוד האמירויות": "ARE", "איחוד האמירויות הערביות": "ARE",
    "argentina": "ARG", "ארגנטינה": "ARG",
    "armenia": "ARM", "ארמניה": "ARM",
    "australia": "AUS", "אוסטרליה": "AUS",
    "austria": "AUT", "אוסטריה": "AUT",
    "azerbaijan": "AZE", "אזרבייג'ן": "AZE",
    "belgium": "BEL", "בלגיה": "BEL",
    "burkina faso": "BFA",
    "bangladesh": "BGD", "בנגלדש": "BGD",
    "bulgaria": "BGR", "בולגריה": "BGR",
    "bosnia and herzegovina": "BIH", "bosnia": "BIH", "בוסניה": "BIH",
    "belarus": "BLR", "בלארוס": "BLR",
    "bolivia": "BOL", "בוליביה": "BOL",
    "brazil": "BRA", "ברזיל": "BRA",
    "canada": "CAN", "קנדה": "CAN",
    "switzerland": "CHE", "שווייץ": "CHE", "שוויץ": "CHE",
    "chile": "CHL", "צ'ילה": "CHL",
    "china": "CHN", "people's republic of china": "CHN", "סין": "CHN",
    "cameroon": "CMR", "קמרון": "CMR",
    "democratic republic of the congo": "COD", "dr congo": "COD", "קונגו": "COD",
    "colombia": "COL", "קולומביה": "COL",
    "cuba": "CUB", "קובה": "CUB",
    "czech republic": "CZE", "czechia": "CZE", "צ'כיה": "CZE",
    "germany": "DEU", "גרמניה": "DEU",
    "denmark": "DNK", "דנמרק": "DNK",
    "algeria": "DZA", "אלג'יריה": "DZA",
    "ecuador": "ECU", "אקוודור": "ECU",
    "egypt": "EGY", "מצרים": "EGY",
    "spain": "ESP", "ספרד": "ESP",
    "ethiopia": "ETH", "אתיופיה": "ETH",
    "finland": "FIN", "פינלנד": "FIN",
    "france": "FRA", "צרפת": "FRA",
    "united kingdom": "GBR", "uk": "GBR", "britain": "GBR", "הממלכה המאוחדת": "GBR", "בריטניה": "GBR",
    "georgia": "GEO", "גאורגיה": "GEO",
    "ghana": "GHA", "גאנה": "GHA",
    "greece": "GRC", "יוון": "GRC",
    "guatemala": "GTM", "גואטמלה": "GTM",
    "hungary": "HUN", "הונגריה": "HUN",
    "indonesia": "IDN", "אינדונזיה": "IDN",
    "india": "IND", "הודו": "IND",
    "ireland": "IRL", "אירלנד": "IRL",
    "iran": "IRN", "איראן": "IRN",
    "iraq": "IRQ", "עיראק": "IRQ",
    "iceland": "ISL", "איסלנד": "ISL",
    "israel": "ISR", "ישראל": "ISR", "מדינת ישראל": "ISR",
    "italy": "ITA", "איטליה": "ITA",
    "jordan": "JOR", "ירדן": "JOR",
    "japan": "JPN", "יפן": "JPN",
    "kazakhstan": "KAZ", "קזחסטן": "KAZ",
    "kenya": "KEN", "קניה": "KEN",
    "south korea": "KOR", "korea, south": "KOR", "republic of korea": "KOR", "דרום קוריאה": "KOR", "קוריאה הדרומית": "KOR",
    "lebanon": "LBN", "לבנון": "LBN",
    "libya": "LBY", "לוב": "LBY",
    "morocco": "MAR", "מרוקו": "MAR",
    "mexico": "MEX", "מקסיקו": "MEX",
    "mali": "MLI", "מאלי": "MLI",
    "mongolia": "MNG", "מונגוליה": "MNG",
    "malaysia": "MYS", "מלזיה": "MYS",
    "nigeria": "NGA", "ניגריה": "NGA",
    "netherlands": "NLD", "הולנד": "NLD",
    "norway": "NOR", "נורווגיה": "NOR",
    "new zealand": "NZL", "ניו זילנד": "NZL",
    "peru": "PER", "פרו": "PER",
    "philippines": "PHL", "הפיליפינים": "PHL",
    "pakistan": "PAK", "פקיסטן": "PAK",
    "poland": "POL", "פולין": "POL",
    "portugal": "PRT", "פורטוגל": "PRT",
    "qatar": "QAT", "קטר": "QAT", "קטאר": "QAT",
    "romania": "ROU", "רומניה": "ROU",
    "russia": "RUS", "russian federation": "RUS", "רוסיה": "RUS",
    "saudi arabia": "SAU", "ערב הסעודית": "SAU", "סעודיה": "SAU",
    "sudan": "SDN", "סודאן": "SDN",
    "singapore": "SGP", "סינגפור": "SGP",
    "sweden": "SWE", "שוודיה": "SWE",
    "syria": "SYR", "סוריה": "SYR",
    "thailand": "THA", "תאילנד": "THA",
    "turkey": "TUR", "türkiye": "TUR", "טורקיה": "TUR",
    "taiwan": "TWN", "טאיוואן": "TWN",
    "ukraine": "UKR", "אוקראינה": "UKR",
    "uruguay": "URY", "אורוגוואי": "URY",
    "united states": "USA", "united states of america": "USA", "usa": "USA", "u.s.": "USA", "ארצות הברית": "USA", "ארה\"ב": "USA", "ארה״ב": "USA",
    "uzbekistan": "UZB", "אוזבקיסטן": "UZB",
    "venezuela": "VEN", "ונצואלה": "VEN",
    "vietnam": "VNM", "וייטנאם": "VNM",
    "south africa": "ZAF", "דרום אפריקה": "ZAF",
    "zambia": "ZMB", "זמביה": "ZMB",
    "zimbabwe": "ZWE", "זימבבואה": "ZWE",
}

WORLD_BANK_INDICATORS: List[Dict[str, Any]] = [
    {"keywords": ["gdp per capita", "income per capita", "תמ\"ג לנפש", "תמ״ג לנפש"], "code": "NY.GDP.PCAP.CD", "label": "GDP Per Capita in USD (World Bank Live)", "scale": 1.0},
    {"keywords": ["gdp", "gross domestic product", "תמ\"ג", "תמ״ג"], "code": "NY.GDP.MKTP.CD", "label": "Nominal GDP in Billions USD (World Bank Live)", "scale": 1e-9},
    {"keywords": ["population", "אוכלוסייה", "אוכלוסיה"], "code": "SP.POP.TOTL", "label": "Total Population in Millions (World Bank Live)", "scale": 1e-6},
    {"keywords": ["life expectancy", "תוחלת חיים"], "code": "SP.DYN.LE00.IN", "label": "Life Expectancy at Birth in Years (World Bank Live)", "scale": 1.0},
    {"keywords": ["co2", "carbon emissions", "פליטות פחמן"], "code": "EN.ATM.CO2E.PC", "label": "CO2 Emissions Metric Tons Per Capita (World Bank Live)", "scale": 1.0},
    {"keywords": ["renewable", "renewable energy", "אנרגיה מתחדשת"], "code": "EG.FEC.RNEW.ZS", "label": "Renewable Energy Share (% of Total, World Bank Live)", "scale": 1.0},
    {"keywords": ["forest", "יערות"], "code": "AG.LND.FRST.ZS", "label": "Forest Area (% of Land Area, World Bank Live)", "scale": 1.0},
    {"keywords": ["electricity", "חשמל"], "code": "EG.ELC.ACCS.ZS", "label": "Access to Electricity (% of Population, World Bank Live)", "scale": 1.0},
    {"keywords": ["military", "ביטחון", "תקציב ביטחון"], "code": "MS.MIL.XPND.GD.ZS", "label": "Military Expenditure (% of GDP, World Bank Live)", "scale": 1.0},
    {"keywords": ["inflation", "אינפלציה"], "code": "FP.CPI.TOTL.ZG", "label": "Annual Consumer Price Inflation % (World Bank Live)", "scale": 1.0},
    {"keywords": ["internet", "אינטרנט"], "code": "IT.NET.USER.ZS", "label": "Internet Users (% of Population, World Bank Live)", "scale": 1.0},
    {"keywords": ["tourism", "תיירות"], "code": "ST.INT.ARVL", "label": "Inbound Tourist Arrivals in Millions (World Bank Live)", "scale": 1e-6},
    {"keywords": ["unemployment", "אבטלה"], "code": "SL.UEM.TOTL.ZS", "label": "Unemployment Rate (% of Labor Force, World Bank Live)", "scale": 1.0},
]

# Helper mapping for common Hebrew topics -> canonical English Wikipedia search phrases
HEBREW_WIKI_HINTS = {
    "יהודים": "Jewish population by country",
    "יהודי": "Jewish population by country",
    "נובל": "List of Nobel laureates by country",
    "קפה": "List of countries by coffee consumption per capita",
    "אושר": "World Happiness Report",
    "זהב": "Gold reserve by country",
    "נפט": "List of countries by oil production",
    "חתולים": "List of countries by pet population",
    "אולימפיאדה": "All-time Olympic Games medal table",
    "גובה": "Average human height by country",
    "שוקולד": "List of countries by chocolate consumption",
    "אלכוהול": "List of countries by alcohol consumption per capita",
    "ביג מק": "Big Mac Index",
    "שחמט": "FIDE country rankings",
}

HEADERS = {"User-Agent": "DataMapLive/3.0 (https://github.com/natiBirhauz/DataMap)"}


def _keyword_matches(keyword: str, query: str) -> bool:
    kw = keyword.lower()
    if kw.isascii():
        return re.search(r"\b" + re.escape(kw) + r"\b", query) is not None
    return kw in query


def fetch_world_bank_live(query: str) -> Optional[List[Dict[str, Any]]]:
    """Queries the official World Bank Open Data API live for matching economic/demographic indicators."""
    q = query.lower().strip()
    matched = None
    best_len = -1
    for ind in WORLD_BANK_INDICATORS:
        for kw in ind["keywords"]:
            if _keyword_matches(kw, q) and len(kw) > best_len:
                best_len = len(kw)
                matched = ind
    if not matched:
        return None

    url = (
        f"https://api.worldbank.org/v2/country/all/indicator/{matched['code']}"
        "?date=2021:2024&format=json&per_page=1000"
    )
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if len(payload) < 2 or not isinstance(payload[1], list):
            return None
        valid_isos = set(COUNTRY_NAME_TO_ISO.values())
        seen = set()
        results = []
        for row in payload[1]:
            iso = row.get("countryiso3code")
            val = row.get("value")
            if iso and val is not None and iso in valid_isos and iso not in seen:
                seen.add(iso)
                results.append({
                    "country_code": iso,
                    "value": round(float(val) * matched["scale"], 2),
                    "label": matched["label"],
                    "source": "world_bank",
                })
        if len(results) >= 10:
            print(f"[WEB ENGINE] World Bank live returned {len(results)} countries for '{query}'.")
            return results
    except Exception as e:
        print(f"[WEB ENGINE WARN] World Bank live fetch failed: {e}")
    return None


def _strip_html(raw: str) -> str:
    cleaned = re.sub(r"<sup[^>]*>.*?</sup>", "", raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<style[^>]*>.*?</style>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = cleaned.replace("&nbsp;", " ").replace("&#160;", " ").replace("&amp;", "&").replace("&minus;", "-")
    cleaned = re.sub(r"\[[^\]]*\]", "", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _parse_numeric(cell_text: str) -> Optional[float]:
    text = cell_text.strip()
    if not text:
        return None
    # Reject year-only cells like 2023 or ranges like 2020-2024
    if re.fullmatch(r"(19|20)\d{2}", text):
        return None
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", text)
    if not m:
        return None
    num_str = m.group(0).replace(",", "")
    try:
        val = float(num_str)
    except ValueError:
        return None
    lower = text.lower()
    if "billion" in lower:
        val *= 1e9
    elif "million" in lower:
        val *= 1e6
    return round(val, 2)


def _match_country_iso(cell_text: str) -> Optional[str]:
    clean = re.sub(r"[^a-zA-Z\u0590-\u05FF'\"״\s.-]", "", cell_text).strip().lower()
    if clean in COUNTRY_NAME_TO_ISO:
        return COUNTRY_NAME_TO_ISO[clean]
    # Try stripping trailing footnotes or parenthetical text
    clean_short = re.sub(r"\s*\(.*?\)", "", cell_text).strip().lower()
    clean_short = re.sub(r"[^a-zA-Z\u0590-\u05FF'\"״\s.-]", "", clean_short).strip()
    if clean_short in COUNTRY_NAME_TO_ISO:
        return COUNTRY_NAME_TO_ISO[clean_short]
    return None


def _extract_table_from_wikipedia_page(lang: str, page_title: str) -> Optional[List[Dict[str, Any]]]:
    params = urllib.parse.urlencode({
        "action": "parse",
        "page": page_title,
        "prop": "text",
        "format": "json",
        "redirects": 1,
    })
    url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        html = data.get("parse", {}).get("text", {}).get("*", "")
        if not html:
            return None

        best_rows: List[Dict[str, Any]] = []
        for table_html in re.findall(r"<table[^>]*class=\"[^\"]*wikitable[^\"]*\"[^>]*>.*?</table>", html, flags=re.DOTALL | re.IGNORECASE):
            parsed_by_iso: Dict[str, float] = {}
            for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, flags=re.DOTALL | re.IGNORECASE):
                cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.DOTALL | re.IGNORECASE)
                if len(cells) < 2:
                    continue
                texts = [_strip_html(c) for c in cells]
                iso = None
                country_col_idx = -1
                for idx, t in enumerate(texts[:3]):
                    found = _match_country_iso(t)
                    if found:
                        iso = found
                        country_col_idx = idx
                        break
                if not iso or iso in parsed_by_iso:
                    continue
                # Extract first numeric value to the right of the country column
                for t in texts[country_col_idx + 1:]:
                    val = _parse_numeric(t)
                    if val is not None:
                        parsed_by_iso[iso] = val
                        break
            if len(parsed_by_iso) > len(best_rows):
                best_rows = [
                    {
                        "country_code": iso,
                        "value": val,
                        "label": f"{page_title} (Wikipedia Live)",
                        "source": "wikipedia_live",
                    }
                    for iso, val in parsed_by_iso.items()
                ]
        if len(best_rows) >= 8:
            return best_rows
    except Exception as e:
        print(f"[WEB ENGINE WARN] Wikipedia parse error for '{page_title}': {e}")
    return None


def fetch_wikipedia_live(query: str) -> Optional[List[Dict[str, Any]]]:
    """
    Searches live Wikipedia (English + Hebrew) for country-level statistical tables
    and extracts real country metrics directly from live web pages.
    """
    q = query.strip()
    if not q:
        return None

    has_hebrew = bool(re.search(r"[\u0590-\u05FF]", q))
    search_attempts: List[tuple[str, str]] = []

    if has_hebrew:
        for he_kw, en_hint in HEBREW_WIKI_HINTS.items():
            if he_kw in q:
                search_attempts.append(("en", en_hint))
                break
        search_attempts.append(("he", f"{q} לפי מדינה"))
        search_attempts.append(("he", q))
    else:
        search_attempts.append(("en", f"{q} by country"))
        search_attempts.append(("en", f"List of countries by {q}"))
        search_attempts.append(("en", q))

    stop = {"by", "country", "countries", "list", "of", "the", "per", "capita", "in", "world", "average", "total", "number", "consumption", "rate", "share", "index"}
    query_terms = [
        w.lower() for w in re.findall(r"[a-zA-Z]{3,}", search_attempts[0][1])
        if w.lower() not in stop
    ]

    seen_pages = set()
    for lang, search_q in search_attempts:
        params = urllib.parse.urlencode({
            "action": "query",
            "list": "search",
            "srsearch": search_q,
            "srlimit": 5,
            "format": "json",
        })
        url = f"https://{lang}.wikipedia.org/w/api.php?{params}"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            hits = payload.get("query", {}).get("search", [])
            for hit in hits:
                title = hit.get("title", "")
                key = f"{lang}:{title}"
                if not title or key in seen_pages:
                    continue
                if lang == "en" and query_terms:
                    title_low = title.lower()
                    if not any(term in title_low for term in query_terms):
                        continue
                seen_pages.add(key)
                rows = _extract_table_from_wikipedia_page(lang, title)
                if rows:
                    print(f"[WEB ENGINE] Wikipedia ({lang}) live extracted {len(rows)} countries from '{title}'.")
                    return rows
        except Exception as e:
            print(f"[WEB ENGINE WARN] Wikipedia search ({lang}) error: {e}")
            continue

    return None


def fetch_live_internet_data(query: str) -> Optional[List[Dict[str, Any]]]:
    """
    Zero-key live internet data pipeline (NO hardcoded fact hoarding, NO fake projections):
    1. Official World Bank Open Data API
    2. Live Wikipedia Country Table Extraction (EN + HE)
    """
    wb = fetch_world_bank_live(query)
    if wb:
        return wb
    return fetch_wikipedia_live(query)
