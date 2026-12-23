#!/usr/bin/env python3

import asyncio
import aiohttp
import base64
import bisect
import hashlib
import ipaddress
import json
import shutil
import socket
import ssl
import statistics
import tempfile
import os
import itertools
import re
import time
import datetime
import unicodedata

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote, quote
from collections import defaultdict, Counter


# ============================================================
# ИСТОЧНИКИ — НЕ МЕНЯТЬ
# ============================================================

SOURCES = [
    "https://gidroksi.fun/white-list",
    "https://pozor.bond/sub/bf49b9e66c5d4edc8486",
    "https://pozor.bond/sub/9xnb9v67465y",
    "https://sub.safecdn.eu.cc/sub",
    "https://zero-sub-vpn-f7zn.vercel.app/api/sub?key=bunker2026",
    "https://whitelist-free-zloy201107.apruxdomain.online/BS.txt",
    "https://quorteam.vspboost.ru/vGTz3T/QuorVPN",
    "https://admin1.vspboost.ru/s/ouz0oC",
    "https://hub.mos.ru/akelladejavu/bunker-premium/-/raw/main/pass_b64.txt",
    "https://clck.ru/3WrVKy", #happ
    "https://gitverse.ru/api/repos/flaafix/AetrisVPN/raw/branch/master/AetrisVPN.txt",
    "https://gitverse.ru/api/repos/bikinitw22/apelsintel/raw/branch/main/alive_bs.txt",
    "https://gitflic.ru/project/free_tg/freetg-subs/blob/raw?file=subs%2Fwl.txt",
    "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/refs/heads/main/subscriptions/whitelist.txt",
    "https://pozor.bond/sub/atitn2m75w",
    "https://raw.githubusercontent.com/btsk161/Freeinternet_byMygalaru.github.io/refs/heads/main/premium.txt",
    "https://raw.githubusercontent.com/Buffetbarko/Universal-Proxy-Config-Parser-/main/whitelist_vpn.txt",
    "https://hub.mos.ru/rkp/sub-roskompozor/raw/main/wl",
    "https://hub.mos.ru/kfwl/auto/raw/main/wl",
    "https://clck.ru/3XGXXm",
    "https://tgmansion.fun/sub/1d6deaf2f7e50f09/wl",
]


# ============================================================
# ЧЁРНЫЙ СПИСОК ДОМЕНОВ
# Любой конфиг, где этот домен (или его ",) встречается в SNI / Host / адресе
# сервера / тексте строки, выбрасывается ОТОВСЮДУ: из источников, из закреплённых
# и из итогового файла.
# ============================================================

BLOCKED_DOMAINS = ()


# ============================================================
# ЗАКРЕПЛЁННЫЕ КОНФИГИ
# Добавляются в итоговую подписку БЕЗ проверки (пинг/живость не тестируются)
# и не удаляются последующими запусками скрипта — просто впиши сюда строку(и)
# ============================================================

PINNED_CONFIGS = [
    "#profile-title: PizdukVPN БС🏳",
    "#announce:base64: 8J+UpdCi0LXQu9C10LPRgNCw0Lwg0LrQsNC90LDQuzogQFBpem1vZPCfpboK8J+lsNCQ0LLRgtC+0L7QsdC90L7QstC70LXQvdC40LUg0YDQsNC3INCyIDYg0YfQsNGB0L7QsvCfmLE=",
    "#profile-web-page-url: t.me/PizMod",
    "#support-url: t.me/Harachok",
    "#profile-update-interval: 6",
"vless://47e67dfc-111c-004f-84af-cdcf0f755155@178.213.22.227:443/?type=xhttp&encryption=none&flow=&path=%2Ffiles&mode=packet-up&extra=%7B%0A%20%20%22xmux%22%3A%20%7B%0A%20%20%20%20%22maxConnections%22%3A%20%222%22%2C%0A%20%20%20%20%22cMaxReuseTimes%22%3A%20%220%22%2C%0A%20%20%20%20%22hMaxRequestTimes%22%3A%20%22700-1100%22%2C%0A%20%20%20%20%22hMaxReusableSecs%22%3A%20%222700-4200%22%2C%0A%20%20%20%20%22hKeepAlivePeriod%22%3A%200%0A%20%20%7D%0A%7D&sni=regdomen.ru&fp=firefox&security=reality&pbk=N8OdwBCYMh7FipGuJluleHOjc5x5vZx03ooCKjcvlhk&sid=9034d2d3751bc2e4#%F0%9F%87%B7%F0%9F%87%BA%20%F0%9F%8E%AE%20%D0%A0%D0%BE%D1%81%D1%81%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://8540e497-347c-44be-8337-0ca840509d0a@static.content.blog.systemd.stream:443/?type=ws&encryption=none&flow=&path=%2Forigin%2F190546791%2Ffetch&security=tls&sni=static.content.blog.systemd.stream&alpn=http%2F1.1&fp=qq#%F0%9F%87%B1%F0%9F%87%B9%20%F0%9F%8E%AE%20%D0%9B%D0%B8%D1%82%D0%B2%D0%B0%20%F0%9F%90%8C%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://3d8af47d-1bf7-4dec-89ee-f6e44b40dc90@195.211.96.183:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=usa6.alpaca-community.com&fp=firefox&security=reality&pbk=LsbkcJqc1hp5C-k5oaXjKFpE2_OmtbJOOvgpsq8gSH4&sid=#%F0%9F%87%BA%F0%9F%87%B8%20%D0%A1%D0%A8%D0%90%20%F0%9F%90%8C%F0%9F%93%B6%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96",
    "hy2://1798449136:4d35323b-a292-4fc3-b61d-2d9dc5b51cfe%3AeegxCTkvj8Go8eBjADsyWdKtLR37V7rjCujzjESokc0@84.38.185.57:36117/?hop_interval=10&sni=us3.lumacache.com&obfs=salamander&obfs-password=fbc3a41c559ee748addc954c9528734684c2235f486fed5d#🇺🇸 США 📶 hy2 Slow 🐌",
    "vless://8540e497-347c-44be-8337-0ca840509d0a@planmark.pro:443/?type=ws&encryption=none&flow=&path=%2Fcheckout%2Fstep%2FNQ0Nbf7xA3_m&security=tls&sni=planmark.pro&alpn=http%2F1.1&fp=qq#%F0%9F%87%AC%F0%9F%87%A7%20%F0%9F%8E%AE%20%D0%91%D1%80%D0%B8%D1%82%D0%B0%D0%BD%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://8540e497-347c-44be-8337-0ca840509d0a@185.86.145.79:443/?type=ws&encryption=none&flow=&path=%2Fcheckout%2Fstep%2FNQ0Nbf7xA3_m&security=tls&sni=185.86.145.79&alpn=http%2F1.1&fp=firefox#%F0%9F%87%AC%F0%9F%87%A7%20%F0%9F%8E%AE%20%D0%91%D1%80%D0%B8%D1%82%D0%B0%D0%BD%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA%C2%B2",
    "vless://7b874035-5cb5-4942-9998-5789ff17462e@45.128.130.10:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=alderport.top&fp=firefox&security=reality&pbk=r5WB5FnSCt4eeBC1FJMfkWHbzsMuabo0Rc6wuAhlZUs&sid=a8#%F0%9F%87%AC%F0%9F%87%A7%20%F0%9F%8E%AE%20%D0%91%D1%80%D0%B8%D1%82%D0%B0%D0%BD%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA%C2%B3",
    "vless://7c73dc0f-d66d-4ae7-b082-81ef0deb61c9@portal.noordeno.space:443/?type=grpc&encryption=none&flow=&serviceName=3e99d50d5740985d&security=tls&sni=portal.noordeno.space&alpn=h2&fp=firefox#%F0%9F%87%B3%F0%9F%87%B1%20%F0%9F%8E%AE%20%D0%9D%D0%B8%D0%B4%D0%B5%D1%80%D0%BB%D0%B0%D0%BD%D0%B4%D1%8B%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://8540e497-347c-44be-8337-0ca840509d0a@origin7.gifmems.com:9444/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=res.cdnguard.org&fp=qq&security=reality&pbk=zoQ5Lz62_sEMvHJywCYjYpunMOlGG1rf_jL81iCbwQk&sid=413da1312ccce8fb#%F0%9F%87%B3%F0%9F%87%B1%20%F0%9F%8E%AE%20%D0%9D%D0%B8%D0%B4%D0%B5%D1%80%D0%BB%D0%B0%D0%BD%D0%B4%D1%8B%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA%C2%B2",
    "vless://b599db8a-8a3e-43aa-bdc5-6a9e2056614b@94.249.178.143:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=catalog.kinopolka.net&fp=firefox&security=reality&pbk=qGOXheGiFO_yNjxnYJI9qi4ggckOCJm1xHrUZDAaO0s&sid=89e41bf47b017b9c#%F0%9F%87%B3%F0%9F%87%B1%20%D0%9D%D0%B8%D0%B4%D0%B5%D1%80%D0%BB%D0%B0%D0%BD%D0%B4%D1%8B%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://a2754f7e-ecae-4281-8ffb-9373357bec25@46.243.235.160:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=river-3-345.rtbcdn.ru&fp=edge&security=reality&pbk=10rVZPoOUP1TlQviIAsQ_jAROX0fRQxH0C92nq_zGQc&sid=43dcff53849b81e6#%F0%9F%87%B3%F0%9F%87%B1%20%F0%9F%8E%AE%20%D0%9D%D0%B8%D0%B4%D0%B5%D1%80%D0%BB%D0%B0%D0%BD%D0%B4%D1%8B%20%F0%9F%8F%B3%EF%B8%8F",
    "vless://47e67dfc-111c-0176-84af-cdcf0f755155@135.106.143.124:443/?type=xhttp&encryption=none&flow=&path=%2Fstatic&mode=packet-up&extra=%7B%0A%20%20%22xmux%22%3A%20%7B%0A%20%20%20%20%22maxConnections%22%3A%20%222%22%2C%0A%20%20%20%20%22cMaxReuseTimes%22%3A%20%220%22%2C%0A%20%20%20%20%22hMaxRequestTimes%22%3A%20%22700-1100%22%2C%0A%20%20%20%20%22hMaxReusableSecs%22%3A%20%222700-4200%22%2C%0A%20%20%20%20%22hKeepAlivePeriod%22%3A%200%0A%20%20%7D%0A%7D&sni=standoffcraft.com&fp=chrome&security=reality&pbk=YHPoUNxsml4z6pYt-7djOb1lqnBjxCk4-2mk84pveyc&sid=651190e53af22316#%F0%9F%87%B8%F0%9F%87%AA%20%F0%9F%8E%AE%20%D0%A8%D0%B2%D0%B5%D1%86%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Youtube%20%F0%9F%93%BA",
    "vless://8540e497-347c-44be-8337-0ca840509d0a@tiles3.livemusic.ac:7443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=s1.cdnguard.org&fp=qq&security=reality&pbk=wBB_aSYGm86IhxUcO8jccIsaBJZdNGlo3hTQlJFftkE&sid=f7d9e9a2e78e9a17#%F0%9F%87%A9%F0%9F%87%AA%20%F0%9F%8E%AE%20%D0%93%D0%B5%D1%80%D0%BC%D0%B0%D0%BD%D0%B8%D1%8F%20%E2%9A%A1%F0%9F%93%B6%20Gemini%20%F0%9F%A4%96",
    "vless://3d8af47d-1bf7-4dec-89ee-f6e44b40dc90@80.47.13.49:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=pl01.importmsk.org&fp=firefox&security=reality&pbk=tApd-0KLGjOb1mUQcYJfMkvlI1av0mhva-yHkLji1BQ&sid=#%F0%9F%87%B5%F0%9F%87%B1%20%D0%9F%D0%BE%D0%BB%D1%8C%D1%88%D0%B0%20%F0%9F%93%B6%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96",
    "vless://7b874035-5cb5-4942-9998-5789ff17462e@189.74.116.59:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=orbitalmeshnet.top&fp=firefox&security=reality&pbk=r5WB5FnSCt4eeBC1FJMfkWHbzsMuabo0Rc6wuAhlZUs&sid=a8#%F0%9F%87%B5%F0%9F%87%B1%20%D0%9F%D0%BE%D0%BB%D1%8C%D1%88%D0%B0%20%F0%9F%93%B6%20Gemini%20%F0%9F%A4%96",
    "vless://14a642ce-b40e-4a35-aea9-55769af2b43a@66.90.106.174:443/?type=xhttp&encryption=none&flow=&path=%2Fapi%2Fv1%2Ftiles&mode=packet-up&sni=long.vivps.live&fp=firefox&security=reality&pbk=bpKXe3RS_14W_RIxi9W823aRL3OpzQ4XxtPA2csF6Wo&sid=1ce9255b7a41132f#%F0%9F%87%A6%F0%9F%87%B9%20%F0%9F%8E%AE%20%D0%90%D0%B2%D1%81%D1%82%D1%80%D0%B8%D1%8F%20%F0%9F%93%B6%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96",
    # "vless://uuid@host:port?...#Моё имя",
]

# ============================================================
# НАСТРОЙКИ
# ============================================================

# --- СКОЛЬКО КОНФИГОВ НУЖНО В ПОДПИСКЕ (без закреплённых) ---
MIN_TOTAL = 30   # цель: минимум (только реально проверенные, IP в белых списках)
MAX_TOTAL = 40   # цель: максимум
MAX_PER_SOURCE = 14         # не больше N с одного источника (разнообразие); при нехватке лимит снимается

# --- РЕЖИМ ПРОВЕРКИ ---
# "auto" = если найден xray и aiohttp_socks — реальная проверка через прокси, иначе TCP+TLS.
# True  = требовать xray (если его нет — предупредить и работать без него)
# False = только TCP+TLS с раннера
USE_XRAY = "auto"
XRAY_BINARY = "xray"

# ЭТАП 1 (дёшево, для всех кандидатов): несколько TCP-подключений + TLS-рукопожатие с SNI конфига
TCP_PROBE_COUNT = 3
TCP_PROBE_MIN_OK = 2
TCP_PROBE_TIMEOUT = 3.0
TCP_PROBE_PAUSE = 0.1
TCP_MODE_CONCURRENCY = 300
TLS_PROBE = True
TLS_PROBE_TIMEOUT = 4.0
# без xray провал TLS у tls/reality-конфига = конфиг считается мёртвым.
# с xray TLS не фильтрует (решает xray), а только влияет на порядок проверки.

RUNNER_GEO_CHECK = True     # показать страну раннера (должна быть РФ)

# ЭТАП 2 (точно, только для лучших кандидатов): xray + реальные запросы через прокси
XRAY_MAX_CANDIDATES = 500   # сколько кандидатов максимум отдать xray (лучшие по tier/TLS/пингу)
XRAY_CONCURRENCY = 30       # одновременных xray-процессов (раннер падает по RAM/CPU — снизь до 20)
XRAY_STARTUP_MAX = 3.0      # ожидание старта xray; при повторе удваивается
XRAY_TEST_TIMEOUT = 5.0     # сек на ОДИН запрос через прокси
XRAY_STOP_VERIFIED = 110     # как только набрано столько проверенных — остальных не гоняем (экономия времени)
CHECK_ATTEMPTS = 2          # повтор ТОЛЬКО если xray не успел стартовать (не битый конфиг)
PROBE_COUNT = 3             # максимум запросов через прокси (на разные адреса)
PROBE_MIN_OK = 1            # достаточно одного успешного запроса (раньше было строже — отсекало рабочие)
PROBE_FAIL_STOP = 2         # 2 провала подряд без единого успеха = конфиг не работает
TEST_URLS = (               # только ответ 204 считается успехом (страница-заглушка с 200 не пройдёт)
    "http://cp.cloudflare.com/generate_204",
    "http://www.gstatic.com/generate_204",
    "https://cp.cloudflare.com/generate_204",
    "http://connectivitycheck.gstatic.com/generate_204",
)
GEO_TIMEOUT = 3.5
GEO_URLS = (                # lang=ru — город сразу по-русски
    "https://ipwho.is/?lang=ru",
    "http://ip-api.com/json/?fields=status,countryCode,city,query&lang=ru",
)

# ============================================================
# ФИЛЬТР БЛОКИРОВОК (как у cheburcheck.ru, но локально: без лимита запросов и мгновенно)
# Берутся ТЕ ЖЕ списки, что использует Чебурчек: antifilter (реестр РКН) и cdn-ip-ranges
# (Cloudflare, Hetzner, OVH, DigitalOcean, Akamai, Fastly и т.д. — их режет ТСПУ).
# Отсев идёт ДО TCP/xray, поэтому заодно экономит время.
# ============================================================
BLOCKLIST_ENABLED = True
BLOCK_DROP_RKN = True          # IP/подсети из реестра РКН (antifilter)
BLOCK_DROP_CDN = True          # IP заблокированных/режущихся CDN и хостингов
BLOCK_KEEP_WL_IP = True        # IP из объединённых списков БС не трогаем, даже если он попал в CDN/РКН
BLOCK_DROP_NON_GLOBAL = True   # локальные/зарезервированные IP (127.*, 10.*, 192.168.*, 100.64.* ...)
BLOCK_DROP_UNRESOLVED = True   # домен не резолвится у раннера = конфиг мёртв, не тратим на него время
BLOCK_RKN_URLS = (             # пробуются по очереди, берётся первый, что скачался
    "https://antifilter.download/list/allyouneed.lst",
    "https://antifilter.network/download/ipsmart.lst",
)
BLOCK_CDN_URLS = (
    "https://raw.githubusercontent.com/123jjck/cdn-ip-ranges/main/cdn-only/cdn-only_plain.txt",
)
LIST_FETCH_TIMEOUT = 40.0      # списки блокировок большие — таймаут больше, чем у источников

# ============================================================
# СКОРОСТЬ (лимиты минут на Gitverse)
# ============================================================
XRAY_STAGE_MAX_SEC = 600   # жёсткий потолок этапа xray
RECHECK_TOP = 90               # повторно проверять только лучших N (а не всех проверенных)
RECHECK_MAX_SEC = 240   # повтор теперь с пробой данных, нужно больше времени
PROBE_STOP_AFTER_OK = 1        # после стольких успешных запросов через прокси дальше не пингуем
DNS_THREADS = 128              # потоков для DNS (по умолчанию ~12 — резолв был узким местом)

# ЭТАП 3: повторная проверка победителей спустя время (отсекает «мигающие» конфиги)
# Не прошедшие повтор НЕ выбрасываются, а уходят в запас (см. ALLOW_UNVERIFIED_FILL) —
# они один раз реально отработали через xray, так что лучше непроверенных.
VERIFY_TWICE = True

# Пинг через прокси включает рукопожатия, поэтому порог 200 мс отсекал почти всё рабочее.
# Теперь это только отсечка «совсем нереально»; порядок задаётся пингом.
MAX_PING_MS = 3000
GOOD_PING_MS = 300

# Если проверенных меньше MIN_TOTAL — добрать запасными (не подтвердились при повторе,
# либо прошли TCP+TLS и tier >= FILL_MIN_TIER), но только теми, кого xray НЕ забраковал явно.
ALLOW_UNVERIFIED_FILL = True
FILL_MIN_TIER = 3   # запас — только tier 3+ (IP в БС); раньше было 2 (просто РФ-IP / SNI) — это и был мусор на LTE

# сколько вариантов одного IP:порт отдавать xray (разные SNI/fp одного сервера)
VARIANTS_PER_SERVER = 5   # больше вариантов SNI/ключей = больше шансов набрать 30
# сколько конфигов с одного IP:порт может попасть в ИТОГ (раньше был 1 — это сильно сокращало список,
# т.к. у многих серверов несколько рабочих ключей/SNI на одном IP:порту)
MAX_PER_ENDPOINT = 3

# --- СТРОГИЙ РЕЖИМ БС ---
# tier: 4 = IP входа в списках БС И SNI/Host из БС (оба признака сразу — лучшее)
#       3 = IP входа в списках БС ИЛИ РФ-вход И (SNI из БС ИЛИ ASN из списка ИЛИ каскад РФ→мир)
#       2 = только SNI из БС ИЛИ только IP в РФ;  1 = БС только по названию
# «SNI из БС» считается по тому, что реально видит оператор: SNI (tls/reality) или Host (без TLS),
# а не по любому домену в конфиге (см. WL_STRICT_SNI).
# Нестабильность между запусками снижает tier на 1.
STRICT_WL = True
STRICT_MIN_TIER = 3
ONLY_XRAY_PROTOCOLS = True  # hysteria2/tuic/ssr (UDP) нельзя честно проверить — выбрасываются

ASN_WL_KEYWORDS = (
    "yandex", "vkontakte", "vk.com", "mail.ru", "sber", "selectel", "timeweb",
    "rostelecom", "mts", "megafon", "beeline", "vimpelcom", "tele2", "rtcomm",
)

# --- ПРОВЕРКА ПОД БС (v2) ---
# Раннер сам НЕ в режиме белых списков, поэтому «открылся сайт» ещё не значит «заработает в БС».
# Что добавлено: (1) домен БС считается по SNI/Host, который видит ТСПУ; (2) IP входа ищется в
# ОБЪЕДИНЕНИИ всех списков БС; (3) после 204 качаем небольшой кусок данных через прокси —
# отсекает конфиги, которые «соединяются», но в клиенте дают «Тайм-аут» (стоп данных).
WL_STRICT_SNI = True
DATA_PROBE = True                 # проба данных через прокси (только для прошедших 204)
DATA_PROBE_BYTES = 150_000        # сколько байт качаем
DATA_PROBE_MIN_KBPS = 30          # минимальная скорость, КБ/с
DATA_PROBE_TIMEOUT = 8.0          # сек на один URL
DATA_PROBE_TRIES = 2              # сколько URL пробуем у одного конфига
DATA_PROBE_URLS = (               # перед запуском проверяются напрямую с раннера; недоступные отбрасываются.
    "https://speed.cloudflare.com/__down?bytes=200000",
    "http://cachefly.cachefly.net/10mb.test",
    "http://speedtest.tele2.net/1MB.zip",
)
# Не прошёл пробу данных (но 204 был) — раньше уходил в запас и добивал подписку («Тайм-аут» в клиенте).

# --- ПАРСЕР v3: меньше «Тайм-аут / Соединение закрыто / UNIMPLEMENTED» ---
# Запас подписки: раньше туда шли (а) «204 есть, данных нет», (б) конфиги, которых xray вообще не проверял.
FILL_WEAK = False          # True = вернуть «204 есть, данных нет» в запас
FILL_UNVERIFIED = False    # True = вернуть в запас конфиги, не проверенные xray (только TCP/TLS)
# Проверять как клиент: сертификат TLS проверяется, если в ссылке нет allowInsecure=1/insecure=1.
# Раннер раньше всегда ставил allowInsecure=True: самоподписанный/чужой сертификат проходил у него,
# а в телефоне давал «Соединение закрыто».
STRICT_TLS_VERIFY = True
# Дополнительная проба после загрузки: пауза (мёртвые keep-alive/mux/xhttp-сессии) и HTTPS с проверкой сертификата.
DATA_PROBE_STRICT = True
DATA_PROBE_IDLE = 2.5      # сек простоя перед повторным запросом по тому же соединению
HTTPS_PROBE_URLS = (
    "https://www.gstatic.com/generate_204",
    "https://cp.cloudflare.com/generate_204",
)
# UNIMPLEMENTED в клиенте = gRPC (неверный serviceName или сервер за CDN без gRPC). Такие конфиги — на уровень ниже.
GRPC_PENALTY = 1
# Заведомо битые сочетания и параметры reality отсеиваются ещё до xray.
VALIDATE_PARAMS = True

# --- НОВОГОДНЯЯ ТЕМА НАЗВАНИЙ (временная) ---
# Включается сама с NY_FROM и САМА выключается после NY_UNTIL — ничего удалять не нужно.
# Выключить вручную: NY_THEME = False.
NY_THEME = True
NY_FROM = "2026-12-01"
NY_UNTIL = "2027-01-14"           # включительно
NY_MARKS = ("🎄", "🎅", "⛄", "🎁", "🦌", "🔔")   # перед названием, по кругу
NY_TAIL = "❄️"                    # в конце названия ("" = без хвоста)
NY_TITLE = True                   # добавить значок к #profile-title закреплённой шапки
NY_TITLE_MARK = "🎄"
CITY_KEEP_LATIN = False           # город, которого нет в словаре и он не на кириллице: False = не писать

# --- стабильность между запусками ---
STABILITY_ENABLED = True
STABILITY_RUNS = 3
STABILITY_MIN = 2
STATE_FILE = Path("output/state.json")   # закоммить вместе с sub.txt, иначе история не сохранится

# --- каскады (вход в РФ -> выход в другой стране), только с xray ---
KEEP_CASCADES = True
CASCADE_ENTRY_COUNTRIES = ("RU",)
CASCADE_LABEL = "(вход {flag} {country})"   # {flag} {country} {code}

# --- режим белых списков ---
WHITELIST_ONLY = True
WL_TRUST_NAME = False        # название «БС» в источнике — просто слова автора, не доказательство
WL_ACCEPT_RU_IP = True
# --- ЖЁСТКИЙ РЕЖИМ ПОД LTE (мобильные белые списки) ---
# На LTE оператор пропускает только IP из белых списков. Раннер сам вне БС, поэтому «xray прошёл»
# НЕ значит «заработает на LTE». Единственный честный признак — IP входа в списках БС.
# True  = в подписку попадают ТОЛЬКО конфиги, у которых IP входа есть в списках БС
#         (российский IP / SNI из БС / название без IP в списках — больше НЕ пропуск);
#         мусором до MIN_TOTAL подписка не добивается: лучше 12 рабочих, чем 25 с мёртвыми.
WL_REQUIRE_IP = True   # СТРОГО: все IP входа должны быть в белых списках
WL_RU_ENTRY_TIER = 3     # tier конфига с российским IP входа (без IP/SNI в списках БС)
WL_PREFER_TIER4 = True    # на LTE берём только IP из БС + SNI/Host из БС; tier 3 — лишь если tier 4 мало
WL_TIER4_MIN = 8
WL_ONLY_RU_SERVERS = False   # True = только РЕАЛЬНЫЙ выходной IP в РФ (выбросит каскады)

WL_DOMAINS = (
    # Яндекс
    "yandex.ru", "yandex.com", "yandex.net", "ya.ru", "yastatic.net",
    "yandexcloud.net", "dzen.ru", "kinopoisk.ru", "rutube.ru",
    # VK / Mail.ru
    "vk.com", "vk.ru", "vkontakte.ru", "userapi.com", "vkuser.net", "vk-cdn.net",
    "mail.ru", "ok.ru", "my.com", "max.ru", "rambler.ru",
    # Маркетплейсы / сервисы
    "ozon.ru", "wildberries.ru", "wb.ru", "wbbasket.ru", "avito.ru", "2gis.ru", "2gis.com", "hh.ru", "cdek.ru",
    "x5.ru", "ads.x5.ru", "okko.tv", "dobro.ru", "maxtelemost.com",
    # Банки
    "sber.ru", "sberbank.ru", "sberdevices.ru", "tbank.ru", "tinkoff.ru",
    "vtb.ru", "alfabank.ru", "gazprombank.ru",
    # Госуслуги / операторы / прочее
    "gosuslugi.ru", "mos.ru", "nalog.gov.ru", "gov.ru", "rzd.ru",
    "mts.ru", "megafon.ru", "beeline.ru", "tele2.ru",
    "ria.ru", "lenta.ru", "rbc.ru", "kommersant.ru",
    # Домены авторов БС-конфигов (работают за счёт IP). "name.*" = любая зона (.homes, .net, .xyz ...)
    "sysopnova.art", "shprcdn.*", "portshaper.com", "cdnguard.org", "dismissaltree.net",
    "guardora.pro", "tunnelgate.org", "avroraservice.online", "centermass.net",
)

# --- внешние списки БС ---
# ВАЖНО: теперь грузятся ВСЕ ссылки и объединяются. Раньше брался только первый скачавшийся —
# второй источник был лишь запасным и реально не использовался.
WL_LISTS_ENABLED = True
WL_SNI_URLS = (
    "https://github.com/ancored/ru-mobile-whitelist/releases/latest/download/ru-mobile-whitelist-sni.txt",
    "https://raw.githubusercontent.com/kort0881/russia-whitelist/refs/heads/main/data/upstream/whitelist-domains-upstream.txt",
    "https://raw.githubusercontent.com/hxehex/russia-mobile-internet-whitelist/main/whitelist.txt",   # NEW
)
WL_IP_URLS = (
    "https://github.com/ancored/ru-mobile-whitelist/releases/latest/download/ru-mobile-whitelist-ip.txt",
    "https://raw.githubusercontent.com/kort0881/russia-whitelist/refs/heads/main/data/upstream/ipwhitelist.txt",
    # NEW: hxehex/russia-mobile-internet-whitelist — отдельные IP и подсети (CIDR)
    "https://raw.githubusercontent.com/hxehex/russia-mobile-internet-whitelist/main/ipwhitelist.txt",
    "https://raw.githubusercontent.com/hxehex/russia-mobile-internet-whitelist/main/cidrwhitelist.txt",
    # по желанию ещё один (~4000 CIDR, hydraponique/roscomvpn-geoip) — раскомментируй:
    # "https://cdn.jsdelivr.net/gh/hydraponique/roscomvpn-geoip/release/text/whitelist.txt",
)

# --- загрузка и проверка списков БС (v3) ---
WL_FETCH_TIMEOUT = 20.0       # сек на одну попытку скачать список БС
WL_FETCH_RETRIES = 3          # попыток на ссылку (404/403 не повторяются — файла там нет)
WL_USE_MIRRORS = True         # GitHub-ссылка не скачалась -> пробуем зеркало jsDelivr
WL_CACHE_DIR = Path("output/wl_cache")   # последняя удачная копия каждого списка (коммить вместе с sub.txt)
WL_CACHE_MAX_AGE_H = 96       # кэш старше этого возраста не используется
WL_MIN_REPOS = 2              # меньше стольких репозиториев с IP-диапазонами -> громкое предупреждение
WL_VOTES_RANK = True          # IP найден в 2+ репозиториях -> при равном tier ранжируется выше

SHOW_SNI_STATS = False      # топ SNI по каждому источнику (засоряет лог; включай при отладке)

WL_NAME_REGEX = re.compile(
    r"(?<!\w)(бс|белы[йхе]\w*\s*спис\w*|white\s*-?list|whitelist)(?!\w)",
    re.IGNORECASE,
)

FETCH_TIMEOUT = 15.0
GEO_BATCH_INTERVAL = 4.3
GEO_FALLBACK_TIMEOUT = 6.0
BASE_LOCAL_PORT = 21000
OUTPUT_FILE = Path("output/sub.txt")

PROTOCOLS = (
    "vless://", "vmess://", "trojan://", "ss://", "ssr://",
    "hysteria2://", "hy2://", "tuic://",
)
XRAY_SUPPORTED = ("vless://", "vmess://", "trojan://", "ss://")

GEO_FALLBACK_RU = (
    ("sypexgeo", "https://api.sypexgeo.net/json/{ip}"),
    ("2ip.me",   "https://api.2ip.me/geo.json?ip={ip}"),
)
GEO_FALLBACK_WEST = (
    ("ipinfo.io", "https://ipinfo.io/{ip}/json"),
    ("ipapi.co",  "https://ipapi.co/{ip}/json/"),
    ("geojs.io",  "https://get.geojs.io/v1/ip/geo/{ip}.json"),
)

# ---- глобальное состояние ----
XRAY_ON = False             # выставляется в main()
EXIT_GEO = {}               # config -> (country_code, geo_name, exit_ip)
IP_CC = {}                  # ip сервера -> код страны
IP_ASN = {}                 # ip сервера -> ASN
SRC_OF = {}                 # config -> номер источника
TLS_OK = {}                 # config -> прошёл ли TLS-рукопожатие
XRAY_FAILED = set()         # xray явно забраковал
SPEED = {}                  # config -> КБ/с пробы данных
WEAK = {}                   # config -> пинг: 204 был, а пробу данных не прошёл (идёт в запас)
DATA_PROBE_ON = False       # выставляется перед проверкой (если URL-ы доступны с раннера)
DATA_PROBE_URLS_OK = []
STATE = {}
RESULTS = {}


# ============================================================
# НАЗВАНИЯ СТРАН
# ============================================================

COUNTRY_NAMES = {
    "RU": "Россия", "DE": "Германия", "NL": "Нидерланды", "FI": "Финляндия",
    "SE": "Швеция", "NO": "Норвегия", "DK": "Дания", "FR": "Франция",
    "GB": "Великобритания", "UK": "Великобритания", "US": "США", "CA": "Канада",
    "PL": "Польша", "CZ": "Чехия", "CH": "Швейцария", "AT": "Австрия",
    "BE": "Бельгия", "IT": "Италия", "ES": "Испания", "PT": "Португалия",
    "IE": "Ирландия", "IS": "Исландия", "EE": "Эстония", "LV": "Латвия",
    "LT": "Литва", "UA": "Украина", "BY": "Беларусь", "KZ": "Казахстан",
    "UZ": "Узбекистан", "GE": "Грузия", "AM": "Армения", "AZ": "Азербайджан",
    "TR": "Турция", "IL": "Израиль", "AE": "ОАЭ", "JP": "Япония",
    "KR": "Южная Корея", "CN": "Китай", "HK": "Гонконг", "SG": "Сингапур",
    "IN": "Индия", "AU": "Австралия", "BR": "Бразилия", "MX": "Мексика",
    "AR": "Аргентина", "CL": "Чили", "ZA": "ЮАР", "RO": "Румыния",
    "BG": "Болгария", "GR": "Греция", "HU": "Венгрия", "SK": "Словакия",
    "SI": "Словения", "HR": "Хорватия", "RS": "Сербия", "LU": "Люксембург",
    "LI": "Лихтенштейн", "MT": "Мальта", "CY": "Кипр", "TH": "Таиланд",
    "VN": "Вьетнам", "ID": "Индонезия", "MY": "Малайзия", "PH": "Филиппины",
    "NZ": "Новая Зеландия", "TW": "Тайвань", "EG": "Египет",
    "MD": "Молдова", "KG": "Киргизия", "TJ": "Таджикистан", "TM": "Туркменистан",
    "MN": "Монголия", "SA": "Саудовская Аравия", "QA": "Катар", "KW": "Кувейт",
    "IR": "Иран", "PK": "Пакистан", "BD": "Бангладеш", "LK": "Шри-Ланка",
    "KH": "Камбоджа", "MA": "Марокко", "NG": "Нигерия", "KE": "Кения",
    "CO": "Колумбия", "PE": "Перу", "UY": "Уругвай", "BA": "Босния и Герцеговина",
    "MK": "Северная Македония", "AL": "Албания", "ME": "Черногория", "XK": "Косово",
}

# Города по-русски (ключи — латиницей, без диакритики, в нижнем регистре).
# Нужны на случай, если гео-сервис вернул англоязычное название.
CITY_RU = {
    # Россия
    "moscow": "Москва", "saint petersburg": "Санкт-Петербург", "st petersburg": "Санкт-Петербург",
    "st. petersburg": "Санкт-Петербург", "saint-petersburg": "Санкт-Петербург",
    "novosibirsk": "Новосибирск", "yekaterinburg": "Екатеринбург", "ekaterinburg": "Екатеринбург",
    "kazan": "Казань", "nizhny novgorod": "Нижний Новгород", "samara": "Самара", "ufa": "Уфа",
    "rostov-on-don": "Ростов-на-Дону", "rostov on don": "Ростов-на-Дону", "krasnodar": "Краснодар",
    "krasnoyarsk": "Красноярск", "voronezh": "Воронеж", "perm": "Пермь", "volgograd": "Волгоград",
    "saratov": "Саратов", "tyumen": "Тюмень", "omsk": "Омск", "chelyabinsk": "Челябинск",
    "irkutsk": "Иркутск", "khabarovsk": "Хабаровск", "vladivostok": "Владивосток",
    "yaroslavl": "Ярославль", "sochi": "Сочи", "kaliningrad": "Калининград", "murmansk": "Мурманск",
    "tula": "Тула", "ryazan": "Рязань", "lipetsk": "Липецк", "kirov": "Киров", "orenburg": "Оренбург",
    "penza": "Пенза", "ulyanovsk": "Ульяновск", "tomsk": "Томск", "kemerovo": "Кемерово",
    "barnaul": "Барнаул", "izhevsk": "Ижевск", "tolyatti": "Тольятти", "stavropol": "Ставрополь",
    "makhachkala": "Махачкала", "petrozavodsk": "Петрозаводск", "arkhangelsk": "Архангельск",
    # Европа
    "frankfurt am main": "Франкфурт-на-Майне", "frankfurt": "Франкфурт-на-Майне",
    "amsterdam": "Амстердам", "rotterdam": "Роттердам", "the hague": "Гаага", "den haag": "Гаага",
    "haarlem": "Харлем", "almere": "Алмере", "meppel": "Мепел", "hoofddorp": "Хофддорп",
    "helsinki": "Хельсинки", "espoo": "Эспоо", "tampere": "Тампере", "vantaa": "Вантаа",
    "stockholm": "Стокгольм", "gothenburg": "Гётеборг", "malmo": "Мальмё", "oslo": "Осло",
    "copenhagen": "Копенгаген", "berlin": "Берлин", "munich": "Мюнхен", "hamburg": "Гамбург",
    "nuremberg": "Нюрнберг", "falkenstein": "Фалькенштайн", "gunzenhausen": "Гунценхаузен",
    "dusseldorf": "Дюссельдорф", "cologne": "Кёльн", "dortmund": "Дортмунд", "paris": "Париж",
    "roubaix": "Рубе", "strasbourg": "Страсбург", "marseille": "Марсель", "gravelines": "Гравлин",
    "london": "Лондон", "manchester": "Манчестер", "slough": "Слау", "dublin": "Дублин",
    "madrid": "Мадрид", "barcelona": "Барселона", "lisbon": "Лиссабон", "milan": "Милан",
    "rome": "Рим", "zurich": "Цюрих", "geneva": "Женева", "vienna": "Вена", "prague": "Прага",
    "warsaw": "Варшава", "krakow": "Краков", "poznan": "Познань", "wroclaw": "Вроцлав",
    "budapest": "Будапешт", "bucharest": "Бухарест", "sofia": "София", "athens": "Афины",
    "belgrade": "Белград", "zagreb": "Загреб", "ljubljana": "Любляна", "bratislava": "Братислава",
    "riga": "Рига", "vilnius": "Вильнюс", "tallinn": "Таллин", "kyiv": "Киев", "kiev": "Киев",
    "kharkiv": "Харьков", "odesa": "Одесса", "odessa": "Одесса", "minsk": "Минск",
    "chisinau": "Кишинёв", "tbilisi": "Тбилиси", "yerevan": "Ереван", "baku": "Баку",
    "luxembourg": "Люксембург", "brussels": "Брюссель", "reykjavik": "Рейкьявик",
    # Азия / Ближний Восток / Африка
    "istanbul": "Стамбул", "ankara": "Анкара", "tel aviv": "Тель-Авив", "dubai": "Дубай",
    "abu dhabi": "Абу-Даби", "almaty": "Алматы", "astana": "Астана", "nur-sultan": "Астана",
    "tashkent": "Ташкент", "bishkek": "Бишкек", "tokyo": "Токио", "osaka": "Осака", "seoul": "Сеул",
    "hong kong": "Гонконг", "singapore": "Сингапур", "taipei": "Тайбэй", "bangkok": "Бангкок",
    "kuala lumpur": "Куала-Лумпур", "jakarta": "Джакарта", "mumbai": "Мумбаи", "delhi": "Дели",
    "new delhi": "Дели", "beijing": "Пекин", "shanghai": "Шанхай", "sydney": "Сидней",
    "melbourne": "Мельбурн", "johannesburg": "Йоханнесбург", "cairo": "Каир",
    # Америка
    "new york": "Нью-Йорк", "ashburn": "Эшберн", "los angeles": "Лос-Анджелес",
    "san francisco": "Сан-Франциско", "san jose": "Сан-Хосе", "seattle": "Сиэтл", "chicago": "Чикаго",
    "dallas": "Даллас", "miami": "Майами", "atlanta": "Атланта", "phoenix": "Феникс", "denver": "Денвер",
    "boston": "Бостон", "washington": "Вашингтон", "montreal": "Монреаль", "toronto": "Торонто",
    "vancouver": "Ванкувер", "sao paulo": "Сан-Паулу", "mexico city": "Мехико",
    "buenos aires": "Буэнос-Айрес", "santiago": "Сантьяго",
}


# ============================================================
# BASE64
# ============================================================

def b64decode_safe(value):
    if not value:
        return None
    value = value.strip()
    value = value.replace("-", "+").replace("_", "/")
    value += "=" * (-len(value) % 4)
    try:
        return base64.b64decode(value, validate=False).decode("utf-8", errors="ignore")
    except Exception:
        return None


# ============================================================
# ФЛАГ / НАЗВАНИЕ СТРАНЫ
# ============================================================

FLAG_RE = re.compile("[\U0001F1E6-\U0001F1FF]{2}")


def get_country_flag(country_code):
    if not country_code or len(country_code) != 2 or not country_code.isalpha():
        return "🌐"
    country_code = country_code.upper()
    return chr(ord(country_code[0]) + 127397) + chr(ord(country_code[1]) + 127397)


def flag_to_code(flag):
    return "".join(chr(ord(ch) - 0x1F1E6 + 65) for ch in flag)


def get_country_name(country_code):
    if not country_code:
        return "Неизвестная страна"
    return COUNTRY_NAMES.get(country_code.upper(), country_code.upper())


_CYR_RE = re.compile(r"[А-Яа-яЁё]")


def ru_city(city):
    """Город по-русски: уже кириллица — как есть; иначе словарь CITY_RU; иначе None (см. CITY_KEEP_LATIN)."""
    if not city:
        return None
    c = re.sub(r"\s+", " ", str(city)).strip()
    if not c:
        return None
    if _CYR_RE.search(c):
        return c
    key = unicodedata.normalize("NFKD", c.lower())
    key = "".join(ch for ch in key if not unicodedata.combining(ch)).strip()
    if key in CITY_RU:
        return CITY_RU[key]
    for suffix in (" city", " district", " oblast", " region"):
        if key.endswith(suffix) and key[:-len(suffix)] in CITY_RU:
            return CITY_RU[key[:-len(suffix)]]
    return c if CITY_KEEP_LATIN else None


def make_geo_name(country_code, city):
    flag = get_country_flag(country_code)
    country = get_country_name(country_code)
    city = ru_city(city)
    if city:
        return f"{flag} {country} — {city}"
    return f"{flag} {country}"


# ============================================================
# НОВОГОДНЯЯ ТЕМА (временная, выключается сама после NY_UNTIL)
# ============================================================

def ny_active():
    if not NY_THEME:
        return False
    try:
        today = datetime.date.today()
        return datetime.date.fromisoformat(NY_FROM) <= today <= datetime.date.fromisoformat(NY_UNTIL)
    except ValueError:
        return False


def style_name(name, index):
    """Оформляет итоговое имя конфига. Вне новогоднего периода возвращает имя без изменений."""
    if not name or not ny_active():
        return name
    mark = NY_MARKS[index % len(NY_MARKS)] if NY_MARKS else ""
    parts = [p for p in (mark, name, NY_TAIL) if p]
    return " ".join(parts)


def style_pinned(line):
    """Значок на #profile-title закреплённой шапки (сами закреплённые конфиги не трогаем)."""
    if NY_TITLE and ny_active() and line.startswith("#profile-title:") and NY_TITLE_MARK not in line:
        return line.rstrip() + NY_TITLE_MARK
    return line


# ============================================================
# ПЕРЕИМЕНОВАНИЕ
# ============================================================

def rename_config(line, new_name):
    if line.startswith("vmess://"):
        decoded = b64decode_safe(line[len("vmess://"):])
        if decoded:
            try:
                obj = json.loads(decoded)
                obj["ps"] = new_name
                encoded = base64.b64encode(
                    json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                ).decode("utf-8")
                return "vmess://" + encoded
            except Exception:
                pass
        return line

    base_line = line.split("#", 1)[0]
    return f"{base_line}#{quote(new_name)}"


# ============================================================
# ИЗВЛЕЧЕНИЕ КОНФИГОВ
# ============================================================

def extract_lines(raw):
    if not raw:
        return []
    candidates = [raw]
    decoded = b64decode_safe(raw)
    if decoded and "://" in decoded:
        candidates.append(decoded)

    result = []
    for text in candidates:
        for line in text.splitlines():
            line = line.strip()
            if line.startswith(PROTOCOLS):
                result.append(line)
    return list(dict.fromkeys(result))


# ============================================================
# КЛЮЧИ ДЛЯ УДАЛЕНИЯ ДУБЛИКАТОВ
# ============================================================

_seen_keys = set()
_seen_lines = set()


def dedupe_key(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        if data:
            try:
                o = json.loads(data)
                return ("vmess", str(o.get("add")).strip().lower(), str(o.get("port")), str(o.get("id")))
            except Exception:
                pass
        return (line,)

    scheme, _, rest = line.partition("://")
    scheme = scheme.lower()
    if scheme == "hysteria2":
        scheme = "hy2"
    netloc = re.split(r"[/?#]", rest, maxsplit=1)[0]
    userinfo, _, hostport = netloc.rpartition("@")
    return (scheme, userinfo, hostport.lower())


def exact_line_key(line):
    if line.startswith("vmess://"):
        return line
    return line.split("#", 1)[0]


# ============================================================
# HOST / PORT / ПАРАМЕТРЫ
# ============================================================

def get_host_port(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        if not data:
            return None
        try:
            obj = json.loads(data)
            host = obj.get("add")
            port = int(obj.get("port"))
            if host and port:
                return host, port
        except Exception:
            return None
        return None

    try:
        parsed = urlparse(line)
        if parsed.hostname and parsed.port:
            return parsed.hostname, parsed.port
    except Exception:
        pass
    return None


def query_params(parsed):
    result = {}
    for key, values in parse_qs(parsed.query, keep_blank_values=True).items():
        if values:
            result[key.lower()] = values[0]
    return result


def first(params, *names):
    for name in names:
        value = params.get(name.lower())
        if value is not None:
            return value
    return None


# ============================================================
# ОПРЕДЕЛЕНИЕ КОНФИГОВ БЕЛЫХ СПИСКОВ
# ============================================================

def config_name(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        try:
            return str(json.loads(data).get("ps", ""))
        except Exception:
            return ""
    if "#" in line:
        return unquote(line.split("#", 1)[1])
    return ""


def config_domains(line):
    raw = []
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        try:
            obj = json.loads(data)
        except Exception:
            return set()
        raw = [obj.get("sni"), obj.get("host"), obj.get("add")]
    else:
        try:
            parsed = urlparse(line)
        except Exception:
            return set()
        params = query_params(parsed)
        raw = [params.get("sni"), params.get("servername"), params.get("host"), parsed.hostname]

    result = set()
    for value in raw:
        if not value:
            continue
        for part in unquote(str(value)).split(","):
            part = part.strip().strip(".").lower()
            if part:
                result.add(part)
    return result


def is_blocked(line):
    if not BLOCKED_DOMAINS:
        return False

    low = line.lower()
    low_decoded = unquote(low)
    if line.startswith("vmess://"):
        low_decoded += " " + (b64decode_safe(line[len("vmess://"):]) or "").lower()

    for blocked in BLOCKED_DOMAINS:
        blocked = blocked.lower()
        if blocked in low or blocked in low_decoded:
            return True

    for domain in config_domains(line):
        for blocked in BLOCKED_DOMAINS:
            blocked = blocked.lower()
            if domain == blocked or domain.endswith("." + blocked):
                return True
    return False


def get_sni(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        try:
            obj = json.loads(data)
            return (obj.get("sni") or obj.get("host") or obj.get("add") or "").split(",")[0].strip().lower()
        except Exception:
            return ""
    try:
        parsed = urlparse(line)
        params = query_params(parsed)
        value = params.get("sni") or params.get("servername") or params.get("host") or parsed.hostname or ""
        return unquote(value).split(",")[0].strip().lower()
    except Exception:
        return ""


def flag_code_from_name(line):
    match = FLAG_RE.search(config_name(line))
    if not match:
        return None
    return flag_to_code(match.group(0))


def print_sni_stats(configs):
    counter = Counter(get_sni(c) or "(пусто)" for c in configs)
    print("    SNI (топ-25):")
    for sni, count in counter.most_common(25):
        mark = "✓ БС" if domain_in_whitelist(sni) else "—"
        print(f"      {count:>4}  {sni:<40} {mark}")


# ============================================================
# DNS (асинхронно, с кэшем)
# ============================================================

_dns_cache = {}
_dns_all = {}               # host -> все IPv4 из DNS (у домена их бывает несколько)


async def resolve_ip(host):
    if host in _dns_cache:
        return _dns_cache[host]
    ip = None
    try:
        ipaddress.ip_address(host)
        ip = host
    except ValueError:
        try:
            loop = asyncio.get_running_loop()
            infos = await asyncio.wait_for(
                loop.getaddrinfo(host, None, family=socket.AF_INET, type=socket.SOCK_STREAM),
                timeout=5.0,
            )
            if infos:
                all_ips = list(dict.fromkeys(i[4][0] for i in infos))
                _dns_all[host] = all_ips
                # если у домена несколько A-записей — берём ту, что в списках БС (она решает всё)
                ip = next((a for a in all_ips if ip_in_wl(a)), all_ips[0])
        except Exception:
            ip = None
    _dns_cache[host] = ip
    return ip


# ============================================================
# ГЕО ВХОДА (IP сервера) + ASN: пакетно, с кэшем и соблюдением лимита ip-api
# ============================================================

_geo_lock = asyncio.Lock()
_last_batch = 0.0


async def ensure_ip_cc(session, hosts):
    global _last_batch

    hosts = [h for h in hosts if h]
    await asyncio.gather(*(resolve_ip(h) for h in hosts))

    ips = sorted({_dns_cache.get(h) for h in hosts if _dns_cache.get(h) and _dns_cache.get(h) not in IP_CC})

    for i in range(0, len(ips), 100):
        chunk = [ip for ip in ips[i:i + 100] if ip not in IP_CC]
        if not chunk:
            continue

        async with _geo_lock:
            for _ in range(3):
                wait = GEO_BATCH_INTERVAL - (time.monotonic() - _last_batch)
                if wait > 0:
                    await asyncio.sleep(wait)
                _last_batch = time.monotonic()

                try:
                    timeout = aiohttp.ClientTimeout(total=15.0)
                    async with session.post(
                        "http://ip-api.com/batch?fields=query,countryCode,as",
                        json=chunk, timeout=timeout,
                    ) as response:
                        if response.status == 200:
                            for item in await response.json(content_type=None):
                                if item.get("query"):
                                    IP_CC[item["query"]] = (item.get("countryCode") or "").upper()
                                    IP_ASN[item["query"]] = item.get("as") or ""
                            for ip in chunk:
                                IP_CC.setdefault(ip, "")
                            break
                        if response.status == 429:
                            await asyncio.sleep(15)
                            continue
                        break
                except Exception:
                    break


def entry_cc(config):
    hp = get_host_port(config)
    if not hp:
        return None
    ip = _dns_cache.get(hp[0])
    if not ip:
        return None
    return IP_CC.get(ip) or None


def entry_asn_ok(config):
    hp = get_host_port(config)
    if not hp:
        return False
    ip = _dns_cache.get(hp[0])
    asn = (IP_ASN.get(ip) or "").lower() if ip else ""
    return bool(asn) and any(k in asn for k in ASN_WL_KEYWORDS)


def is_cascade(config):
    if not KEEP_CASCADES or not XRAY_ON:
        return False
    info = EXIT_GEO.get(config)
    if not info or not info[0]:
        return False
    ent = entry_cc(config)
    if not ent or ent.upper() == info[0].upper():
        return False
    return (not CASCADE_ENTRY_COUNTRIES) or ent.upper() in CASCADE_ENTRY_COUNTRIES


def cascade_suffix(config):
    ent = entry_cc(config)
    return CASCADE_LABEL.format(flag=get_country_flag(ent), country=get_country_name(ent), code=ent or "")


# ============================================================
# ВНЕШНИЕ СПИСКИ БС (домены + IP-подсети)
# ============================================================

WL_SNI_SET = set()
WL_RANGES = {4: ([], []), 6: ([], [])}


def _list_lines(text):
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0].strip().lower()
        if line:
            yield line


def _build_ranges(nets):
    rng = sorted((int(n.network_address), int(n.broadcast_address)) for n in nets)
    merged = []
    for s, e in rng:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [m[0] for m in merged], [m[1] for m in merged]


def _url_label(url):
    """Короткая подпись списка для лога: владелец/репозиторий/файл."""
    p = url.split("/")
    if p[2] == "cdn.jsdelivr.net" and len(p) > 6:
        return f"{p[4]}/{p[5]}/{p[-1]}"
    if p[2] in ("github.com", "raw.githubusercontent.com") and len(p) > 5:
        return f"{p[3]}/{p[4]}/{p[-1]}"
    return f"{p[2]}/{p[-1]}"


WL_REPO_RANGES = {}         # репозиторий -> ranges (по каждому отдельно: для «голосов»)
_votes_cache = {}

_TOKEN_SPLIT = re.compile(r"[\s,;|]+")
_DOMAIN_RE = re.compile(r"^(?:[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+[a-z0-9-]{2,63}$")
_IPV4_PORT_RE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3}):\d{1,5}$")
_NET_LIKE_RE = re.compile(r"^[0-9a-f.:]+/\d{1,3}$")


def _looks_html(text):
    head = (text or "")[:400].lstrip().lower()
    return head.startswith(("<!doctype", "<html", "<head", "<?xml"))


def _clean_token(tok):
    tok = tok.strip().strip("\"'`[]()<>")
    if "://" in tok:
        tok = tok.split("://", 1)[1]
        if not _NET_LIKE_RE.match(tok):
            tok = tok.split("/", 1)[0]
    return tok


def parse_wl_text(text):
    """Универсальный разбор любого списка БС: домены, IP, CIDR, диапазоны «a-b», «ip:port», URL.
    Возвращает (домены:set, сети:{4:[],6:[]}, мусорных_токенов)."""
    domains, nets, bad = set(), {4: [], 6: []}, 0
    for raw in (text or "").lstrip("\ufeff").splitlines():
        line = raw.split("#", 1)[0].strip().lower()
        if not line or line.startswith("//"):
            continue
        for tok in _TOKEN_SPLIT.split(line):
            tok = _clean_token(tok)
            if not tok:
                continue
            m = _IPV4_PORT_RE.match(tok)
            if m:
                tok = m.group(1)

            # диапазон a.b.c.d-e.f.g.h
            if tok.count("-") == 1:
                a, b = tok.split("-")
                try:
                    ia, ib = ipaddress.ip_address(a), ipaddress.ip_address(b)
                    if ia.version == ib.version and int(ia) <= int(ib) and int(ib) - int(ia) < 2 ** 24:
                        nets[ia.version].extend(ipaddress.summarize_address_range(ia, ib))
                        continue
                except ValueError:
                    pass

            try:
                n = ipaddress.ip_network(tok, strict=False)
            except ValueError:
                n = None
            if n is not None:
                # защита от мусора: «0.0.0.0/0» и подобное выкосило бы вообще всё
                if (n.version == 4 and n.prefixlen < 8) or (n.version == 6 and n.prefixlen < 16):
                    bad += 1
                else:
                    nets[n.version].append(n)
                continue

            dom = tok.lstrip("*.").strip(".")
            if _DOMAIN_RE.match(dom):
                domains.add(dom)
            else:
                bad += 1
    return domains, nets, bad


def _repo_of(url):
    p = url.split("/")
    if len(p) > 4 and p[2] in ("github.com", "raw.githubusercontent.com"):
        return f"{p[3]}/{p[4]}"
    if len(p) > 5 and p[2] == "cdn.jsdelivr.net" and p[3] == "gh":
        return f"{p[4]}/{p[5].split('@')[0]}"
    return p[2] if len(p) > 2 else url


def _mirror_urls(url):
    """Зеркало jsDelivr для raw.githubusercontent.com (у релизов GitHub зеркала нет)."""
    if not WL_USE_MIRRORS:
        return []
    p = url.split("/")
    if len(p) < 7 or p[2] != "raw.githubusercontent.com":
        return []
    user, repo, rest = p[3], p[4], p[5:]
    if rest[:2] == ["refs", "heads"]:
        rest = rest[2:]
    if len(rest) < 2:
        return []
    return [f"https://cdn.jsdelivr.net/gh/{user}/{repo}@{rest[0]}/{'/'.join(rest[1:])}"]


def _cache_path(url):
    return WL_CACHE_DIR / (hashlib.md5(url.encode("utf-8")).hexdigest()[:12] + ".txt")


def _cache_read(url):
    try:
        raw = _cache_path(url).read_text(encoding="utf-8")
        m = re.match(r"# cached-at: (\d+)\n", raw)
        if not m or time.time() - int(m.group(1)) > WL_CACHE_MAX_AGE_H * 3600:
            return None
        return raw[m.end():]
    except Exception:
        return None


def _cache_write(url, text):
    try:
        WL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        _cache_path(url).write_text(f"# cached-at: {int(time.time())}\n{text}", encoding="utf-8")
    except Exception:
        pass


async def _get_text(session, url, timeout_s):
    try:
        timeout = aiohttp.ClientTimeout(total=timeout_s)
        async with session.get(url, timeout=timeout, allow_redirects=True) as r:
            r.raise_for_status()
            return await r.text(errors="ignore"), None
    except aiohttp.ClientResponseError as e:
        return None, e.status
    except Exception as e:
        return None, (str(e) or e.__class__.__name__)[:80]


async def fetch_wl_list(session, url):
    """(текст, откуда, ошибки). Порядок: сама ссылка (с повторами) -> зеркало -> кэш прошлого запуска."""
    errors = []
    for u, how in [(url, "сеть")] + [(m, "зеркало") for m in _mirror_urls(url)]:
        for attempt in range(max(1, WL_FETCH_RETRIES)):
            text, err = await _get_text(session, u, WL_FETCH_TIMEOUT)
            if text is not None and text.strip() and not _looks_html(text):
                _cache_write(url, text)
                return text, how, errors
            errors.append(f"{how}: {err if text is None else 'пусто / не список'}")
            if isinstance(err, int) and 400 <= err < 500 and err != 429:
                break                       # файла нет или доступ закрыт — повтор бессмысленен
            await asyncio.sleep(1.5 * (attempt + 1))
    cached = _cache_read(url)
    if cached:
        return cached, "кэш", errors
    return None, None, errors


def _range_size(ranges):
    starts, ends = ranges
    return sum(e - s + 1 for s, e in zip(starts, ends))


async def load_wl_lists(session):
    """Грузит ВСЕ ссылки параллельно (повторы -> зеркало -> кэш), разбирает универсальным парсером
    и объединяет: домены -> WL_SNI_SET, IP/подсети -> WL_RANGES (union) + WL_REPO_RANGES (по репозиториям)."""
    if not WL_LISTS_ENABLED:
        return

    urls = list(dict.fromkeys(list(WL_SNI_URLS) + list(WL_IP_URLS)))
    got = await asyncio.gather(*(fetch_wl_list(session, u) for u in urls))

    repo_nets = defaultdict(lambda: {4: [], 6: []})
    repo_files = defaultdict(lambda: [0, 0])          # репозиторий -> [скачано, всего]
    problems = []

    print("[i] Списки БС:")
    for url, (text, how, errors) in zip(urls, got):
        repo = _repo_of(url)
        repo_files[repo][1] += 1
        label = _url_label(url)
        if text is None:
            reason = "; ".join(dict.fromkeys(errors)) if errors else "нет ответа"
            problems.append(f"{label} ({reason})")
            print(f"    ✗ {label}: НЕ СКАЧАЛСЯ ({reason})")
            continue
        repo_files[repo][0] += 1
        domains, nets, bad = parse_wl_text(text)
        new_dom = len(domains - WL_SNI_SET)
        WL_SNI_SET.update(domains)
        for v in (4, 6):
            repo_nets[repo][v].extend(nets[v])
        n_ip = len(nets[4]) + len(nets[6])
        src = "" if how == "сеть" else f" [{how}]"
        junk = f", не разобрано {bad}" if bad else ""
        print(f"    ✓ {label}{src}: доменов +{new_dom}, IP/CIDR {n_ip}{junk}")

    for repo, nets in repo_nets.items():
        WL_REPO_RANGES[repo] = {v: _build_ranges(nets[v]) for v in (4, 6)}
    for v in (4, 6):
        WL_RANGES[v] = _build_ranges([n for nets in repo_nets.values() for n in nets[v]])
    _votes_cache.clear()

    print("[i] Белые IP по репозиториям (IPv4-адресов в диапазонах):")
    ip_repos = 0
    for repo, (ok, total) in sorted(repo_files.items()):
        size = _range_size(WL_REPO_RANGES[repo][4]) if repo in WL_REPO_RANGES else 0
        ip_repos += 1 if size else 0
        size_txt = f"{size:,}".replace(",", " ")
        print(f"    {repo}: файлов {ok}/{total}, адресов {size_txt}")
    print(f"[i] Списки БС (объединены): доменов {len(WL_SNI_SET)}, "
          f"диапазонов IPv4 {len(WL_RANGES[4][0])}, IPv6 {len(WL_RANGES[6][0])}, "
          f"репозиториев с IP: {ip_repos}")

    if problems:
        print(f"[!] Не загрузилось списков БС: {len(problems)} из {len(urls)} — {'; '.join(problems)}")
    if ip_repos < WL_MIN_REPOS:
        print(f"[!] Белые IP получены только из {ip_repos} репозитория(ев) (нужно >= {WL_MIN_REPOS}) — "
              f"проверка по IP слабее обычного. Смотри строки ✗ выше: там причина.")
    if not WL_SNI_SET and not WL_RANGES[4][0]:
        print("[!] Списки БС не загрузились — работаю только по встроенным WL_DOMAINS")


def _in_ranges(ranges, ip):
    if not ip:
        return False
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    starts, ends = ranges[a.version]
    if not starts:
        return False
    n = int(a)
    i = bisect.bisect_right(starts, n) - 1
    return i >= 0 and n <= ends[i]


def ip_in_wl(ip):
    return _in_ranges(WL_RANGES, ip)


def wl_ip_repos(ip):
    """В каких репозиториях (из загруженных) найден этот IP."""
    if not ip:
        return ()
    return tuple(r for r, rng in WL_REPO_RANGES.items() if _in_ranges(rng, ip))


def entry_wl_confirmed(config):
    """IP входа подтверждён 2+ независимыми репозиториями (надёжнее, чем из одного)."""
    if not WL_VOTES_RANK:
        return False
    hp = get_host_port(config)
    if not hp:
        return False
    ip = _dns_cache.get(hp[0]) or hp[0]
    v = _votes_cache.get(ip)
    if v is None:
        v = _votes_cache[ip] = len(wl_ip_repos(ip))
    return v >= 2


def wl_hit_report(alive):
    """Статистика: сколько адресов входа найдено в белых IP и каким репозиториям это обязано."""
    if not WL_REPO_RANGES:
        return
    hit, only = Counter(), Counter()
    in_wl = multi = 0
    seen = set()
    for c, _ in alive:
        hp = get_host_port(c)
        if not hp:
            continue
        ip = _dns_cache.get(hp[0]) or hp[0]
        if ip in seen:
            continue
        seen.add(ip)
        repos = wl_ip_repos(ip)
        if not repos:
            continue
        in_wl += 1
        multi += len(repos) > 1
        for r in repos:
            hit[r] += 1
        if len(repos) == 1:
            only[repos[0]] += 1
    print(f"[i] Адресов входа в белых IP: {in_wl} из {len(seen)}; подтверждено 2+ репозиториями: {multi}")
    for repo in sorted(WL_REPO_RANGES):
        print(f"    {repo}: найдено {hit[repo]}, из них только здесь {only[repo]}")


# ============================================================
# ФИЛЬТР БЛОКИРОВОК (РКН + CDN) — аналог cheburcheck.ru
# ============================================================

BLOCK_RKN = {4: ([], []), 6: ([], [])}
BLOCK_CDN = {4: ([], []), 6: ([], [])}
BLOCK_STATS = Counter()


def _parse_nets(text):
    nets = {4: [], 6: []}
    for line in _list_lines(text):
        parts = line.split()
        if not parts:
            continue
        try:
            n = ipaddress.ip_network(parts[0], strict=False)
        except ValueError:
            continue
        # защита от мусора в списке: «0.0.0.0/0» и подобное выкосило бы вообще всё
        if (n.version == 4 and n.prefixlen < 8) or (n.version == 6 and n.prefixlen < 16):
            continue
        nets[n.version].append(n)
    return nets


async def _load_first(session, urls):
    for url in urls:
        raw = await fetch(session, url, LIST_FETCH_TIMEOUT)
        if raw and raw.strip():
            return raw, url
    return None, None


async def _load_block_list(session, urls, target):
    raw, _ = await _load_first(session, urls)
    if not raw:
        return 0
    loop = asyncio.get_running_loop()
    nets = await loop.run_in_executor(None, _parse_nets, raw)
    for v in (4, 6):
        target[v] = _build_ranges(nets[v])
    return len(nets[4]) + len(nets[6])


async def _zero():
    return 0


async def load_block_lists(session):
    if not BLOCKLIST_ENABLED:
        return
    n_rkn, n_cdn = await asyncio.gather(
        _load_block_list(session, BLOCK_RKN_URLS, BLOCK_RKN) if BLOCK_DROP_RKN else _zero(),
        _load_block_list(session, BLOCK_CDN_URLS, BLOCK_CDN) if BLOCK_DROP_CDN else _zero(),
    )
    print(f"[i] Фильтр блокировок (как Чебурчек): РКН {n_rkn} записей, CDN/хостинги {n_cdn} записей")
    if BLOCK_DROP_RKN and not n_rkn:
        print("[!] Список РКН (antifilter) не скачался — эта часть фильтра отключена на этот запуск")
    if BLOCK_DROP_CDN and not n_cdn:
        print("[!] Список CDN не скачался — эта часть фильтра отключена на этот запуск")


def block_reason(ip):
    """'cdn' / 'rkn' / None. IP из списка БС не трогаем (BLOCK_KEEP_WL_IP)."""
    if not BLOCKLIST_ENABLED or not ip:
        return None
    if BLOCK_KEEP_WL_IP and ip_in_wl(ip):
        return None
    if BLOCK_DROP_CDN and _in_ranges(BLOCK_CDN, ip):
        return "cdn"
    if BLOCK_DROP_RKN and _in_ranges(BLOCK_RKN, ip):
        return "rkn"
    return None


def _non_global_ip(ip):
    try:
        return not ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


def sane_config(line):
    """Дёшево отсекает конфиги, которые xray гарантированно не примет (не тратим на них процесс)."""
    if line.startswith(("vless://", "trojan://")):
        try:
            params = query_params(urlparse(line))
        except Exception:
            return True
        if (first(params, "security") or "").lower() == "reality" and not first(params, "pbk", "publickey"):
            return False
    return True


async def drop_blocked(configs):
    """Убирает: битые, с локальным/нерезолвящимся адресом, из списков РКН и CDN.
    Возвращает (оставшиеся, Counter причин)."""
    why = Counter()
    if not configs:
        return configs, why

    hosts = {hp[0] for hp in (get_host_port(c) for c in configs) if hp}
    await asyncio.gather(*(resolve_ip(h) for h in hosts))

    keep = []
    for c in configs:
        hp = get_host_port(c)
        if not hp:
            why["без адреса"] += 1
            continue
        if not sane_config(c):
            why["битый"] += 1
            continue
        ip = _dns_cache.get(hp[0])
        if ip is None:
            if BLOCK_DROP_UNRESOLVED:
                why["DNS"] += 1
                continue
        else:
            if BLOCK_DROP_NON_GLOBAL and _non_global_ip(ip):
                why["локальный IP"] += 1
                continue
            reason = block_reason(ip)
            if reason == "cdn":
                why["CDN"] += 1
                continue
            if reason == "rkn":
                why["РКН"] += 1
                continue
        keep.append(c)

    BLOCK_STATS.update(why)
    return keep, why


def entry_ip_in_wl(config):
    hp = get_host_port(config)
    if not hp:
        return False
    return ip_in_wl(_dns_cache.get(hp[0]) or hp[0])


def entry_strict_wl(config):
    """Строго белый вход: ВСЕ IPv4 домена есть в белых списках (телефон может подключиться к любому)."""
    hp = get_host_port(config)
    if not hp:
        return False
    ips = _dns_all.get(hp[0]) or [_dns_cache.get(hp[0]) or hp[0]]
    return all(ip_in_wl(ip) for ip in ips)


def domain_in_whitelist(domain):
    if WL_SNI_SET:
        parts = domain.split(".")
        for i in range(len(parts)):
            if ".".join(parts[i:]) in WL_SNI_SET:
                return True
    for d in WL_DOMAINS:
        if d.endswith(".*"):
            base = re.escape(d[:-2])
            if re.search(rf"(^|\.){base}\.[a-z0-9-]+$", domain):
                return True
        elif domain == d or domain.endswith("." + d):
            return True
    return False


def is_whitelist_config(line):
    if not WHITELIST_ONLY:
        return True
    if WL_TRUST_NAME and WL_NAME_REGEX.search(config_name(line)):
        return True
    return any(domain_in_whitelist(d) for d in config_domains(line))


def dpi_domain(line):
    """Домен, который реально видит оператор (ТСПУ): SNI у tls/reality, Host/адрес у конфигов без TLS."""
    if _security_of(line) in ("tls", "reality"):
        return get_sni(line)
    if line.startswith("vmess://"):
        try:
            obj = json.loads(b64decode_safe(line[len("vmess://"):]))
            return (obj.get("host") or obj.get("add") or "").split(",")[0].strip().lower()
        except Exception:
            return ""
    try:
        parsed = urlparse(line)
        value = query_params(parsed).get("host") or parsed.hostname or ""
        return unquote(value).split(",")[0].strip().lower()
    except Exception:
        return ""


def wl_tier(config):
    if not WHITELIST_ONLY:
        return 3
    if WL_STRICT_SNI:
        dom = domain_in_whitelist(dpi_domain(config))
    else:
        dom = any(domain_in_whitelist(d) for d in config_domains(config))
    name = bool(WL_TRUST_NAME and WL_NAME_REGEX.search(config_name(config)))
    ru = entry_cc(config) == "RU"
    ip_wl = entry_ip_in_wl(config)
    if ip_wl and dom:
        return 4
    if ip_wl:
        return 3
    if ru and (dom or entry_asn_ok(config) or is_cascade(config)):
        return 2 if WL_REQUIRE_IP else 3     # РФ-IP вне списков БС на LTE не откроется
    if ru:
        return WL_RU_ENTRY_TIER      # вход на российском IP — общий признак рабочих на LTE
    if dom:
        return 2
    if name:
        return 1
    return 0


# ============================================================
# ИСТОРИЯ СТАБИЛЬНОСТИ (state.json)
# ============================================================

def state_key(config):
    raw = "|".join(map(str, dedupe_key(config)))
    return hashlib.md5(raw.encode("utf-8", errors="ignore")).hexdigest()[:12]


def load_state():
    if not STABILITY_ENABLED:
        return
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            STATE.update({k: v for k, v in data.items() if isinstance(v, list)})
            print(f"[i] История стабильности загружена: {len(STATE)} серверов")
    except Exception:
        print("[i] История стабильности не найдена — все конфиги считаются новыми")


def is_stable(config):
    if not STABILITY_ENABLED:
        return True
    prev = STATE.get(state_key(config), [])[-(STABILITY_RUNS - 1):] if STABILITY_RUNS > 1 else []
    runs = prev + [1]
    need = min(STABILITY_MIN, len(runs))
    return sum(runs) >= need


def save_state():
    if not STABILITY_ENABLED or not RESULTS:
        return
    by_key = {}
    for c, ok in RESULTS.items():
        k = state_key(c)
        by_key[k] = by_key.get(k, False) or ok
    new = {k: (STATE.get(k, []) + [1 if ok else 0])[-STABILITY_RUNS:] for k, ok in by_key.items()}
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(new, separators=(",", ":")), encoding="utf-8")
        print(f"[✓] История стабильности сохранена: {len(new)} серверов -> {STATE_FILE}")
    except Exception as e:
        print(f"[!] Не удалось сохранить историю: {e}")


def eff_tier(config):
    t = wl_tier(config)
    if GRPC_PENALTY and config_network(config) == "grpc":
        t -= GRPC_PENALTY
    if not is_stable(config):
        t -= 1
    return max(t, 0)


# ============================================================
# ПОСТРОЕНИЕ XRAY-КОНФИГА ИЗ URI
# ============================================================

def build_stream_settings(params, default_host):
    network = (first(params, "type", "network", "net") or "tcp").lower()
    security = (first(params, "security") or "none").lower()
    stream = {"network": network}
    host_param = first(params, "host")
    path = unquote(first(params, "path") or "/")

    if network == "ws":
        stream["wsSettings"] = {"path": path, "headers": {"Host": host_param or default_host}}
    elif network == "grpc":
        stream["grpcSettings"] = {
            "serviceName": unquote(first(params, "servicename", "path") or "").strip("/"),
            "multiMode": (first(params, "mode") or "").lower() == "multi",
        }
        if first(params, "authority"):
            stream["grpcSettings"]["authority"] = unquote(first(params, "authority"))
    elif network == "httpupgrade":
        stream["httpupgradeSettings"] = {"path": path, "host": host_param or default_host}
    elif network in ("xhttp", "splithttp"):
        stream["network"] = "xhttp"
        xs = {"path": path, "host": host_param or default_host, "mode": first(params, "mode") or "auto"}
        extra = first(params, "extra")
        if extra:
            try:
                extra_obj = json.loads(unquote(extra))
                if isinstance(extra_obj, dict):
                    xs["extra"] = extra_obj
            except Exception:
                pass
        stream["xhttpSettings"] = xs
    elif network in ("http", "h2"):
        stream["network"] = "h2"
        stream["httpSettings"] = {"path": path, "host": [host_param or default_host]}
    elif network == "tcp" and (first(params, "headertype") or "").lower() == "http":
        stream["tcpSettings"] = {"header": {"type": "http", "request": {
            "path": [path], "headers": {"Host": [h.strip() for h in (host_param or default_host).split(",")]},
        }}}

    alpn = first(params, "alpn")
    alpn_list = [a for a in unquote(alpn).split(",") if a] if alpn else None

    if security == "reality":
        stream["security"] = "reality"
        stream["realitySettings"] = {
            "serverName": first(params, "sni", "servername") or default_host,
            "fingerprint": first(params, "fp", "fingerprint") or "chrome",
            "publicKey": first(params, "pbk", "publickey"),
            "shortId": first(params, "sid", "shortid") or "",
            "spiderX": unquote(first(params, "spx") or ""),
        }
    elif security == "tls":
        stream["security"] = "tls"
        tls = {
            "serverName": first(params, "sni", "servername") or host_param or default_host,
            "allowInsecure": (not STRICT_TLS_VERIFY) or
                             (first(params, "allowinsecure", "insecure") or "0").lower() in ("1", "true"),
            "fingerprint": first(params, "fp", "fingerprint") or "chrome",
        }
        if alpn_list:
            tls["alpn"] = alpn_list
        stream["tlsSettings"] = tls
    else:
        stream["security"] = "none"

    return stream


_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_PBK_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")
_SID_RE = re.compile(r"^(?:[0-9a-fA-F]{2}){0,8}$")


def vless_params_ok(uuid, params):
    """False = конфиг заведомо не заработает (битый UUID/reality/flow) — тратить на него xray незачем."""
    if not _UUID_RE.match(uuid or ""):
        return False
    network = (first(params, "type", "network") or "tcp").lower()
    security = (first(params, "security") or "none").lower()
    flow = (first(params, "flow") or "").lower()
    if security == "reality":
        pbk = (first(params, "pbk", "publickey") or "").rstrip("=")
        if not _PBK_RE.match(pbk):
            return False
        if not _SID_RE.match(first(params, "sid", "shortid") or ""):
            return False
        if not (first(params, "sni", "servername") or "").strip():
            return False
    if flow and network in ("ws", "grpc", "httpupgrade", "h2", "http"):
        return False                       # vision работает только поверх tcp — иначе «соединение закрыто»
    if flow and security not in ("tls", "reality"):
        return False
    return True


def config_network(line):
    try:
        return (first(query_params(urlparse(line)), "type", "network") or "tcp").lower()
    except Exception:
        return ""


def parse_vless(line):
    try:
        parsed = urlparse(line)
        uuid, host, port = parsed.username, parsed.hostname, parsed.port
        if not (uuid and host and port):
            return None
        params = query_params(parsed)
        if VALIDATE_PARAMS and not vless_params_ok(uuid, params):
            return None
        return {
            "protocol": "vless",
            "settings": {
                "vnext": [{
                    "address": host,
                    "port": port,
                    "users": [{
                        "id": uuid,
                        "encryption": first(params, "encryption") or "none",
                        "flow": first(params, "flow") or "",
                    }],
                }]
            },
            "streamSettings": build_stream_settings(params, host),
        }
    except Exception:
        return None


def parse_trojan(line):
    try:
        parsed = urlparse(line)
        password, host, port = parsed.username, parsed.hostname, parsed.port
        if not (password and host and port):
            return None
        params = query_params(parsed)
        if "security" not in params:
            params["security"] = "tls"   # trojan по умолчанию идёт поверх TLS
        return {
            "protocol": "trojan",
            "settings": {"servers": [{"address": host, "port": port, "password": unquote(password)}]},
            "streamSettings": build_stream_settings(params, host),
        }
    except Exception:
        return None


def parse_ss(line):
    try:
        body = line[len("ss://"):]
        userinfo_part, _, rest = body.partition("@")
        if not rest:
            return None
        hostport_part = rest.split("#", 1)[0].split("?", 1)[0].rstrip("/")
        host, _, port_s = hostport_part.rpartition(":")
        port = int(port_s) if port_s.isdigit() else None
        if not (host and port):
            return None

        decoded = b64decode_safe(unquote(userinfo_part))
        creds = decoded if (decoded and ":" in decoded) else unquote(userinfo_part)
        if ":" not in creds:
            return None
        method, password = creds.split(":", 1)

        return {
            "protocol": "shadowsocks",
            "settings": {"servers": [{"address": host.strip("[]"), "port": port, "method": method, "password": password}]},
        }
    except Exception:
        return None


def parse_vmess(line):
    try:
        data = b64decode_safe(line[len("vmess://"):])
        if not data:
            return None
        obj = json.loads(data)
        host, port, uuid = obj.get("add"), int(obj.get("port")), obj.get("id")
        if not (host and port and uuid):
            return None

        network = str(obj.get("net", "tcp")).lower()
        stream = {"network": network}

        if network == "ws":
            stream["wsSettings"] = {"path": obj.get("path", "/"), "headers": {"Host": obj.get("host", "") or host}}
        elif network == "grpc":
            stream["grpcSettings"] = {"serviceName": obj.get("path", "")}

        if str(obj.get("tls", "")).lower() == "tls":
            stream["security"] = "tls"
            stream["tlsSettings"] = {
                "serverName": obj.get("sni") or obj.get("host") or host,
                "allowInsecure": (not STRICT_TLS_VERIFY) or
                                 str(obj.get("allowInsecure", obj.get("insecure", "0"))).lower() in ("1", "true"),
            }
        else:
            stream["security"] = "none"

        return {
            "protocol": "vmess",
            "settings": {
                "vnext": [{
                    "address": host,
                    "port": port,
                    "users": [{
                        "id": uuid,
                        "alterId": int(obj.get("aid", 0) or 0),
                        "security": obj.get("scy", "auto"),
                    }],
                }]
            },
            "streamSettings": stream,
        }
    except Exception:
        return None


def build_outbound(line):
    if line.startswith("vless://"):
        return parse_vless(line)
    if line.startswith("vmess://"):
        return parse_vmess(line)
    if line.startswith("trojan://"):
        return parse_trojan(line)
    if line.startswith("ss://"):
        return parse_ss(line)
    return None


# ============================================================
# ЭТАП 1: TCP + TLS с раннера (дёшево)
# ============================================================

_UDP_NET_RE = re.compile(r"(type|net)=(kcp|mkcp|quic)", re.IGNORECASE)


async def tcp_check(host, port, timeout):
    try:
        start = time.monotonic()
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
        latency_ms = (time.monotonic() - start) * 1000
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        return latency_ms
    except Exception:
        return None


def _security_of(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        try:
            obj = json.loads(data)
            return "tls" if str(obj.get("tls", "")).lower() == "tls" else "none"
        except Exception:
            return "none"
    try:
        params = query_params(urlparse(line))
    except Exception:
        return "none"
    sec = (first(params, "security") or "").lower()
    if sec in ("tls", "reality"):
        return sec
    if line.startswith("trojan://") and not first(params, "security"):
        return "tls"
    return "none"


def _network_of(line):
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        try:
            return str(json.loads(data).get("net", "tcp")).lower()
        except Exception:
            return "tcp"
    try:
        params = query_params(urlparse(line))
    except Exception:
        return "tcp"
    return (first(params, "type", "network", "net") or "tcp").lower()


async def tls_probe(host, port, sni):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        ctx.set_alpn_protocols(["h2", "http/1.1"])
    except Exception:
        pass
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port, ssl=ctx, server_hostname=sni or None,
                                    ssl_handshake_timeout=TLS_PROBE_TIMEOUT),
            timeout=TLS_PROBE_TIMEOUT + 1.0,
        )
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        return True
    except Exception:
        return False


# Одна проверка на IP:порт (и на IP:порт:SNI для TLS), даже если на нём висят десятки конфигов
# из разных источников — раньше каждый конфиг долбил один и тот же сервер заново.
_tcp_tasks = {}
_tls_tasks = {}


async def _tcp_median(ip, port):
    lats = []
    fails = 0
    for i in range(TCP_PROBE_COUNT):
        lat = await tcp_check(ip, port, TCP_PROBE_TIMEOUT)
        if lat is None:
            fails += 1
            if fails > TCP_PROBE_COUNT - TCP_PROBE_MIN_OK:
                return None
        else:
            lats.append(lat)
            if len(lats) >= TCP_PROBE_MIN_OK:
                break          # ранний выход: нужное число удачных подключений уже есть
        if i < TCP_PROBE_COUNT - 1:
            await asyncio.sleep(TCP_PROBE_PAUSE)
    if len(lats) < TCP_PROBE_MIN_OK:
        return None
    return statistics.median(lats)


async def stage1_check(line):
    """Пинг TCP (медиана) или None. Заполняет TLS_OK."""
    if _UDP_NET_RE.search(line) or _network_of(line) in ("kcp", "mkcp", "quic"):
        return None

    hp = get_host_port(line)
    if not hp:
        return None
    host, port = hp
    ip = _dns_cache.get(host) or host      # IP уже резолвили — не гоняем DNS повторно

    key = (ip, port)
    task = _tcp_tasks.get(key)
    if task is None:
        task = asyncio.ensure_future(_tcp_median(ip, port))
        _tcp_tasks[key] = task
    lat = await task
    if lat is None:
        return None

    if TLS_PROBE and _security_of(line) in ("tls", "reality"):
        sni = get_sni(line) or host
        tkey = (ip, port, sni)
        ttask = _tls_tasks.get(tkey)
        if ttask is None:
            ttask = asyncio.ensure_future(tls_probe(ip, port, sni))
            _tls_tasks[tkey] = ttask
        TLS_OK[line] = await ttask

    return lat


async def fallback_check(line):
    hp = get_host_port(line)
    if not hp:
        return None
    return await tcp_check(hp[0], hp[1], TCP_PROBE_TIMEOUT)


# ============================================================
# ЭТАП 2: РЕАЛЬНАЯ ПРОВЕРКА ЧЕРЕЗ XRAY
# ============================================================

_port_counter = itertools.count(BASE_LOCAL_PORT)
_port_pool = asyncio.Queue()


def init_port_pool(n):
    for _ in range(n):
        _port_pool.put_nowait(next(_port_counter))


async def wait_port(proc, port, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.returncode is not None:
            return False
        try:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.close()
            return True
        except OSError:
            await asyncio.sleep(0.05)
    return False


async def fetch_exit_geo(session):
    timeout = aiohttp.ClientTimeout(total=GEO_TIMEOUT)
    for url in GEO_URLS:
        try:
            async with session.get(url, ssl=False, timeout=timeout) as r:
                if r.status != 200:
                    continue
                d = await r.json(content_type=None)
                if d.get("success") is True or d.get("status") == "success":
                    cc = d.get("country_code") or d.get("countryCode")
                    if cc:
                        return cc, d.get("city"), d.get("ip") or d.get("query")
        except Exception:
            continue
    return None


async def preflight_data_probe(session):
    """Проверяет напрямую с раннера, какие URL для пробы данных доступны. Нет ни одного — проба выключается."""
    global DATA_PROBE_ON
    DATA_PROBE_ON = False
    DATA_PROBE_URLS_OK.clear()

    async def one(url):
        got = 0
        try:
            async with session.get(url, ssl=False, headers={"Range": f"bytes=0-{DATA_PROBE_BYTES - 1}"},
                                   timeout=aiohttp.ClientTimeout(total=DATA_PROBE_TIMEOUT)) as r:
                if r.status not in (200, 206):
                    return None
                async for chunk in r.content.iter_chunked(16384):
                    got += len(chunk)
                    if got >= DATA_PROBE_BYTES:
                        break
        except Exception:
            return None
        return url if got >= DATA_PROBE_BYTES * 0.9 else None

    res = await asyncio.gather(*(one(u) for u in DATA_PROBE_URLS))
    DATA_PROBE_URLS_OK.extend(u for u in res if u)
    DATA_PROBE_ON = bool(DATA_PROBE_URLS_OK)
    if DATA_PROBE_ON:
        print(f"[i] Проба данных через прокси включена (доступных URL: {len(DATA_PROBE_URLS_OK)} из {len(DATA_PROBE_URLS)})")
    else:
        print("[!] Ни один URL пробы данных не открылся с раннера — проба данных выключена на этот запуск")


async def data_probe(session):
    """Качает DATA_PROBE_BYTES через прокси. Возвращает КБ/с или None (стоп данных / слишком медленно)."""
    for url in DATA_PROBE_URLS_OK[:DATA_PROBE_TRIES]:
        got = 0
        t0 = time.monotonic()
        try:
            async with session.get(url, ssl=False, allow_redirects=True,
                                   headers={"Range": f"bytes=0-{DATA_PROBE_BYTES - 1}"},
                                   timeout=aiohttp.ClientTimeout(total=DATA_PROBE_TIMEOUT)) as resp:
                if resp.status in (200, 206):
                    async for chunk in resp.content.iter_chunked(16384):
                        got += len(chunk)
                        if got >= DATA_PROBE_BYTES:
                            break
        except Exception:
            pass
        dt = max(time.monotonic() - t0, 0.05)
        if got >= DATA_PROBE_BYTES * 0.9:
            kbps = got / 1024 / dt
            if kbps >= DATA_PROBE_MIN_KBPS:
                if DATA_PROBE_STRICT and not await _strict_probe(session):
                    return None
                return kbps
    return None


async def _strict_probe(session):
    """Пауза + HTTPS с проверкой сертификата по тому же прокси: ловит «Соединение закрыто» и «Тайм-аут» после простоя."""
    await asyncio.sleep(DATA_PROBE_IDLE)
    for url in HTTPS_PROBE_URLS:
        try:
            async with session.get(url, ssl=True, allow_redirects=False,
                                   timeout=aiohttp.ClientTimeout(total=DATA_PROBE_TIMEOUT)) as r:
                await r.read()
                if r.status == 204:
                    return True
        except Exception:
            continue
    return False


async def xray_real_check(line, startup_max, data=True):
    """Возвращает (пинг_мс | None, статус): ok / weak (204 есть, данные не пошли) / slow (xray не успел стартовать)
    / fail / skip (не разобрать)."""
    import aiohttp_socks

    outbound = build_outbound(line)
    if not outbound:
        return None, "skip"

    port = await _port_pool.get()
    proc = None
    tmp_path = None

    try:
        xray_config = {
            "log": {"loglevel": "none"},
            "inbounds": [{
                "listen": "127.0.0.1",
                "port": port,
                "protocol": "socks",
                "settings": {"udp": False},
            }],
            "outbounds": [outbound],
        }

        fd, tmp_path = tempfile.mkstemp(suffix=".json", prefix="xr_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(xray_config, f)

        proc = await asyncio.create_subprocess_exec(
            XRAY_BINARY, "run", "-c", tmp_path,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )

        if not await wait_port(proc, port, startup_max):
            # процесс жив, но порт не открылся = медленный старт; завершился = конфиг не принят xray
            return None, ("slow" if proc.returncode is None else "fail")

        # rdns=True: имена резолвятся на стороне выхода, а не локальным DNS раннера
        connector = aiohttp_socks.ProxyConnector.from_url(f"socks5://127.0.0.1:{port}", rdns=True)
        timeout = aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT)

        try:
            async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
                lats = []
                fails = 0
                for i in range(PROBE_COUNT):
                    url = TEST_URLS[i % len(TEST_URLS)]
                    t0 = time.monotonic()
                    try:
                        async with session.get(url, ssl=False, allow_redirects=False) as resp:
                            await resp.read()
                            if resp.status == 204:
                                lats.append((time.monotonic() - t0) * 1000)
                            else:
                                fails += 1
                    except Exception:
                        fails += 1
                    if len(lats) >= PROBE_STOP_AFTER_OK:
                        break
                    if not lats and fails >= PROBE_FAIL_STOP:
                        break

                if len(lats) < PROBE_MIN_OK:
                    return None, "fail"

                latency_ms = min(lats)
                if latency_ms > MAX_PING_MS:
                    return None, "fail"

                geo = None if line in EXIT_GEO else await fetch_exit_geo(session)
                if geo:
                    cc, city, exit_ip = geo
                    EXIT_GEO[line] = (cc, make_geo_name(cc, city), exit_ip)

                # проба данных: «204 есть, а качать нечего» = в клиенте будет «Тайм-аут»
                if data and DATA_PROBE_ON:
                    speed = await data_probe(session)
                    if speed is None:
                        return latency_ms, "weak"
                    SPEED[line] = speed
            return latency_ms, "ok"
        except Exception:
            return None, "fail"

    except Exception:
        return None, "fail"

    finally:
        if proc is not None and proc.returncode is None:
            try:
                proc.kill()
            except Exception:
                pass
            try:
                await asyncio.wait_for(proc.wait(), timeout=2)
            except Exception:
                pass
        if tmp_path:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        await _port_pool.put(port)


async def check_xray(line, data=True):
    """Пинг или None. Явный провал запоминается в XRAY_FAILED (нераспознанные конфиги — нет,
    «weak» — в WEAK: идут в запас)."""
    for attempt in range(CHECK_ATTEMPTS):
        latency, status = await xray_real_check(line, XRAY_STARTUP_MAX * (1 + attempt), data)
        if status == "ok":
            return latency
        if status == "skip":
            return None
        if status == "weak":
            WEAK[line] = latency
            return None
        if status == "fail":
            break
        await asyncio.sleep(0.3)
    XRAY_FAILED.add(line)
    return None


# ============================================================
# ГЕО СЕРВЕРА (фолбэк для конфигов без выходного гео)
# ============================================================

async def get_server_geo(session, host):
    try:
        ip = await resolve_ip(host) or host
        url = f"http://ip-api.com/json/{ip}?fields=status,countryCode,city&lang=ru"
        timeout = aiohttp.ClientTimeout(total=5.0)

        async with session.get(url, timeout=timeout) as response:
            if response.status != 200:
                return None, None
            data = await response.json(content_type=None)
            if data.get("status") != "success":
                return None, None
            country_code = data.get("countryCode")
            return country_code, make_geo_name(country_code, data.get("city"))
    except Exception:
        return None, None


def parse_geo_json(data):
    if not isinstance(data, dict):
        return None

    country = data.get("country")
    code = None
    if isinstance(country, dict):
        code = country.get("iso")
    elif isinstance(country, str) and len(country) == 2:
        code = country
    code = code or data.get("country_code") or data.get("countryCode")

    if not (isinstance(code, str) and len(code) == 2 and code.isalpha()):
        return None

    city = data.get("city")
    if isinstance(city, dict):
        city = city.get("name_ru") or city.get("name_en")
    alt = data.get("city_rus") or data.get("city_ru")
    if isinstance(alt, str) and alt.strip():
        city = alt
    if not isinstance(city, str):
        city = None

    return code.upper(), city


async def fallback_geo(session, host):
    ip = await resolve_ip(host)
    if not ip:
        return None

    timeout = aiohttp.ClientTimeout(total=GEO_FALLBACK_TIMEOUT)

    for group, services in (("RU", GEO_FALLBACK_RU), ("WEST", GEO_FALLBACK_WEST)):
        for name, template in services:
            try:
                async with session.get(template.format(ip=ip), timeout=timeout) as response:
                    if response.status != 200:
                        continue
                    data = await response.json(content_type=None)
            except Exception:
                continue

            parsed = parse_geo_json(data)
            if parsed:
                code, city = parsed
                return code, make_geo_name(code, city), f"{group}:{name}"

    return None


# ============================================================
# СТРАНА РАННЕРА
# ============================================================

async def print_runner_geo(session):
    timeout = aiohttp.ClientTimeout(total=8.0)
    info = None
    for url in ("http://ip-api.com/json/?fields=status,countryCode,city,query",
                "https://ipwho.is/"):
        try:
            async with session.get(url, timeout=timeout) as r:
                if r.status != 200:
                    continue
                d = await r.json(content_type=None)
                cc = d.get("countryCode") or d.get("country_code")
                if cc:
                    info = (cc.upper(), d.get("city") or "", d.get("query") or d.get("ip") or "")
                    break
        except Exception:
            continue

    if not info:
        print("[i] Не удалось определить страну раннера")
        return

    cc, city, ip = info
    print(f"[i] Проверка идёт с раннера: {get_country_flag(cc)} {get_country_name(cc)} {city} ({ip})")
    if cc != "RU":
        print("[!] Раннер НЕ в РФ — проверка не отражает доступность из РФ")


# ============================================================
# FETCH
# ============================================================

async def fetch(session, url, timeout_s=None):
    try:
        timeout = aiohttp.ClientTimeout(total=timeout_s or FETCH_TIMEOUT)
        async with session.get(url, timeout=timeout, allow_redirects=True) as response:
            response.raise_for_status()
            return await response.text(errors="ignore")
    except Exception as e:
        print(f"[!] Ошибка источника: {url}\n    {e}")
        return None


# ============================================================
# ЭТАП 1 ПО ИСТОЧНИКУ: сбор, кандидаты в БС, TCP/TLS
# Возвращает [(config, tcp_пинг)] — всё, что живо на уровне сети
# ============================================================

async def process_source(session, url, idx, semaphore, raw=None):
    if raw is None:
        raw = await fetch(session, url)
    if not raw:
        return []

    configs = [c for c in extract_lines(raw) if not is_blocked(c)]
    if ONLY_XRAY_PROTOCOLS:
        configs = [c for c in configs if c.startswith(XRAY_SUPPORTED)]
    total_found = len(configs)

    if SHOW_SNI_STATS and configs:
        print(f"\n[i] SNI источника: {url}")
        print_sni_stats(configs)

    # дубли между источниками убираем СРАЗУ — дальше (DNS, гео, TCP) работаем только с новым
    fresh = []
    for c in configs:
        if dedupe_key(c) in _seen_keys:
            continue
        k = exact_line_key(c)
        if k in _seen_lines:
            continue
        _seen_lines.add(k)
        fresh.append(c)
    configs = fresh
    new_found = len(configs)

    # фильтр блокировок: РКН / CDN / локальные IP / мёртвые домены
    configs, dropped = await drop_blocked(configs)

    by_domain, by_ru_ip = [], []
    if WHITELIST_ONLY:
        by_domain = [c for c in configs if is_whitelist_config(c)]
        passed = set(by_domain)
        rest = [c for c in configs if c not in passed]

        geo_src = configs if WL_ACCEPT_RU_IP else by_domain
        hosts = {hp[0] for hp in (get_host_port(c) for c in geo_src) if hp}
        await ensure_ip_cc(session, hosts)

        if WL_ACCEPT_RU_IP:
            by_ru_ip = [c for c in rest if entry_cc(c) == "RU" or entry_ip_in_wl(c)]
        configs = by_domain + by_ru_ip
        if WL_REQUIRE_IP and WL_RANGES[4][0]:
            before_ip = len(configs)
            configs = [c for c in configs if entry_strict_wl(c)]
            dropped["IP не в БС"] = before_ip - len(configs)
            BLOCK_STATS["IP не в БС"] += before_ip - len(configs)
            if not dropped["IP не в БС"]:
                del dropped["IP не в БС"]

    async def worker(config):
        try:
            async with semaphore:
                if config.startswith(XRAY_SUPPORTED):
                    lat = await stage1_check(config)
                else:
                    lat = await fallback_check(config)
            if lat is None:
                return None
            return (config, lat)
        except Exception:
            return None

    results = await asyncio.gather(*(worker(c) for c in configs))
    alive = [r for r in results if r]
    for c, _ in alive:
        SRC_OF[c] = idx

    drop_txt = (", отсеяно: " + ", ".join(f"{k} {v}" for k, v in dropped.most_common())) if dropped else ""
    print(f"[i] #{idx} {url}\n"
          f"    найдено {total_found}, новых {new_found}{drop_txt}\n"
          f"    кандидатов БС {len(configs)} "
          f"(SNI/имя {len(by_domain)}, IP РФ/БС {len(by_ru_ip)}), живых по TCP {len(alive)}")
    return alive


# ============================================================
# ДУБЛИ ПО IP:ПОРТ (на один IP:порт — не больше MAX_PER_ENDPOINT лучших)
# ============================================================

def endpoint_key(config):
    hp = get_host_port(config)
    if not hp:
        return None
    return (_dns_cache.get(hp[0]) or hp[0], hp[1])


async def dedupe_by_ip(items, taken=None, used=None):
    """taken — IP:порт, которые закрыты полностью (закреплённые);
    used — Counter уже занятых мест на IP:порт (из других списков)."""
    blocked = set(taken or ())
    cnt = Counter(used or {})

    hosts = {get_host_port(c)[0] for c, _ in items if get_host_port(c)}
    await asyncio.gather(*(resolve_ip(h) for h in hosts))

    result = []
    for config, latency in items:
        key = endpoint_key(config)
        if key is not None:
            if key in blocked or cnt[key] >= MAX_PER_ENDPOINT:
                continue
            cnt[key] += 1
        result.append((config, latency))
    return result


# ============================================================
# ЭТАП 2: xray по лучшим кандидатам (с ранней остановкой)
# ============================================================

def rank_key(entry):
    config, latency = entry
    return (-eff_tier(config), not entry_wl_confirmed(config), latency)


def stage2_order(entry):
    config, tcp_lat = entry
    # лучше tier, затем те, у кого TLS прошёл, затем быстрее TCP
    return (-wl_tier(config), not entry_wl_confirmed(config), not TLS_OK.get(config, True), tcp_lat)


def limit_variants(entries):
    """Не больше VARIANTS_PER_SERVER вариантов одного IP:порт."""
    cnt = Counter()
    out = []
    for c, lat in entries:
        hp = get_host_port(c)
        key = (_dns_cache.get(hp[0]) or hp[0], hp[1]) if hp else c
        if cnt[key] >= VARIANTS_PER_SERVER:
            continue
        cnt[key] += 1
        out.append((c, lat))
    return out


async def xray_stage(cands):
    sem = asyncio.Semaphore(XRAY_CONCURRENCY)
    stop = asyncio.Event()
    verified = []
    done = 0
    t0 = time.monotonic()
    timed_out = False

    async def worker(config):
        nonlocal done, timed_out
        if stop.is_set():
            return
        async with sem:
            if stop.is_set():
                return
            if time.monotonic() - t0 > XRAY_STAGE_MAX_SEC:
                timed_out = True
                stop.set()
                return
            lat = await check_xray(config)
        done += 1
        RESULTS[config] = lat is not None
        if lat is None:
            return
        verified.append((config, lat))
        mark = "🔥" if lat <= GOOD_PING_MS else "👍"
        ex = EXIT_GEO.get(config)
        spd = SPEED.get(config)
        print(f"    [✓] {mark} #{SRC_OF.get(config, '?')} {lat:.0f} мс tier {wl_tier(config)}"
              f"{f', {spd:.0f} КБ/с' if spd else ''}"
              f"{', выход ' + ex[2] + ' ' + ex[1] if ex else ''}  (проверено {done}/{len(cands)})")
        if len(verified) >= XRAY_STOP_VERIFIED:
            stop.set()

    await asyncio.gather(*(worker(c) for c, _ in cands))
    note = ""
    if timed_out:
        note = f" (остановка по времени {XRAY_STAGE_MAX_SEC} с)"
    elif stop.is_set():
        note = " (ранняя остановка)"
    weak_txt = f", без данных (в запас) {len(WEAK)}" if WEAK else ""
    print(f"[i] xray: проверено {done} из {len(cands)}, рабочих {len(verified)}{weak_txt}, "
          f"за {time.monotonic() - t0:.0f} с{note}")
    return verified


# ============================================================
# ЭТАП 3: повторная проверка победителей
# Возвращает (подтверждённые, «мигающие»). Мигающие один раз реально прошли xray,
# поэтому они идут в запас для добора, а не выбрасываются.
# ============================================================

async def recheck_stage(verified):
    sem = asyncio.Semaphore(XRAY_CONCURRENCY)
    confirmed = []
    flaky = []
    t0 = time.monotonic()

    async def worker(config, lat1):
        async with sem:
            if time.monotonic() - t0 > RECHECK_MAX_SEC:
                flaky.append((config, lat1))     # не успели перепроверить — в запас, без приговора
                return
            lat2 = await check_xray(config)
            if lat2 is None:                     # один случайный сбой прощаем
                await asyncio.sleep(2.0)
                lat2 = await check_xray(config)
        if lat2 is None:
            RESULTS[config] = False              # два провала подряд: в подписку не берём
            return
        confirmed.append((config, min(lat1, lat2)))

    await asyncio.gather(*(worker(c, l) for c, l in verified))
    print(f"[i] Повторная проверка: подтвердились {len(confirmed)} из {len(verified)} "
          f"(не успели перепроверить, в запас: {len(flaky)}), за {time.monotonic() - t0:.0f} с")
    return confirmed, flaky


# ============================================================
# ОТБОР: строгая БС-часть + лимит по источнику + цель MIN..MAX
# ============================================================

def select_final(verified, fill_pool):
    min_tier = STRICT_MIN_TIER if STRICT_WL else 1
    ranked = sorted(verified, key=rank_key)

    if WL_REQUIRE_IP:
        # пропуск один: белый IP. SNI из БС, gRPC и нестабильность влияют только на порядок
        core = [e for e in ranked if entry_strict_wl(e[0])]
        pool = core
    else:
        core = [e for e in ranked if eff_tier(e[0]) >= min_tier]
        rest = [e for e in ranked if eff_tier(e[0]) < min_tier]
        pool = core + rest[:max(0, MIN_TOTAL - len(core))]

    cnt = Counter()
    picked, skipped = [], []
    for e in pool:
        s = SRC_OF.get(e[0], -1)
        if MAX_PER_SOURCE and cnt[s] >= MAX_PER_SOURCE:
            skipped.append(e)
            continue
        cnt[s] += 1
        picked.append(e)

    selected = picked[:MAX_TOTAL]
    if len(selected) < MAX_TOTAL:
        selected += skipped[:MAX_TOTAL - len(selected)]   # лимит по источнику не должен урезать список

    filled = 0
    if ALLOW_UNVERIFIED_FILL and len(selected) < MIN_TOTAL and fill_pool:
        have = {e[0] for e in selected}
        extra = [e for e in sorted(fill_pool, key=rank_key)
                 if e[0] not in have and (entry_strict_wl(e[0]) if WL_REQUIRE_IP
                                         else eff_tier(e[0]) >= FILL_MIN_TIER)]
        add = extra[:MIN_TOTAL - len(selected)]
        selected += add
        filled = len(add)

    tiers = Counter(eff_tier(e[0]) for e in selected)
    print(f"\n[i] Отбор: проверенных {len(verified)} (прошли фильтр БС: {len(core)}), "
          f"в итог {len(selected)}, добрано из запаса: {filled}")
    print("    по уровням: " + ", ".join(f"tier {t}: {n}" for t, n in sorted(tiers.items(), reverse=True)))
    if len(selected) < MIN_TOTAL:
        print(f"    [!] Рабочих БС-конфигов всего {len(selected)} — меньше желаемых {MIN_TOTAL}")
    return selected, {e[0] for e in selected[len(selected) - filled:]} if filled else set()


# ============================================================
# ОПРЕДЕЛЕНИЕ РЕЖИМА
# ============================================================

def detect_xray():
    if USE_XRAY is False:
        return False
    if shutil.which(XRAY_BINARY) is None and not os.path.isfile(XRAY_BINARY):
        print(f"[!] xray ('{XRAY_BINARY}') не найден — работаю без него (TCP+TLS)")
        return False
    try:
        import aiohttp_socks  # noqa: F401
    except ImportError:
        print("[!] нет библиотеки aiohttp_socks (pip install aiohttp_socks) — работаю без xray")
        return False
    return True


# ============================================================
# MAIN
# ============================================================

async def main():
    global XRAY_ON
    T0 = time.monotonic()
    # DNS идёт через пул потоков; по умолчанию их ~12, на тысячах доменов это было узким местом
    asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(max_workers=DNS_THREADS))
    load_state()

    XRAY_ON = detect_xray()
    if XRAY_ON:
        init_port_pool(XRAY_CONCURRENCY * 2 + 4)
        print("[i] Режим: фильтр блокировок -> TCP+TLS (этап 1) -> xray + проба данных (этап 2) -> повторная проверка (этап 3)")
    else:
        print("[i] Режим: фильтр блокировок -> только TCP+TLS с раннера (без xray)")

    semaphore = asyncio.Semaphore(TCP_MODE_CONCURRENCY)

    if ny_active():
        print(f"[i] Новогодняя тема названий включена (до {NY_UNTIL}, потом выключится сама)")

    pinned = [c.strip() for c in PINNED_CONFIGS if c.strip() and not is_blocked(c)]
    _seen_keys.update(dedupe_key(c) for c in pinned if c.startswith(PROTOCOLS))

    print("[i] Сбор конфигов...")

    # убираем пробелы по краям и повторы ссылок (в списке есть дубль и ссылка с пробелом на конце)
    source_urls = list(dict.fromkeys(u.strip() for u in SOURCES if u.strip()))

    async with aiohttp.ClientSession() as session:
        # страна раннера и оба набора списков (БС + блокировки) грузятся одновременно
        await asyncio.gather(
            print_runner_geo(session) if RUNNER_GEO_CHECK else _zero(),
            load_wl_lists(session),
            load_block_lists(session),
            preflight_data_probe(session) if (XRAY_ON and DATA_PROBE) else _zero(),
        )

        if WL_REQUIRE_IP and WL_LISTS_ENABLED and not WL_RANGES[4][0]:
            print("[x] Белые IP-списки не загрузились (ни из сети, ни из кэша). "
                  "Не перезаписываю прошлую подписку — запусти позже.")
            return

        t_src = time.monotonic()
        tasks = [process_source(session, url, i, semaphore) for i, url in enumerate(source_urls, 1)]
        # вчерашние рабочие перепроверяются наравне со всеми — помогает держать 30+
        if OUTPUT_FILE.is_file():
            prev = OUTPUT_FILE.read_text(encoding="utf-8", errors="ignore")
            if prev.strip():
                tasks.insert(0, process_source(session, "прошлая подписка", 0, semaphore, raw=prev))
        results = await asyncio.gather(*tasks, return_exceptions=True)

        alive = []
        for index, result in enumerate(results, 1):
            if isinstance(result, list):
                alive.extend(result)
            else:
                print(f"[!] Источник #{index} завершился с ошибкой: {result}")

        print(f"\n[i] Живых по TCP всего: {len(alive)} (сбор и сетевая проверка: {time.monotonic() - t_src:.0f} с)")
        wl_hit_report(alive)
        if BLOCK_STATS:
            print("[i] Отсеяно фильтром блокировок: "
                  + ", ".join(f"{k} {v}" for k, v in BLOCK_STATS.most_common()))
        if not alive:
            print("[x] Рабочих конфигов нет.")
            return

        # IP:порт закреплённых — под них места в итоге не выделяем
        taken = set()
        for c in pinned:
            if not c.startswith(PROTOCOLS):
                continue
            hp = get_host_port(c)
            if hp:
                ip = await resolve_ip(hp[0])
                taken.add((ip or hp[0], hp[1]))

        # «лёгкие» рабочие: TCP ок и (для tls/reality) TLS-рукопожатие ок
        lite = [e for e in alive if TLS_OK.get(e[0], True)]

        flaky = []
        if XRAY_ON:
            cands = limit_variants(sorted(alive, key=stage2_order))[:XRAY_MAX_CANDIDATES]
            print(f"[i] В xray отправлено кандидатов: {len(cands)}\n")
            verified = await xray_stage(cands)
            if VERIFY_TWICE and verified:
                # сначала дубли IP:порт, потом перепроверяем только лучших — остальным повтор не нужен
                verified.sort(key=rank_key)
                verified = await dedupe_by_ip(verified, taken)
                head, reserve = verified[:RECHECK_TOP], verified[RECHECK_TOP:]
                verified, flaky = await recheck_stage(head)
                flaky = flaky + reserve
            if WEAK and FILL_WEAK:
                known = {f[0] for f in flaky} | {v[0] for v in verified}
                flaky = flaky + [(c, l) for c, l in WEAK.items() if c not in known]
            seen_ids = {v[0] for v in verified} | {f[0] for f in flaky} | set(RESULTS)
            unchecked = [e for e in lite if e[0] not in XRAY_FAILED and e[0] not in seen_ids and e[0] not in WEAK]
            fill_pool = list(flaky) + (unchecked if FILL_UNVERIFIED else [])
            if WEAK or unchecked:
                print(f"[i] Не взято в подписку: без данных {len(WEAK)}, не проверено xray {len(unchecked)}"
                      f" (FILL_WEAK={FILL_WEAK}, FILL_UNVERIFIED={FILL_UNVERIFIED})")
            for c, _ in lite:
                RESULTS.setdefault(c, False)
        else:
            verified = lite
            fill_pool = []
            for c, _ in lite:
                RESULTS[c] = True

        verified.sort(key=rank_key)
        before = len(verified)
        verified = await dedupe_by_ip(verified, taken)
        used = Counter(k for k in (endpoint_key(c) for c, _ in verified) if k is not None)
        fill_pool = await dedupe_by_ip(sorted(fill_pool, key=rank_key), taken, used)
        print(f"[i] Убрал лишние дубли IP:порт (макс. {MAX_PER_ENDPOINT} на адрес): "
              f"{before - len(verified)} (проверенных осталось {len(verified)}, в запасе {len(fill_pool)})")

        if not verified and not fill_pool:
            print("[x] Рабочих конфигов нет.")
            return

        selected, fill_ids = select_final(verified, fill_pool)

        print("\n[i] Определяем страну и город...")

        geo_cache = {}
        fallback_cache = {}
        geo_sem = asyncio.Semaphore(4)     # ip-api без ключа режет частые запросы — не больше 4 одновременно

        async def name_geo(config):
            country_code, geo_name, source = None, None, "выход через прокси"

            info = EXIT_GEO.get(config)
            if info:
                country_code, geo_name, _ = info
                return country_code, geo_name, source

            async with geo_sem:
                hp = get_host_port(config)
                host = hp[0] if hp else None

                if host:
                    if host not in geo_cache:
                        geo_cache[host] = await get_server_geo(session, host)
                    country_code, geo_name = geo_cache[host]
                    source = "ip-api.com"

                if host and not geo_name:
                    if host not in fallback_cache:
                        fallback_cache[host] = await fallback_geo(session, host)
                    result = fallback_cache[host]
                    if result:
                        country_code, geo_name, source = result

            if not geo_name:
                flag_code = flag_code_from_name(config)
                if flag_code:
                    country_code = flag_code
                    geo_name = make_geo_name(flag_code, None)
                    source = "флаг из названия"
            return country_code, geo_name, source

        geo_results = await asyncio.gather(*(name_geo(c) for c, _ in selected))

        geo_entries = []
        for index, ((config, latency), (country_code, geo_name, source)) in enumerate(zip(selected, geo_results), 1):
            geo_entries.append((config, latency, country_code, geo_name))

            tag = f" {cascade_suffix(config)}" if is_cascade(config) else ""
            unv = " [из запаса]" if config in fill_ids else ""
            print(f"    [{index}/{len(selected)}] tier {eff_tier(config)} | "
                  f"{geo_name or '🌐 Неизвестно (имя не менял)'}{tag}{unv}"
                  f"  <- {source if geo_name else 'нигде не определилась'}")

    if WHITELIST_ONLY and WL_ONLY_RU_SERVERS and XRAY_ON:
        before = len(geo_entries)
        geo_entries = [e for e in geo_entries if e[2] == "RU"]
        print(f"[i] Только выход в РФ: {len(geo_entries)} из {before}")

    # группировка по странам (внутри — по пингу)
    geo_entries.sort(key=lambda e: (e[2] or "ZZ", e[1]))

    print("\n[i] Распределение по странам:")
    by_cc = Counter((e[2] or "??") for e in geo_entries)
    for cc, n in by_cc.most_common():
        flag = get_country_flag(cc) if cc != "??" else "🌐"
        print(f"    {flag} {get_country_name(cc) if cc != '??' else 'Неизвестно':<24} {n:>3}")

    renamed = []
    cascade_count = 0
    for i, (config, latency, country_code, geo_name) in enumerate(geo_entries):
        name = geo_name
        if name and is_cascade(config):
            name = f"{name} {cascade_suffix(config)}"
            cascade_count += 1
        name = style_name(name, i)          # новогоднее оформление (только в период NY_FROM..NY_UNTIL)
        renamed.append(rename_config(config, name) if name else config)

    if pinned:
        print(f"\n[i] Добавляю закреплённых конфигов: {len(pinned)} (без проверки)")

    final_list = [style_pinned(c) for c in pinned] + renamed
    before_final = len(final_list)
    final_list = [line for line in final_list if not is_blocked(line)]
    if len(final_list) != before_final:
        print(f"[i] В последний момент убрано по чёрному списку: {before_final - len(final_list)}")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text("\n".join(final_list) + "\n", encoding="utf-8")

    save_state()

    print()
    print("[✓] Готово!")
    print(f"[✓] Сохранено: {len(final_list)} (закреплённых: {len(pinned)}, каскадов: {cascade_count})")
    print(f"[✓] Файл: {OUTPUT_FILE}")
    print(f"[✓] Общее время: {time.monotonic() - T0:.0f} с")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[!] Остановлено.")
