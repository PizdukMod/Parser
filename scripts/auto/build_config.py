import base64
import json
import os
import re
import sys
import time
import uuid
from urllib.parse import parse_qs, unquote

import requests

# Источник подписки (vless:// и hysteria2:// ссылки). Не должен совпадать с файлом назначения.
SUB_URL = "https://github.com/PizdukMod/PizdukVPN/raw/refs/heads/main/sub"

REPO = "PizdukMod/PizdukVPN"
BRANCH = "main"
FILE_PATH = 'sub.auto'

GITHUB_API = f"https://api.github.com/repos/{REPO}/contents/{FILE_PATH}"

REMARKS = '🏴PizdukVPN💣Авто😎выбор'
# Дополнительные автовыборы по протоколам.
HY2_REMARKS = '🏴 Автовыбор Hy2'
VLESS_REMARKS = '🏴Автовыбор Vless'

# ---------------------------------------------------------------------------
# Дополнительные автовыборы
# ---------------------------------------------------------------------------

# Автовыборы по протоколам (SS / VMess / Trojan / AmneziaWG) и по YouTube.
# Включено только в "чёрных" списках (build_config, bahapp).
EXTRA_AUTOSELECTS = True
PROTO_FLAG = '🏴'
PROTO_TITLES = [("ss", "SS"), ("vmess", "VMess"), ("trojan", "trojan"), ("awg", "AmneziaWG")]

# YouTube: берутся конфиги, в названии которых есть Youtube, YT или смайлик 📺.
YT_REMARKS = '📺 Автовыбор Youtube 📺'
# Тот же набор, но проверка идёт через youtube generate_204 (в названии это не пишется).
YT204_REMARKS = '📺 Автовыбор Youtube204 📺'
YT204_PROBE_URL = "https://www.youtube.com/generate_204"

# Автовыборы конфигураций Gemini / AI.
GEMINI_REMARKS = "🤖 Автовыбор Gemini 🤖"
GEMINI204_REMARKS = "🤖 Автовыбор Gemini204 🤖"
GEMINI204_PROBE_URL = "https://gemini.google.com/generate_204"

# 🤖📺 Автовыбор ЮГ: конфиги с YT / AI в названии или со смайликами 🤖 📺.
YG_REMARKS = '🤖📺 Автовыбор ЮГ 📺🤖'

# Автовыборы по сервисам: берутся ВСЕ конфиги подписки, отличается только адрес проверки.
TIKTOK_REMARKS = '🎵 Автовыбор TikTok 🎵'
TIKTOK_PROBE_URL = "https://www.tiktok.com/"
INSTAGRAM_REMARKS = '📷 Автовыбор Instagram 📷'
INSTAGRAM_PROBE_URL = "https://www.instagram.com/"
TELEGRAM_REMARKS = '💬 Автовыбор Telegram 💬'
TELEGRAM_PROBE_URL = "https://web.telegram.org/"
MAX_REMARKS = '🤡 Автовыбор Макс 🤡'
MAX_PROBE_URL = "https://max.ru/"

# Автовыборы по странам: страна определяется по флагу-эмодзи в названии конфига.
COUNTRY_AUTOSELECTS = True
# Минимум серверов в стране, чтобы делать для неё автовыбор (1 = для любой).
COUNTRY_MIN_NODES = 1

PROTOCOLS = ("vless", "hy2", "ss", "vmess", "trojan", "awg")

COUNTRY_NAMES = {
    "AD": "Андорра", "AE": "ОАЭ", "AF": "Афганистан", "AL": "Албания", "AM": "Армения",
    "AR": "Аргентина", "AT": "Австрия", "AU": "Австралия", "AZ": "Азербайджан",
    "BA": "Босния и Герцеговина", "BD": "Бангладеш", "BE": "Бельгия", "BG": "Болгария",
    "BH": "Бахрейн", "BO": "Боливия", "BR": "Бразилия", "BY": "Беларусь", "CA": "Канада",
    "CH": "Швейцария", "CL": "Чили", "CN": "Китай", "CO": "Колумбия", "CR": "Коста-Рика",
    "CY": "Кипр", "CZ": "Чехия", "DE": "Германия", "DK": "Дания", "DO": "Доминикана",
    "DZ": "Алжир", "EC": "Эквадор", "EE": "Эстония", "EG": "Египет", "ES": "Испания",
    "FI": "Финляндия", "FR": "Франция", "GB": "Великобритания", "GE": "Грузия", "GH": "Гана",
    "GR": "Греция", "HK": "Гонконг", "HR": "Хорватия", "HU": "Венгрия", "ID": "Индонезия",
    "IE": "Ирландия", "IL": "Израиль", "IN": "Индия", "IQ": "Ирак", "IR": "Иран",
    "IS": "Исландия", "IT": "Италия", "JM": "Ямайка", "JO": "Иордания", "JP": "Япония",
    "KE": "Кения", "KG": "Киргизия", "KH": "Камбоджа", "KR": "Южная Корея", "KW": "Кувейт",
    "KZ": "Казахстан", "LB": "Ливан", "LI": "Лихтенштейн", "LK": "Шри-Ланка", "LT": "Литва",
    "LU": "Люксембург", "LV": "Латвия", "MA": "Марокко", "MC": "Монако", "MD": "Молдова",
    "ME": "Черногория", "MK": "Северная Македония", "MN": "Монголия", "MT": "Мальта",
    "MX": "Мексика", "MY": "Малайзия", "NG": "Нигерия", "NL": "Нидерланды", "NO": "Норвегия",
    "NP": "Непал", "NZ": "Новая Зеландия", "OM": "Оман", "PA": "Панама", "PE": "Перу",
    "PH": "Филиппины", "PK": "Пакистан", "PL": "Польша", "PR": "Пуэрто-Рико",
    "PT": "Португалия", "QA": "Катар", "RO": "Румыния", "RS": "Сербия", "RU": "Россия",
    "SA": "Саудовская Аравия", "SE": "Швеция", "SG": "Сингапур", "SI": "Словения",
    "SK": "Словакия", "TH": "Таиланд", "TJ": "Таджикистан", "TM": "Туркменистан",
    "TR": "Турция", "TW": "Тайвань", "UA": "Украина", "US": "США", "UY": "Уругвай",
    "UZ": "Узбекистан", "VE": "Венесуэла", "VN": "Вьетнам", "ZA": "ЮАР",
}

# Сайт для проверки соединения (раньше был gstatic). Можно переопределить через env PROBE_URL.
PROBE_URL = os.environ.get("PROBE_URL", "https://cp.cloudflare.com/generate_204")
PROBE_INTERVAL = "1m"

# Максимум серверов в одном автовыборе (чтобы клиент не тонул в пробах). 0 = без лимита.
try:
    MAX_NODES = int(os.environ.get("MAX_NODES", "200"))
except ValueError as exc:
    raise ValueError("MAX_NODES должен быть целым числом") from exc
if MAX_NODES < 0:
    raise ValueError("MAX_NODES не может быть отрицательным")

HEADER = '#profile-title: PizdukVPN Автовыбор🖤\n#profile-update-interval: 6\n#profile-web-page-url: https://t.me/PizMod\n#support-url: https://t.me/Harachok\n#announce: base64: 8J+YjtCi0LXQu9C10LPRgNCw0Lwg0LrQsNC90LDQuzogQFBpek1vZPCfmI4K4oC877iP0JXRgdC70Lgg0L3QtSDQv9C+0YDRgtC40YDRg9C10YLRgdGPINC60L7QvdGE0LjQsyDQuNGB0L/QvtC70YzQt9GD0LnRgtC1INCQ0JvQrNCi0JXQoNCd0JDQotCY0JLQndCj0K4g0YHRgdGL0LvQutGDIOKAvO+4jw==\n'

# Токен: в workflow env: GH_TOKEN: ${{ secrets.PIZDUK_PAT }}
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()

# ---------------------------------------------------------------------------
# Маршрутизация
# ---------------------------------------------------------------------------

# Российские сайты и сервисы - напрямую, мимо VPN.
RU_DIRECT_DOMAINS = [
    "geosite:category-ru",
    "geosite:category-gov-ru",
    "geosite:yandex",
    "geosite:vk",
    "geosite:mailru",
    "regexp:.*\\.ru$",
    "regexp:.*\\.su$",
    "regexp:.*\\.xn--p1ai$",   # .рф
    "regexp:.*\\.xn--p1acf$",  # .рус
    "domain:sberbank.com",
    "domain:tinkoff.ru",
    "domain:gosuslugi.ru",
    "domain:2gis.com",
    "domain:wildberries.ru",
    "domain:ozon.ru",
]

# Реклама (вкл. рекламные домены Google/YouTube) - в blackhole.
AD_BLOCK_DOMAINS = [
    "geosite:category-ads-all",
    # рекламные домены Google / YouTube
    "domain:doubleclick.net",
    "domain:googleadservices.com",
    "domain:googlesyndication.com",
    "domain:googletagservices.com",
    "domain:googletagmanager.com",
    "domain:google-analytics.com",
    "domain:adservice.google.com",
    "domain:pagead2.googlesyndication.com",
    "domain:googleads.g.doubleclick.net",
    "domain:static.doubleclick.net",
    "domain:ad.youtube.com",
    "domain:ads.youtube.com",
    "domain:youtube.cleverads.vn",
    "domain:imasdk.googleapis.com",
    "domain:admob.com",
    "domain:app-measurement.com",
    # популярные рекламные сети
    "domain:adnxs.com",
    "domain:adsrvr.org",
    "domain:criteo.com",
    "domain:taboola.com",
    "domain:outbrain.com",
    "domain:moatads.com",
    "domain:scorecardresearch.com",
    "domain:unityads.unity3d.com",
    "domain:applovin.com",
    "domain:mopub.com",
    "domain:inmobi.com",
    "domain:adcolony.com",
    "domain:vungle.com",
    "domain:ironsrc.com",
    "domain:supersonicads.com",
    "domain:chartboost.com",
    "domain:facebook.net",
    "domain:an.facebook.com",
    # российская реклама
    "domain:an.yandex.ru",
    "domain:awaps.yandex.net",
    "domain:mc.yandex.ru",
    "domain:adfox.yandex.ru",
    "domain:adfox.ru",
    "domain:yabs.yandex.ru",
    "domain:ad.mail.ru",
    "domain:top-fwz1.mail.ru",
    "domain:mytarget.my.com",
    "domain:target.my.com",
    "domain:ads.vk.com",
    "domain:ad.adriver.ru",
    "domain:begun.ru",
]


def classify(line):
    """Определяет протокол по ссылке или возвращает None."""
    low = line.lower()
    if low.startswith("vless://"):
        return "vless"
    if low.startswith(("hysteria2://", "hy2://")):
        return "hy2"
    if low.startswith("vmess://"):
        return "vmess"
    if low.startswith("trojan://"):
        return "trojan"
    if low.startswith("ss://"):
        return "ss"
    if low.startswith(("awg://", "amneziawg://")):
        return "awg"
    # AmneziaWG в формате wireguard://...&jc=..&s1=.. (признак - параметр jc)
    if low.startswith(("wireguard://", "wg://")) and "jc=" in low:
        return "awg"
    return None


def fetch_subscription():
    """Возвращает {протокол: [ссылки]}, без дублей, порядок сохраняется."""
    last_err = None
    for attempt in range(4):
        try:
            r = requests.get(
                SUB_URL, timeout=20, headers={"User-Agent": "PizdukVPN-autoselect"}
            )
            r.raise_for_status()
            break
        except requests.RequestException as e:
            last_err = e
            print(f"fetch attempt {attempt + 1} failed: {e}", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
    else:
        raise last_err

    raw = r.text.strip()

    try:
        decoded = base64.b64decode(
            raw + "=" * (-len(raw) % 4)
        ).decode("utf-8")
        if "://" not in decoded:
            decoded = raw
    except Exception:
        decoded = raw

    result = {p: [] for p in PROTOCOLS}
    seen = set()
    for line in decoded.splitlines():
        line = line.strip()
        proto = classify(line)
        if not proto:
            continue
        # дубль = та же ссылка без имени (#...)
        key = line.partition("#")[0]
        if key in seen:
            continue
        seen.add(key)
        result[proto].append(line)
    return result


def slugify_tag(name, used):
    """Делает уникальный тег. used - dict {тег: исходное имя конфига}."""
    base = name.replace(" ", "_") or "node"
    tag = base
    i = 1
    while tag in used:
        i += 1
        tag = base + "_" + str(i)
    used[tag] = name
    return tag


def b64decode_loose(s):
    """base64 (обычный или urlsafe, без паддинга) -> bytes."""
    s = unquote(s.strip())
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.replace("+", "-").replace("/", "_"))


def split_host_port(hostpart, default_port=None):
    """Разбирает host:port и [IPv6]:port."""
    hostpart = hostpart.strip().rstrip("/")
    if hostpart.startswith("["):
        host, separator, rest = hostpart[1:].partition("]")
        if not separator or (rest and not rest.startswith(":")):
            raise ValueError("invalid bracketed host")
        port_raw = rest[1:] if rest.startswith(":") else ""
    else:
        host, separator, port_raw = hostpart.rpartition(":")
        if not separator:
            host, port_raw = hostpart, ""
    if not host:
        raise ValueError("no host")
    if not port_raw:
        if default_port is None:
            raise ValueError("no port")
        port_raw = str(default_port)
    return host, port_raw


def parse_port(value):
    """Проверяет порт и возвращает его как целое число."""
    try:
        port = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid port") from exc
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    return port


def normalize_hop_ports(value):
    """Проверяет список/диапазон UDP-портов Hysteria2."""
    parts = [part.strip() for part in value.split(",") if part.strip()]
    if not parts:
        raise ValueError("empty UDP port range")
    for part in parts:
        bounds = part.split("-")
        if len(bounds) not in (1, 2):
            raise ValueError("invalid UDP port range")
        start = parse_port(bounds[0])
        if len(bounds) == 2:
            end = parse_port(bounds[1])
            if end < start:
                raise ValueError("UDP port range end is less than start")
    # Формат, используемый текущим генератором для Hysteria2.
    return "-".join(parts)


def build_stream(q, host, network, security):
    """streamSettings для vless / vmess / trojan. q(key, default) - доступ к параметрам."""
    ss = {"network": network, "security": security}

    if security == "reality":
        ss["realitySettings"] = {
            "serverName": q("sni"),
            "fingerprint": q("fp", "chrome"),
            "publicKey": q("pbk"),
            "shortId": q("sid"),
            "spiderX": q("spx", ""),
        }
    elif security == "tls":
        tls = {
            "serverName": q("sni") or q("host") or host,
            "fingerprint": q("fp", "chrome"),
        }
        alpn_raw = q("alpn")
        if alpn_raw:
            tls["alpn"] = alpn_raw.split(",")
        if q("allowInsecure").casefold() in ("1", "true"):
            tls["allowInsecure"] = True
        ss["tlsSettings"] = tls

    if network == "grpc":
        ss["grpcSettings"] = {"serviceName": q("serviceName", q("path", ""))}
    elif network == "ws":
        host_header = q("host", "")
        ss["wsSettings"] = {
            "path": q("path", "/"),
            "headers": {"Host": host_header} if host_header else {},
        }
    elif network == "httpupgrade":
        hu = {"path": q("path", "/")}
        if q("host"):
            hu["host"] = q("host")
        ss["httpupgradeSettings"] = hu
    elif network in ("xhttp", "splithttp"):
        xs = {"path": q("path", "/")}
        if q("host"):
            xs["host"] = q("host")
        if q("mode"):
            xs["mode"] = q("mode")
        ss["xhttpSettings"] = xs
    elif network in ("h2", "http"):
        ss["network"] = "http"
        ss["httpSettings"] = {
            "path": q("path", "/"),
            "host": [h for h in q("host").split(",") if h],
        }
    elif network in ("kcp", "mkcp"):
        ss["network"] = "kcp"
        kcp = {"header": {"type": q("headerType", "none")}}
        if q("seed") or q("path"):
            kcp["seed"] = q("seed") or q("path")
        ss["kcpSettings"] = kcp
    elif network == "tcp" and q("headerType") == "http":
        ss["tcpSettings"] = {
            "header": {
                "type": "http",
                "request": {
                    "path": [q("path", "/")],
                    "headers": {"Host": [q("host", host)]},
                },
            }
        }
    return ss


def make_q(params):
    """Аксессор q(key, default) для parse_qs-словаря."""
    def q(key, default=""):
        return params.get(key, [default])[0]
    return q


def parse_vless(link, used_tags):
    try:
        body = link[len("vless://"):]
        left, _, frag = body.partition("#")
        userinfo, _, hostpart = left.partition("@")
        userinfo = unquote(userinfo)

        try:
            uuid.UUID(userinfo)
        except ValueError:
            print("skip invalid uuid: " + frag, file=sys.stderr)
            return None

        hostname, _, query = hostpart.partition("?")
        host, port_raw = split_host_port(hostname)
        port = parse_port(port_raw.split("/", 1)[0].strip())

        q = make_q(parse_qs(query))  # значения уже декодированы
        name = unquote(frag) if frag else host

        user = {"id": userinfo, "encryption": q("encryption", "none")}
        flow = q("flow")
        if flow:
            user["flow"] = flow

        network = q("type", "tcp").lower()
        if network == "raw":
            network = "tcp"
        security = q("security", "none").lower()

        if security == "reality" and not (q("pbk") and q("sni")):
            print("skip reality without pbk/sni: " + name, file=sys.stderr)
            return None

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "vless",
            "settings": {
                "vnext": [{"address": host, "port": port, "users": [user]}]
            },
            "streamSettings": build_stream(q, host, network, security),
        }

    except Exception as e:
        print(
            "skip broken link: " + link[:60] + "... (" + str(e) + ")",
            file=sys.stderr,
        )
        return None


def parse_hy2(link, used_tags):
    """hysteria2://auth@host:port/?sni=..&insecure=1&obfs=salamander&obfs-password=..#name"""
    try:
        body = link.split("://", 1)[1]
        left, _, frag = body.partition("#")
        main, _, query = left.partition("?")
        auth, _, hostpart = main.rpartition("@")
        auth = unquote(auth)
        if not auth:
            print("skip hy2 without auth: " + frag, file=sys.stderr)
            return None

        host, port_raw = split_host_port(hostpart, default_port=443)
        params = parse_qs(query)

        def q(key, default=""):
            return params.get(key, [default])[0]

        # порт может быть списком/диапазоном: 443,20000-30000
        port, hop = None, q("mport")
        for part in port_raw.split(","):
            part = part.strip()
            if part.isdigit() and port is None:
                port = parse_port(part)
            elif "-" in part and not hop:
                hop = part
        if port is None:
            port = parse_port(hop.split("-")[0]) if hop else 443
        if hop:
            hop = normalize_hop_ports(hop)

        name = unquote(frag) if frag else host

        tls = {
            "serverName": q("sni") or host,
            "alpn": ["h3"],
        }
        if q("insecure").casefold() in ("1", "true"):
            tls["allowInsecure"] = True
        if q("pinSHA256"):
            tls["pinnedPeerCertSha256"] = q("pinSHA256").replace(":", "").lower()

        hy = {"version": 2, "auth": auth}
        if hop:
            hy["udphop"] = {"port": hop, "interval": 30}

        ss = {
            "network": "hysteria",
            "security": "tls",
            "tlsSettings": tls,
            "hysteriaSettings": hy,
        }
        if q("obfs") == "salamander" and q("obfs-password"):
            ss["finalmask"] = {
                "udp": [
                    {
                        "type": "salamander",
                        "settings": {"password": q("obfs-password")},
                    }
                ]
            }

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "hysteria",
            "settings": {"version": 2, "address": host, "port": port},
            "streamSettings": ss,
        }

    except Exception as e:
        print(
            "skip broken hy2 link: " + link[:60] + "... (" + str(e) + ")",
            file=sys.stderr,
        )
        return None


def parse_ss(link, used_tags):
    """ss://base64(method:pass)@host:port#name | ss://method:pass@host:port#name
    | ss://base64(method:pass@host:port)#name. Ссылки с plugin пропускаются."""
    try:
        body = link[len("ss://"):]
        left, _, frag = body.partition("#")
        main, _, query = left.partition("?")
        main = main.rstrip("/")
        if parse_qs(query).get("plugin"):
            print("skip ss with plugin: " + unquote(frag), file=sys.stderr)
            return None

        if "@" in main:
            userinfo, _, hostpart = main.rpartition("@")
            userinfo = unquote(userinfo)
            if ":" not in userinfo:
                userinfo = b64decode_loose(userinfo).decode("utf-8")
        else:
            decoded = b64decode_loose(main).decode("utf-8")
            userinfo, _, hostpart = decoded.rpartition("@")

        method, _, password = userinfo.partition(":")
        if not method or not password:
            raise ValueError("no method/password")
        host, port_raw = split_host_port(hostpart)
        port = parse_port(port_raw.split("/", 1)[0].strip())
        name = unquote(frag) if frag else host

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "shadowsocks",
            "settings": {
                "servers": [
                    {"address": host, "port": port,
                     "method": method, "password": password}
                ]
            },
            "streamSettings": {"network": "tcp"},
        }
    except Exception as e:
        print("skip broken ss link: " + link[:60] + "... (" + str(e) + ")",
              file=sys.stderr)
        return None


def parse_vmess(link, used_tags):
    """vmess://base64(json)"""
    try:
        raw = link[len("vmess://"):].partition("#")[0]
        d = json.loads(b64decode_loose(raw).decode("utf-8"))

        host = str(d.get("add", "")).strip()
        if not host:
            raise ValueError("no host")
        port = parse_port(d.get("port"))
        uid = str(d.get("id", "")).strip()
        try:
            uuid.UUID(uid)
        except ValueError:
            print("skip vmess invalid uuid: " + str(d.get("ps", "")), file=sys.stderr)
            return None
        name = str(d.get("ps") or host)

        network = str(d.get("net") or "tcp").lower()
        if network == "raw":
            network = "tcp"
        if network in ("quic", "ds"):
            print(f"skip vmess {network}: " + name, file=sys.stderr)
            return None
        security = "tls" if str(d.get("tls", "")).lower() == "tls" else "none"

        raw_alpn = d.get("alpn")
        if isinstance(raw_alpn, (list, tuple)):
            raw_alpn = ",".join(str(item) for item in raw_alpn if item)
        vals = {
            "sni": d.get("sni"),
            "host": d.get("host"),
            "path": d.get("path"),
            "serviceName": d.get("path"),
            "alpn": raw_alpn,
            "fp": d.get("fp"),
            "headerType": d.get("type"),
            "allowInsecure": "1" if str(d.get("allowInsecure", "")).casefold() in ("1", "true") else "",
        }

        def q(key, default=""):
            v = vals.get(key)
            return str(v) if v not in (None, "") else default

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "vmess",
            "settings": {
                "vnext": [{
                    "address": host,
                    "port": port,
                    "users": [{
                        "id": uid,
                        "alterId": int(d.get("aid") or 0),
                        "security": d.get("scy") or "auto",
                    }],
                }]
            },
            "streamSettings": build_stream(q, host, network, security),
        }
    except Exception as e:
        print("skip broken vmess link: " + link[:60] + "... (" + str(e) + ")",
              file=sys.stderr)
        return None


def parse_trojan(link, used_tags):
    """trojan://password@host:port?security=tls&sni=..&type=ws&path=..#name"""
    try:
        body = link[len("trojan://"):]
        left, _, frag = body.partition("#")
        main, _, query = left.partition("?")
        password, _, hostpart = main.rpartition("@")
        password = unquote(password)
        if not password:
            print("skip trojan without password: " + frag, file=sys.stderr)
            return None

        host, port_raw = split_host_port(hostpart, default_port=443)
        port = parse_port(port_raw.split("/", 1)[0].strip())
        q = make_q(parse_qs(query))
        name = unquote(frag) if frag else host

        network = q("type", "tcp").lower()
        if network == "raw":
            network = "tcp"
        security = q("security", "tls").lower()
        if security == "reality" and not (q("pbk") and q("sni")):
            print("skip trojan reality without pbk/sni: " + name, file=sys.stderr)
            return None

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "trojan",
            "settings": {
                "servers": [{"address": host, "port": port, "password": password}]
            },
            "streamSettings": build_stream(q, host, network, security),
        }
    except Exception as e:
        print("skip broken trojan link: " + link[:60] + "... (" + str(e) + ")",
              file=sys.stderr)
        return None


def parse_awg(link, used_tags):
    """awg://privateKey@host:port?publickey=..&address=10.0.0.2/32&mtu=1280
    &jc=..&jmin=..&jmax=..&s1=..&s2=..&h1=..&h2=..&h3=..&h4=..#name"""
    try:
        body = link.split("://", 1)[1]
        left, _, frag = body.partition("#")
        main, _, query = left.partition("?")
        secret, _, hostpart = main.rpartition("@")
        secret = unquote(secret)
        host, port_raw = split_host_port(hostpart)
        port = parse_port(port_raw.split("/", 1)[0].strip())
        q = make_q(parse_qs(query))
        name = unquote(frag) if frag else host

        pub = q("publickey") or q("pbk") or q("peer_public_key")
        if not (secret and pub):
            print("skip awg without keys: " + name, file=sys.stderr)
            return None

        endpoint = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
        peer = {"publicKey": pub, "endpoint": endpoint}
        psk = q("presharedkey") or q("psk")
        if psk:
            peer["preSharedKey"] = psk

        settings = {
            "secretKey": secret,
            "address": [a for a in re.split(r"[,\s]+", q("address")) if a]
                       or ["10.0.0.2/32"],
            "peers": [peer],
            "mtu": int(q("mtu") or 1280),
        }
        reserved = q("reserved")
        if reserved:
            settings["reserved"] = [int(x) for x in reserved.split(",") if x.strip()]
        for key in ("jc", "jmin", "jmax", "s1", "s2", "s3", "s4",
                    "h1", "h2", "h3", "h4"):
            val = q(key)
            if val != "":
                settings[key] = int(val) if val.isdigit() else val

        return {
            "tag": slugify_tag(name, used_tags),
            "protocol": "wireguard",
            "settings": settings,
        }
    except Exception as e:
        print("skip broken awg link: " + link[:60] + "... (" + str(e) + ")",
              file=sys.stderr)
        return None


PARSERS = {
    "vless": parse_vless,
    "hy2": parse_hy2,
    "ss": parse_ss,
    "vmess": parse_vmess,
    "trojan": parse_trojan,
    "awg": parse_awg,
}


# ---------------------------------------------------------------------------
# Фильтры для YouTube и стран
# ---------------------------------------------------------------------------

# "youtube", "yt" (отдельным словом) или смайлик 📺 в названии конфига
YT_RE = re.compile(r"youtube|(?<![a-z])yt(?![a-z])|📺", re.I)
GEMINI_RE = re.compile(r"gemini|openai|(?<![A-Za-z0-9])ai(?![A-Za-z0-9])|🤖", re.I)
FLAG_RE = re.compile("[\U0001F1E6-\U0001F1FF]{2}")


def is_youtube(name):
    return bool(YT_RE.search(name))


def is_gemini(name):
    """Проверяет Gemini, отдельный токен AI или эмодзи робота в названии."""
    return bool(GEMINI_RE.search(name))


def country_code(name):
    """Первая пара флаг-эмодзи в названии -> ISO-код ('DE') или None."""
    m = FLAG_RE.search(name)
    if not m:
        return None
    return "".join(chr(ord(c) - 0x1F1E6 + 65) for c in m.group())


def flag_of(code):
    return "".join(chr(ord(c) - 65 + 0x1F1E6) for c in code)


def country_name(code):
    return COUNTRY_NAMES.get(code, code)


def build_config(outbounds, remarks, probe_url=None):
    all_tags = [o["tag"] for o in outbounds]

    # Серверы "только для Телеграма" не берём в автовыбор.
    tags = [t for t in all_tags if "telegram-only" not in t.casefold()] or all_tags
    if MAX_NODES and len(tags) > MAX_NODES:
        print(f"[i] {remarks}: лимит {MAX_NODES}, обрезано {len(tags) - MAX_NODES}")
        tags = tags[:MAX_NODES]
    used = set(tags)
    outbounds = [o for o in outbounds if o["tag"] in used]

    return {
        "remarks": remarks,
        "log": {"loglevel": "warning"},
        "dns": {
            "servers": [
                # Российские домены резолвим Яндекс DNS (идёт напрямую по geoip:ru)
                {
                    "address": "77.88.8.8",
                    "domains": [
                        "geosite:category-ru",
                        "regexp:.*\\.ru$",
                        "regexp:.*\\.su$",
                        "regexp:.*\\.xn--p1ai$",
                    ],
                    "skipFallback": True,
                },
                "1.1.1.1",
                "8.8.8.8",
            ],
            "queryStrategy": "UseIP",
        },
        "policy": {
            "levels": {"0": {"handshake": 4, "connIdle": 300}},
        },
        "observatory": {
            "subjectSelector": tags,
            "probeUrl": probe_url or PROBE_URL,
            "probeInterval": PROBE_INTERVAL,
            "enableConcurrency": True,
        },
        "inbounds": [
            {
                "tag": "socks-in",
                "port": 10808,
                "listen": "127.0.0.1",
                "protocol": "socks",
                "settings": {"auth": "noauth", "udp": True},
                "sniffing": {
                    "enabled": True,
                    "destOverride": ["http", "tls", "quic"],
                },
            },
            {
                "tag": "http-in",
                "port": 10809,
                "listen": "127.0.0.1",
                "protocol": "http",
                "settings": {},
                "sniffing": {
                    "enabled": True,
                    "destOverride": ["http", "tls", "quic"],
                },
            },
        ],
        "outbounds": outbounds + [
            {"tag": "direct", "protocol": "freedom", "settings": {}},
            {
                "tag": "block",
                "protocol": "blackhole",
                "settings": {"response": {"type": "http"}},
            },
        ],
        "routing": {
            "domainStrategy": "IPIfNonMatch",
            "balancers": [
                {
                    "tag": "all-servers",
                    "selector": tags,
                    "strategy": {"type": "leastPing"},
                    "fallbackTag": tags[0],
                }
            ],
            "rules": [
                # 1. Локальные адреса - напрямую
                {
                    "type": "field",
                    "ip": ["geoip:private"],
                    "outboundTag": "direct",
                },
                {
                    "type": "field",
                    "domain": ["geosite:private"],
                    "outboundTag": "direct",
                },
                # 2. Реклама - блок (раньше всего остального)
                {
                    "type": "field",
                    "domain": AD_BLOCK_DOMAINS,
                    "outboundTag": "block",
                },
                # 3. Торренты - напрямую, не гоним через VPN
                {
                    "type": "field",
                    "protocol": ["bittorrent"],
                    "outboundTag": "direct",
                },
                # 4. Российские сайты - напрямую
                {
                    "type": "field",
                    "domain": RU_DIRECT_DOMAINS,
                    "outboundTag": "direct",
                },
                # 5. Российские IP - напрямую
                {
                    "type": "field",
                    "ip": ["geoip:ru"],
                    "outboundTag": "direct",
                },
                # 6. Всё остальное - через автовыбор лучшего сервера
                {
                    "type": "field",
                    "network": "tcp,udp",
                    "balancerTag": "all-servers",
                },
            ],
        },
    }


def push_to_repo(content):
    headers = {
        "Authorization": "Bearer " + GH_TOKEN,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    for attempt in range(3):
        sha = None
        current = None
        r = requests.get(
            GITHUB_API, headers=headers, params={"ref": BRANCH}, timeout=30
        )
        if r.status_code == 200:
            data = r.json()
            sha = data.get("sha")
            try:
                current = base64.b64decode(data.get("content", "")).decode("utf-8")
            except Exception:
                current = None
        elif r.status_code != 404:
            print("GitHub GET:", r.status_code, r.text, file=sys.stderr)
            r.raise_for_status()

        if current == content:
            print(f"[=] {FILE_PATH}: без изменений, коммит пропущен")
            return

        payload = {
            "message": f"Update {FILE_PATH}",
            "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
            "branch": BRANCH,
        }
        if sha:
            payload["sha"] = sha

        response = requests.put(
            GITHUB_API, headers=headers, json=payload, timeout=30
        )
        # 409/422 - sha устарел (кто-то успел закоммитить): пробуем ещё раз
        is_sha_conflict = response.status_code == 409 or (
            response.status_code == 422 and "sha" in response.text.casefold()
        )
        if is_sha_conflict and attempt < 2:
            print("GitHub PUT конфликт, повтор...", file=sys.stderr)
            time.sleep(2)
            continue
        if not response.ok:
            print(
                "GitHub PUT:", response.status_code, response.text,
                file=sys.stderr,
            )
        response.raise_for_status()
        print(f"[+] GitHub: updated {FILE_PATH}")
        return


def main():
    if not GH_TOKEN:
        print(
            "GH_TOKEN is not set (pass secrets.PIZDUK_PAT via env in workflow)",
            file=sys.stderr,
        )
        sys.exit(1)

    if SUB_URL.rstrip("/").endswith("/" + FILE_PATH):
        print(
            "WARNING: источник подписки совпадает с файлом назначения "
            f"({FILE_PATH}) - скрипт читает свой же вывод",
            file=sys.stderr,
        )

    links = fetch_subscription()
    print("[i] Ссылок: " + ", ".join(f"{p}={len(v)}" for p, v in links.items()))

    used_tags = {}  # тег -> исходное имя
    outs = {
        p: [o for o in (PARSERS[p](l, used_tags) for l in links[p]) if o]
        for p in PARSERS
    }
    all_out = [o for p in PARSERS for o in outs[p]]

    if not all_out:
        print("no valid links parsed, aborting", file=sys.stderr)
        sys.exit(1)

    configs = []

    def add(outbounds, remarks, probe_url=None):
        if outbounds:
            configs.append(build_config(outbounds, remarks, probe_url))

    # Основные автовыборы: все конфигурации, затем Vless и Hy2.
    add(all_out, REMARKS)
    add(outs["vless"], VLESS_REMARKS)
    add(outs["hy2"], HY2_REMARKS)  # только если Hy2 есть в подписке

    # Протоколы (только для "чёрных" списков)
    if EXTRA_AUTOSELECTS:
        for proto, title in PROTO_TITLES:
            add(outs[proto], f"{PROTO_FLAG} Автовыбор {title}")

    # 🤖📺 ЮГ: YT / AI в названии или смайлики 🤖 📺
    yg = [o for o in all_out
          if is_youtube(used_tags[o["tag"]]) or is_gemini(used_tags[o["tag"]])]
    add(yg, YG_REMARKS)

    # YouTube: по названию; 204 - все конфиги подписки
    if EXTRA_AUTOSELECTS:
        yt = [o for o in all_out if is_youtube(used_tags[o["tag"]])]
        add(yt, YT_REMARKS)
    add(all_out, YT204_REMARKS, YT204_PROBE_URL)

    # Gemini (ниже YouTube): по названию; 204 - все конфиги подписки
    gemini = [o for o in all_out if is_gemini(used_tags[o["tag"]])]
    add(gemini, GEMINI_REMARKS)
    add(all_out, GEMINI204_REMARKS, GEMINI204_PROBE_URL)

    # Сервисы: все конфиги, проверка по домену сервиса
    add(all_out, TIKTOK_REMARKS, TIKTOK_PROBE_URL)
    add(all_out, INSTAGRAM_REMARKS, INSTAGRAM_PROBE_URL)
    add(all_out, TELEGRAM_REMARKS, TELEGRAM_PROBE_URL)
    add(all_out, MAX_REMARKS, MAX_PROBE_URL)

    # Автовыборы по странам (флаг в названии конфига)
    if COUNTRY_AUTOSELECTS:
        by_country = {}
        for o in all_out:
            code = country_code(used_tags[o["tag"]])
            if code:
                by_country.setdefault(code, []).append(o)
        order = sorted(by_country, key=lambda c: (-len(by_country[c]), country_name(c)))
        for code in order:
            if len(by_country[code]) >= COUNTRY_MIN_NODES:
                add(by_country[code],
                    f"{flag_of(code)} Автовыбор {country_name(code)}")

    print(f"[i] Автовыборов: {len(configs)}")
    for c in configs:
        print("    - " + c["remarks"] + f" ({len(c['observatory']['subjectSelector'])})")

    file_content = HEADER + json.dumps(configs, ensure_ascii=False, indent=2)

    push_to_repo(file_content)


if __name__ == "__main__":
    main()
