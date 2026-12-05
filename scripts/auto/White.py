import base64
import json
import os
import sys
import time
import uuid
from urllib.parse import parse_qs, unquote

import requests

# Источник подписки (vless:// и hysteria2:// ссылки). Не должен совпадать с файлом назначения.
SUB_URL = "https://github.com/PizdukMod/PizdukVPN/raw/refs/heads/main/wl"

REPO = "PizdukMod/PizdukVPN"
BRANCH = "main"
FILE_PATH = 'wl.auto'

GITHUB_API = f"https://api.github.com/repos/{REPO}/contents/{FILE_PATH}"

REMARKS = '🏳PizdukVPN🤍Авто🐇Выбор❄️'
# Название второго автовыбора (только Hy2). Если Hy2 в подписке нет - не добавляется.
HY2_REMARKS = '🏳️ Автовыбор Hy2'

# Сайт для проверки соединения (раньше был gstatic). Можно переопределить через env PROBE_URL.
PROBE_URL = os.environ.get("PROBE_URL", "https://cp.cloudflare.com/generate_204")
PROBE_INTERVAL = "1m"

# Максимум серверов в одном автовыборе (чтобы клиент не тонул в пробах). 0 = без лимита.
MAX_NODES = int(os.environ.get("MAX_NODES", "200"))

HEADER = '#profile-title: PizdukVPN Автовыбор🤍\n#profile-update-interval: 6\n#announce: base64: 8J+YjtCi0LXQu9C10LPRgNCw0Lwg0LrQsNC90LDQuzogQFBpek1vZPCfmI4K4oC877iP0JXRgdC70Lgg0L3QtSDQv9C+0YDRgtC40YDRg9C10YLRgdGPINC60L7QvdGE0LjQsyDQuNGB0L/QvtC70YzQt9GD0LnRgtC1INCQ0JvQrNCi0JXQoNCd0JDQotCY0JLQndCj0K4g0YHRgdGL0LvQutGDIOKAvO+4jw==\n#profile-web-page-url: https://t.me/PizMod\n#support-url: https://t.me/Harachok\n'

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


def fetch_subscription():
    """Возвращает (vless_links, hy2_links), без дублей, порядок сохраняется."""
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

    vless, hy2, seen = [], [], set()
    for line in decoded.splitlines():
        line = line.strip()
        low = line.lower()
        if low.startswith("vless://"):
            target = vless
        elif low.startswith(("hysteria2://", "hy2://")):
            target = hy2
        else:
            continue
        # дубль = та же ссылка без имени (#...)
        key = line.partition("#")[0]
        if key in seen:
            continue
        seen.add(key)
        target.append(line)
    return vless, hy2


def slugify_tag(name, used):
    base = name.replace(" ", "_") or "node"
    tag = base
    i = 1
    while tag in used:
        i += 1
        tag = base + "_" + str(i)
    used.add(tag)
    return tag


def split_host_port(hostpart, default_port=None):
    """host:port / [ipv6]:port -> (host, port_raw)."""
    hostpart = hostpart.strip().rstrip("/")
    if hostpart.startswith("["):
        host, _, rest = hostpart[1:].partition("]")
        port_raw = rest.lstrip(":")
    else:
        host, _, port_raw = hostpart.rpartition(":")
        if not host:
            host, port_raw = port_raw, ""
    if not port_raw:
        if default_port is None:
            raise ValueError("no port")
        port_raw = str(default_port)
    return host, port_raw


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
        port = int(port_raw.split("/", 1)[0].strip())

        params = parse_qs(query)  # значения уже декодированы
        name = unquote(frag) if frag else host

        def q(key, default=""):
            return params.get(key, [default])[0]

        user = {"id": userinfo, "encryption": q("encryption", "none")}
        flow = q("flow")
        if flow:
            user["flow"] = flow

        network = q("type", "tcp")
        if network == "raw":
            network = "tcp"
        security = q("security", "none")

        if security == "reality" and not (q("pbk") and q("sni")):
            print("skip reality without pbk/sni: " + name, file=sys.stderr)
            return None

        outbound = {
            "tag": slugify_tag(name, used_tags),
            "protocol": "vless",
            "settings": {
                "vnext": [{"address": host, "port": port, "users": [user]}]
            },
            "streamSettings": {"network": network, "security": security},
        }
        ss = outbound["streamSettings"]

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
            if q("allowInsecure") in ("1", "true"):
                tls["allowInsecure"] = True
            ss["tlsSettings"] = tls

        if network == "grpc":
            ss["grpcSettings"] = {
                "serviceName": q("serviceName", q("path", ""))
            }
        elif network == "ws":
            host_header = q("host", "")
            ss["wsSettings"] = {
                "path": q("path", "/"),
                "headers": {"Host": host_header} if host_header else {},
            }
        elif network in ("xhttp", "splithttp"):
            xs = {"path": q("path", "/")}
            if q("host"):
                xs["host"] = q("host")
            if q("mode"):
                xs["mode"] = q("mode")
            ss["xhttpSettings"] = xs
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

        return outbound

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
                port = int(part)
            elif "-" in part and not hop:
                hop = part
        if port is None:
            port = int(hop.split("-")[0]) if hop else 443

        name = unquote(frag) if frag else host

        tls = {
            "serverName": q("sni") or host,
            "alpn": ["h3"],
        }
        if q("insecure") in ("1", "true"):
            tls["allowInsecure"] = True
        if q("pinSHA256"):
            tls["pinnedPeerCertSha256"] = q("pinSHA256").replace(":", "").lower()

        hy = {"version": 2, "auth": auth}
        if hop:
            hy["udphop"] = {"port": hop.replace(",", "-") if "," in hop else hop,
                            "interval": 30}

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


def build_config(outbounds, remarks):
    all_tags = [o["tag"] for o in outbounds]

    # Серверы "только для Телеграма" не берём в автовыбор.
    tags = [t for t in all_tags if "telegram-only" not in t] or all_tags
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
            "probeUrl": PROBE_URL,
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
        if response.status_code in (409, 422) and attempt < 2:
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

    vless_links, hy2_links = fetch_subscription()
    print(f"[i] VLESS: {len(vless_links)}, Hy2: {len(hy2_links)}")

    used_tags = set()
    vless_out = [o for o in (parse_vless(l, used_tags) for l in vless_links) if o]
    hy2_out = [o for o in (parse_hy2(l, used_tags) for l in hy2_links) if o]

    if not vless_out and not hy2_out:
        print("no valid links parsed, aborting", file=sys.stderr)
        sys.exit(1)

    configs = []
    if vless_out:
        configs.append(build_config(vless_out, REMARKS))
    # Автовыбор Hy2 - только если Hy2 есть в подписке
    if hy2_out:
        configs.append(build_config(hy2_out, HY2_REMARKS))
    print(f"[i] Автовыборов: {len(configs)} (vless={len(vless_out)}, hy2={len(hy2_out)})")

    file_content = HEADER + json.dumps(configs, ensure_ascii=False, indent=2)

    push_to_repo(file_content)


if __name__ == "__main__":
    main()
