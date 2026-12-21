#!/usr/bin/env python3
# PizdukVPN «МИКС» ❄️ — сбор, проверка и публикация подписки (output/sub.txt)

import asyncio
import aiohttp
import aiohttp_socks
import base64
import datetime
import hashlib
import html as html_lib
import ipaddress
import json
import re
import shutil
import socket
import statistics
import sys
import tempfile
import os
import itertools
import time

from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote, quote


# ============================================================
# ИСТОЧНИКИ — НЕ МЕНЯТЬ (только добавлять)
# ============================================================

SOURCES = [
    # старые конфиги проверенные тут
    "https://raw.githubusercontent.com/PizdukMod/PizdukVPN/refs/heads/main/Mixer",
    # РКП
    "https://hub.mos.ru/rkp/sub-roskompozor/raw/main/bl",
    "https://hub.mos.ru/rkp/sub-roskompozor/raw/main/wl",
    "https://hub.mos.ru/kfwl/auto/raw/main/fullbl",
    "https://hub.mos.ru/kfwl/auto/-/raw/main/wl",
    "https://hub.mos.ru/kfwl/sub/raw/main/sub.txt",
    "https://raw.githubusercontent.com/Buffetbarko/Universal-Proxy-Config-Parser-/main/blacklist_vpn.txt",
    "https://hub.mos.ru/akelladejavu/bunker/-/raw/main/BLWL_MIX.txt",
    # Слитые
    "https://mifa.world/bitrex",   # MIFA: реальная ссылка берётся из поста t.me/mifa_world/42161 (см. resolve_mifa)
    # плохие (много не рабочих или просто плохие)
    "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/allhiddifyvpn",
    "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/sigridforum",
    "https://wild-dawn-402dakbiyfreevpn.ogonek.workers.dev/sub/app/2c051a2c-4008-4117-b1d4-e94ac3e1cf66",
    "https://clck.ru/3VbV3Z", #vsem +- норм
    "https://tgmansion.fun/sub/1d6deaf2f7e50f09/wl", #популярный
    "https://bit.ly/SubMain", #много не рабочих
    "https://freetg-sub-main.layero.app/subs/wl.txt",
    "https://tgmansion.fun/sub/1d6deaf2f7e50f09", #популярен
    "https://hub.mos.ru/onyx/kuertov-sub/-/raw/main/blacklist.txt",
    "https://app.veda.beer/prairieuhnt",
    "https://sub.vlessfo.ru/vlessforu/working_configs.txt", #vlessforu
    "https://is.wepogp.gay/bypass-hwid-lock-3z5O6BFAaJQzGlamvtSo?payload=LoWcw85kRd%2BHRAuaIWWTGaHlqIHCzpm8J09GWd0zeNMb%2BUDgv4dboD2VwU438QTP4MnqUeC52Cr1%2BwMypBkx2CpHM2RHfuuy3nVPJh0tRl8ORlSgbyA7uaRUxmQroBWD",
    "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/refs/heads/main/subscriptions/whitelist.txt",
    "https://raw.githubusercontent.com/splatedk-web/vless-splate-configs-country/refs/heads/main/subscriptions/ru_youtube.txt",
    "https://github.com/terik21/HiddifySubs-VlessKeys/raw/refs/heads/main/main",
    "https://raw.githubusercontent.com/korol5028/5dgg36ggoq7/refs/heads/main/output/happ.json",
    # Из чс
    "https://itgshop.itgyounes.ir:8000/sub/djMsNDg5LDE3OTc4NTE3MTY.pXbkJU1_i6U8Y9cPlHwd0MXKxnZrU2sK4DT7CwjH6BQ", #22-23 удалить
    "https://sub.safecdn.eu.cc/sub",
    "https://raw.githubusercontent.com/korol5028/Korol-vpn-/refs/heads/main/sub.json", #франки #21
    "https://titan-bot.titannvpn.workers.dev/cky5m",
    "https://raw.githubusercontent.com/PizdukMod/PizdukVPN/refs/heads/main/sub",
    "https://whitelist-free-zloy201107.apruxdomain.online/CHS.txt",
    "https://whitelist-free-zloy201107.apruxdomain.online/BS.txt",
    "https://freevpn.happcluchi.workers.dev",
    "https://admin2.vspboost.ru/s/rZ7ekY", #vsp
    "https://tri.su/OAqD0", #Unlisted
    "https://gidroksi.fun/free",
    "https://pozor.bond/sub/bf49b9e66c5d4edc8486", #Маруся ВПН 21 декабря добавлен
    "https://raw.githubusercontent.com/Diversan313/apex-parser/main/subs/main/alive_bs.txt",
    "https://gitverse.ru/api/repos/bikinitw22/apelsintel/raw/branch/main/alive_bl.txt",
    "https://github.com/terik21/HiddifySubs-VlessKeys/raw/refs/heads/main/spare",
    "https://bit.ly/4AoghTE",
    "https://hub.mos.ru/akelladejavu/bunker-premium/-/raw/main/pass_b64.txt",
    "https://zero-sub-vpn-f7zn.vercel.app/api/sub?key=bunker2026", #будто таже улитка но от другого владельца
    "https://pozor.bond/sub/9xnb9v67465y", #FreeUlitka🐌
    "https://pieprojectlab.s.gy/PieProjectFastMain",
    "https://tgmansion.fun/sub/1d6deaf2f7e50f09",
    "https://tgmansion.fun/sub/1d6deaf2f7e50f09/wl",
    "https://hub.mos.ru/rkp/sub-roskompozor/raw/main/bl",
    "https://hub.mos.ru/rkp/sub-roskompozor/raw/main/wl",
    "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/sigridforum",
    "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/allhiddifyvpn",
    "https://is.wepogp.gay/bypass-hwid-lock-3z5O6BFAaJQzGlamvtSo?payload=LoWcw85kRd%2BHRAuaIWWTGaHlqIHCzpm8J09GWd0zeNMb%2BUDgv4dboD2VwU438QTP4MnqUeC52Cr1%2BwMypBkx2MV3xDg5XkcrmIUvyHTMqwbOxhOon8lDaA9jMhqghUft",
]

# ============================================================
# МЕТКИ ИСТОЧНИКОВ — эмодзи в КОНЦЕ названия конфига показывает, откуда он взят
# (чтобы сразу видеть и выкидывать плохие источники).
# Новый источник: просто добавь URL в SOURCES — эмодзи назначится сам (зимний набор,
# по хэшу URL, поэтому не «прыгает» при добавлении других источников).
# Хочешь свой эмодзи — одна строка в SOURCE_MARKS:  "https://адрес": "🎄",
# Если конфиг есть в нескольких источниках — ставится метка первого (MAX_SOURCE_MARKS = сколько).
# ============================================================

SOURCE_MARK_ENABLED = True
MAX_SOURCE_MARKS = 1
SOURCE_MARKS = {
    # "https://example.com/sub": "🎄",
}
SOURCE_EMOJI_POOL = (
    "🎄", "🎅", "🦌", "🎁", "⛷️", "🏂", "🧣", "🧤", "🔔", "🕯️", "🍪", "🥛", "🦉", "🐧",
    "🧸", "🪵", "🍊", "⭐", "🌨️", "🏔️", "🛷", "🎿", "🥶", "🍷", "🧦", "🌲",
    # Новогодние ёлочные игрушки и украшения
    "🎇", "🎆", "✨", "🌟", "💫", "❄️", "☃️", "⛄", "🎊", "🎉", "🎈", "🎀",
    # Зимние персонажи и сказки
    "🤶", "🧝", "🧚", "👼", "🐻‍❄️", "🦭", "🐇", "🦊",
    # Зимняя еда и напитки
    "🍫", "🍬", "🍭", "🧁", "🍰", "🥧", "☕", "🍵", "🥂", "🍾", "🧃",
    # Зимние активности и предметы
    "⛸️", "🎿", "🛹", "🧊", "🌬️", "🌫️", "🧤", "🧥", "👢", "🧶", "🪄",
    # Праздничные символы
    "🎵", "🎶", "📯", "🪅", "🎯", "🎲", "🃏", "🕹️",
    # Природа и животные
    "🌌", "🌙", "☁️", "🦌", "🐿️", "🦔", "🐦", "🕊️",
)


def build_source_marks():
    marks = dict(SOURCE_MARKS)
    used = set(marks.values())
    for url in SOURCES:
        if url in marks:
            continue
        start = int(hashlib.md5(url.encode("utf-8")).hexdigest(), 16) % len(SOURCE_EMOJI_POOL)
        emoji = "🔹"
        for k in range(len(SOURCE_EMOJI_POOL)):
            cand = SOURCE_EMOJI_POOL[(start + k) % len(SOURCE_EMOJI_POOL)]
            if cand not in used:
                emoji = cand
                break
        used.add(emoji)
        marks[url] = emoji
    return marks


SOURCE_MARK = build_source_marks()


def mark_of(url):
    return SOURCE_MARK.get(url, "")


def source_tag(config):
    """Эмодзи источника(ов) конфига для конца названия."""
    out = []
    for u in _src_of.get(dedupe_key(config)) or []:
        m = mark_of(u)
        if m and m not in out:
            out.append(m)
        if len(out) >= max(1, MAX_SOURCE_MARKS):
            break
    return "".join(out)


# ============================================================
# ЗАКРЕПЛЁННЫЕ КОНФИГИ
# Добавляются в начало итоговой подписки БЕЗ проверки
# и не удаляются последующими запусками скрипта — просто впиши сюда строку(и)
# ============================================================

PINNED_CONFIGS = [
    "#profile-title: PizdukVPN Миксер🤯",
    "#announce: base64: 8J+UpdCi0LXQu9C10LPRgNCw0Lwg0LrQsNC90LDQuzogQFBpem1vZPCfpboK8J+lsNCQ0LLRgtC+0L7QsdC90L7QstC70LXQvdC40LUg0YDQsNC3INCyIDYg0YfQsNGB0L7QsvCfmLE=",
    "#profile-web-page-url: t.me/PizMod",
    "#support-url: t.me/Harachok",
    "#profile-update-interval: 8",
    #типо пропуск ок,чисто для меня
]


# ============================================================
# НАСТРОЙКИ  (режим «МНОГО КОНФИГОВ», но проверка усилена)
# ============================================================

TARGET_COUNT = 500        # сколько конфигов взять в итоге (не считая закреплённых); 0 = без лимита
EARLY_STOP_MULT = 0        # 0 = проверять ВСЕ (ранней остановки нет)

MAX_PER_COUNTRY = 0        # 0 = без ограничения на страну

MAX_PING_MS = 4000         # отсечка по итоговому баллу (пинг + вклад скорости)
GOOD_PING_MS = 300         # «быстрый» сервер (❄️ в названии); ≤3× — ⛄, дальше — 🧊

# --- Зима ---
# True — всегда, False — никогда, "auto" — только с 1 ноября по 28 февраля
WINTER = True
WINTER_FAST = "❄️"         # быстрый (≤ GOOD_PING_MS)
WINTER_MID = "⛄"           # нормальный (≤ 3×)
WINTER_SLOW = "🧊"         # медленный

# --- Подмена HWID (подписки с привязкой к устройству: Happ / Remnawave / Marzban и т.п.) ---
# HWID один и тот же при каждом запуске (берётся из seed) — чтобы не плодить «новые устройства»
# и не упираться в лимит устройств на подписке. Одинаковый seed в МИКС и ЧС = одно «устройство».
HWID_SPOOF = True
HWID_SEED = os.environ.get("HWID_SEED", "PizMod")
HWID_FIXED = os.environ.get("SUB_HWID", "")   # если задан — используется как есть
HWID_OS = "Android"
HWID_OS_VER = "14"
HWID_MODEL = "Pixel 8"

# --- Gemini: если через конфиг открывается Gemini — в конец названия добавляется 🤖 ---
GEMINI_CHECK = True
GEMINI_URL = "https://gemini.google.com"
# маркер «регион поддерживается» в HTML страницы. Можно подменить без правки кода: GEMINI_MARKERS="маркер1|маркер2"
GEMINI_MARKERS = tuple(m for m in os.environ.get("GEMINI_MARKERS", "").split("|") if m) or ("45631641,null,true",)
GEMINI_MARKER_RE = re.compile(rb'45631641"?\s*,\s*null\s*,\s*true')   # тот же маркер, но терпимо к пробелам/кавычкам
GEMINI_TIMEOUT = 15.0       # страница тяжёлая (сотни КБ), через прокси 8 с часто не хватало
GEMINI_READ_MAX = 3_000_000 # сколько байт страницы читаем максимум (останавливаемся, как только нашли маркер)
GEMINI_TAG = "🤖"
GEMINI_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "SOCS=CAI; CONSENT=PENDING+987",      # без окна согласия для EU-выходов
}

# --- Скорость конфига: число в самом конце названия (Мбит/с, без подписи), напр. «... 🎄 60» ---
# Меряется на раннере (США → выход конфига), поэтому это сравнительный показатель, а не ваша скорость в РФ.
# Считается при повторной проверке лучших (CONFIRM_BEST) — «спасённые» конфиги «только для РФ» числа не получают.
SPEED_TAG_ENABLED = True
SPEED_UNIT = "Mbit"         # "Mbit" — мегабиты/с (как в спидтестах); "MB" — мегабайты/с
SPEED_TEST_URLS = [         # достаточно, чтобы ответил ХОТЯ БЫ ОДИН; качаем сколько нужно и обрываем
    "https://speed.cloudflare.com/__down?bytes=12000000",
    "https://proof.ovh.net/files/10Mb.dat",
]
SPEED_TEST_BYTES = 6_000_000  # сколько байт качаем максимум
SPEED_TEST_MAX_SEC = 6.0      # или столько секунд — что наступит раньше

# --- 📺 YouTube без рекламы: через туннель открывается страница ролика, а рекламы в плеере нет ---
# Реклама зависит от страны выхода/IP. Признак: в ответе плеера (ytInitialPlayerResponse) нет adPlacements /
# playerAds / adSlots, при этом плеер ответил «OK». Капча/«подтвердите, что вы не бот» = неизвестно = без метки.
YT_NOADS_CHECK = True
YT_NOADS_TAG = "📺"
YT_NOADS_MIN_SPEED = 10       # метка только если скорость ≥ этого (в единицах SPEED_UNIT)
YT_NOADS_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"   # заведомо монетизируемый ролик
YT_NOADS_TIMEOUT = 20.0
YT_NOADS_READ = 3_000_000

# --- Метка 📶: конфиг подходит под белые списки мобильного интернета РФ ---
# Определить реальный тип сети (LTE/Wi-Fi) проверкой нельзя, поэтому метка ставится
# по признаку «белого списка»: SNI/host — из домена списка, либо IP сервера — из списка IP.
LTE_TAG_ENABLED = True
LTE_TAG = "📶"
LTE_LISTS_ENABLED = True    # качать списки ancored/ru-mobile-whitelist при каждом запуске
LTE_SNI_LIST_URL = "https://github.com/ancored/ru-mobile-whitelist/releases/latest/download/ru-mobile-whitelist-sni.txt"
LTE_IP_LIST_URL = "https://github.com/ancored/ru-mobile-whitelist/releases/latest/download/ru-mobile-whitelist-ip.txt"
LTE_REQUIRE_BOTH = False    # False — 📶 если совпал SNI ИЛИ IP сервера; True — только если совпали оба
LTE_SNI_DOMAINS = (         # встроенный список (работает, даже если списки не скачались)
    "ya.ru", "yandex.ru", "yandex.net", "max.ru", "vk.com", "vk.ru", "vkontakte.ru",
    "mail.ru", "ok.ru", "dzen.ru", "rutube.ru", "gosuslugi.ru", "sberbank.ru",
    "sber.ru", "avito.ru", "ozon.ru", "wildberries.ru", "kinopoisk.ru", "2gis.ru",
    "userapi.com", "mycdn.me", "vkuser.net",
)

# --- реальный пинг ---
CHECK_ROUNDS = 2           # раундов по всем TEST_URLS; 1-й «холодный», остальные считаются в пинг

# --- гео выходного IP: страна — Cloudflare trace (через сам прокси), город — ipwho/ip-api ---
GEO_URLS = (
    "https://ipwho.is/?lang=ru",
    "http://ip-api.com/json/?fields=status,countryCode,city,query&lang=ru",
)
EXIT_GEO = {}              # config -> (country_code, geo_name, exit_ip)

MAX_TCP_PING_MS = 2500     # TCP-пинг выше этого (или нет ответа) — в ядро не идёт
TCP_CONCURRENCY = 300      # одновременных TCP-проверок

# --- Скачивание подписок ---
FETCH_TIMEOUT = 25.0
FETCH_RETRIES = 3
FETCH_HEADERS_LIST = [     # User-Agent меняется от попытки к попытке
    {"User-Agent": "v2rayN/6.42"},
    {"User-Agent": "Happ/7.0.0"},
    {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64;)"},
]

def _auto_concurrency(default=40):
    """Сколько ядер держим одновременно: по свободной памяти (~60 МБ на процесс); CONCURRENCY=N — вручную."""
    env = os.environ.get("CONCURRENCY", "").strip()
    if env.isdigit() and int(env) > 0:
        return int(env)
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return max(10, min(default, int(line.split()[1]) // 1024 // 60))
    except Exception:
        pass
    return default


CONCURRENCY = _auto_concurrency()
_sc = os.environ.get("START_CONCURRENCY", "").strip()
START_CONCURRENCY = int(_sc) if _sc.isdigit() and int(_sc) > 0 else max(4, (os.cpu_count() or 2) * 3)  # одновременных СТАРТОВ ядра           # одновременных процессов ядра (осторожно с RAM раннера: ~30-50 МБ на процесс)
XRAY_STARTUP_TIMEOUT = 15.0 # сек: максимум ждём, пока ядро откроет локальный порт
XRAY_TEST_TIMEOUT = 12.0   # сек на сессию / один запрос через прокси
XRAY_BINARY = "xray"       # должен быть в PATH (см. workflow)

# --- Hy2 (проверяется через sing-box, т.к. это UDP/QUIC) ---
CHECK_HY2 = True           # False — не проверять hy2 вообще
SINGBOX_BINARY = "sing-box"  # нужна версия 1.11+; если не найден — hy2 просто пропускается

TEST_URLS = [
    "https://cp.cloudflare.com/generate_204",
    "https://www.gstatic.com/generate_204",
]

# --- Усиленная проверка (каждый пункт можно ослабить/отключить) ---
IDLE_PAUSE = 2.0            # пауза перед повторным запросом по тому же соединению (keep-alive)
BURST_PARALLEL = 6          # параллельных запросов на новых соединениях
BURST_MAX_FAILS = 1         # сколько из них можно провалить (из 6)

DOWNLOAD_URLS = [           # достаточно, чтобы прошёл ХОТЯ БЫ ОДИН
    "https://speed.cloudflare.com/__down?bytes=1000000",
    "https://proof.ovh.net/files/1Mb.dat",
]
DOWNLOAD_BYTES = 1_000_000
DOWNLOAD_TIMEOUT = 15.0
REQUIRE_DOWNLOAD = True     # False — если раннер не достаёт до DOWNLOAD_URLS
DOWNLOAD_MAX_MS = 12000     # 1 МБ дольше этого — слишком медленно
SPEED_WEIGHT = 0.05         # вклад времени загрузки/отдачи в итоговый балл

UPLOAD_URL = "https://speed.cloudflare.com/__up"
UPLOAD_BYTES = 256 * 1024
UPLOAD_TIMEOUT = 15.0
UPLOAD_MAX_MS = 10000
REQUIRE_UPLOAD = True       # ловит «полусломанные» туннели (вниз идёт, вверх нет)

# Доступ к заблокированным сайтам. В миксере есть белые списки, которые
# их не открывают, поэтому по умолчанию 0 (выкл). Для чистой ЧС-подписки поставь 2.
BLOCKED_URLS = [
    "https://www.youtube.com/generate_204",
    "https://www.tiktok.com/",
    "https://api.telegram.org/",
]
MIN_BLOCKED_OK = 0

# YouTube через туннель (главная + миниатюра/generate_204). МЯГКО: провал = штраф к баллу (и отсев, если
# мягких провалов больше SOFT_FAIL_LIMIT), чтобы не резать белые списки миксера. YOUTUBE_HARD = True — жёстко.
YOUTUBE_CHECK = True
YOUTUBE_HARD = False
YT_PAGE_URL = "https://www.youtube.com/"
YT_THUMB_URL = "https://i.ytimg.com/vi/jNQXAC9IVRw/hqdefault.jpg"
YT_204_URL = "https://www.youtube.com/generate_204"
YT_TIMEOUT = 10.0
YT_RETRIES = 1                 # одна повторная попытка (маршрут нестабилен)
YT_PAGE_READ = 150_000         # сколько байт страницы читаем (хватает, чтобы прошло >16 КБ)
YT_PAGE_MIN = 30_000           # меньше этого — подмена / обрыв
YT_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "SOCS=CAI; CONSENT=PENDING+987",     # без окна согласия для EU-выходов
}


# Голый Shadowsocks (без плагина, не SS-2022) в РФ режется по сигнатуре — до проверки не берём.
SS_PLAIN_ALLOWED = False

# --- Cheburcheck: реестр блокировок РКН + заблокированные CDN ---
CHEBUR_CHECK = True
CHEBUR_RKN_IP_URLS = ["https://antifilter.download/list/allyouneed.lst"]        # IP/подсети из реестра РКН
CHEBUR_RKN_DOMAIN_URLS = ["https://antifilter.download/list/domains.lst"]       # домены из реестра РКН
CHEBUR_CDN_URLS = ["https://raw.githubusercontent.com/123jjck/cdn-ip-ranges/main/all/all_plain_ipv4.txt"]
CHEBUR_CDN_MODE = "penalty"     # "drop" — выкинуть, "penalty" — штраф к баллу (уйдёт вниз списка), "off" — не проверять
CHEBUR_CDN_PENALTY_MS = 800
CHEBUR_DNS_CONCURRENCY = 150


MAX_JITTER = 4.5            # макс/мин пинг в тёплых раундах (+100 мс запаса)
REQUIRE_STABLE_EXIT_IP = True   # выходной IP не должен «плавать» между запросами

# Реальный выходной IP: IP-эхо сервисы + Cloudflare trace (страна и подтверждение IP)
IP_ECHO_URLS = [
    "https://api.ipify.org",
    "https://icanhazip.com",
    "https://ifconfig.me/ip",
]
CF_TRACE_URL = "https://www.cloudflare.com/cdn-cgi/trace"
REQUIRE_EXIT_IP = True      # не получили выходной IP (ни от эха, ни от trace) или он = нашему → нерабочий
REQUIRE_EXIT_COUNTRY = False  # True — отбрасывать конфиги, у которых не определилась страна выхода

# Выходы в этих странах отбрасываются. Пример: {"RU", "BY"}. Пусто = не фильтровать.
EXCLUDE_EXIT_COUNTRIES = set()

# --- Быстрый шлюз (первый, жёсткий шаг проверки) ---
QUICK_URLS = TEST_URLS
QUICK_TIMEOUT = 6.0         # сек на запрос (раннер в США, часть серверов далеко)
QUICK_MIN_OK = 2            # сколько из QUICK_URLS должны ответить (оба; есть повторная попытка)
TEST_MAX_FAILS = 1          # сколько повторных (после паузы) запросов можно провалить без штрафа

# --- Проверка «для РФ», когда раннер в США ---
# Жёстко (иначе отсев): туннель отдаёт данные (с одним повтором), соединение не рвётся после
# паузы, выходной IP не совпал с нашим. Всё остальное — МЯГКО: проваленная проверка даёт штраф
# к баллу, а отсев только если провалено больше SOFT_FAIL_LIMIT. False — всё жёстко, как раньше.
SOFT_CHECK = True
SOFT_FAIL_LIMIT = 1
SOFT_PENALTY_MS = 700
# Проверки, провал которых = будущий «Тайм-аут» в клиенте: отсев сразу, без «мягкого» прощения.
HARD_REASONS = (
    "keep-alive: часть повторных запросов",
    "параллельные запросы (залп)",
)
# Первый запрос через туннель (рукопожатие + ответ) дольше этого — клиент отвалится по тайм-ауту.
COLD_MAX_MS = 5000          # 0 = не проверять
QUICK_RETRY = True          # быстрый шлюз: одна повторная попытка (маршрут США→мир нестабилен)
TCP_RETRIES = 1             # повтор TCP-проверки (флапы маршрута США→сервер)

# «Только для РФ»: серверы, не ответившие из США по TCP (белые списки, вход открыт лишь для РФ),
# проверяются с российских узлов check-host.net. Прошедшие идут в подписку после проверенных.
RU_RESCUE = True
RU_RESCUE_MAX = 400          # сколько таких конфигов отправить в check-host за запуск
RU_RESCUE_QUOTA = 100        # сколько мест в подписке гарантировано им (если проверенных мало — больше)
RU_RESCUE_MIN_OK = 3        # «спасённым» нужно больше узлов РФ, чем проверенным (они не прошли ядро)
RU_RESCUE_RECHECK = True    # повторная проверка «спасённых» через паузу (отсев «мигающих»)
RU_RESCUE_RECHECK_PAUSE = 10.0
RU_RESCUE_BASE_MS = 1500    # базовый балл (они не проверены ядром, идут после проверенных)

# --- Проверка «из России» (check-host.net, TCP с российских узлов) ---
# Отсеивает проверенные из США конфиги, которые российским узлам недоступны (блок IP/порта).
# Работает внутри повторной проверки лучших (CONFIRM_BEST); при сбое API конфиги не отсеиваются.
RU_CHECK = True
CHECK_HOST_API = "https://check-host.net"
RU_NODES_MAX = 5            # сколько российских узлов использовать
RU_MIN_OK = 3               # сколько узлов должны достучаться (если ответивших меньше — все они)
RU_MAX_TCP_MS = 900         # TCP-пинг из РФ выше этого — клиент словит тайм-аут (0 = не проверять)
RU_SCORE_WEIGHT = 2.0       # итоговая сортировка внутри страны: балл + RU-пинг × вес (ближе к РФ = выше)
RU_CHECK_CONCURRENCY = 6    # одновременных запросов к check-host (выше — лимиты API, 429)
RU_MAX_CHECKS = 700         # максимум проверок «из РФ» за запуск (дальше — без проверки)
RU_FIRST_POLL = 1.5
RU_POLL_EVERY = 1.0
RU_RESULT_WAIT = 12.0
RU_FAIL_OPEN = True         # check-host недоступен -> не отбрасывать

# --- Дубликаты ---
# ДО проверки: домен и его IP + те же uuid/пароль/транспорт = один конфиг.
DEDUPE_RESOLVED = True

# ПОСЛЕ проверки (остаются лучшие по баллу). В режиме «много конфигов» — мягко.
DEDUPE_BY_IP_PORT = False   # True — один конфиг на ip:порт (жёстко, режет много)
DEDUPE_BY_EXIT_IP = False   # True — один конфиг на выходной IP (то же, что MAX_PER_EXIT_IP = 1)
MAX_PER_ENDPOINT = 3        # не больше N конфигов на один ip:порт (разные uuid); 0 = без лимита
MAX_PER_EXIT_IP = 0         # не больше N на один выходной IP; 0 = без лимита
MAX_PER_SUBNET24 = 6        # не больше N на одну подсеть /24 (IPv4); 0 = без лимита

# Повторная проверка лучших отдельным запуском ядра: отсекает «мигающие» серверы
CONFIRM_BEST = True
CONFIRM_RUNS = 2            # сколько раз подряд (отдельными запусками ядра) конфиг должен пройти
CONFIRM_PAUSE = 3.0         # пауза между прогонами, сек (вне семафора — слот не занят)
MAX_HY2 = 30                # максимум hy2 в итоге (UDP/QUIC из РФ часто режется, проверить нельзя); 0 = без лимита
CONFIRM_SPARE = 20          # лишние кандидаты с запасом на выбывших
CONFIRM_CONCURRENCY = 20

PROGRESS_EVERY = 100       # как часто писать прогресс (раз в N конфигов)
BASE_LOCAL_PORT = 21000

# Каскады: вход и выход в разных странах -> в начале названия «{флаг входа} -> {флаг выхода} ...» (как в ЧС)
DETECT_CASCADE = True

OUTPUT_FILE = Path("output/sub.txt")

PROTOCOLS = (
    "vless://", "vmess://", "trojan://", "ss://",
    "ssr://", "hysteria2://", "hy2://", "tuic://",
)

XRAY_SUPPORTED = ("vless://", "vmess://", "trojan://", "ss://")
HY2_SCHEMES = ("hy2://", "hysteria2://")

_my_ip = None
_exit_ip = {}               # config -> выходной IP
_gemini = {}                # config -> True, если Gemini открылся хотя бы в одном прогоне
_gem_diag = Counter()       # итог проверки Gemini -> сколько раз (чтобы видеть в логе, почему нет 🤖)
_speed = {}                 # config -> скорость, Мбит/с (при повторной проверке лучших)
_yt_noads = {}              # config -> True, если YouTube открылся и рекламы в плеере нет
_fail = Counter()           # причина отказа -> сколько конфигов
_soft = Counter()           # мягкие замечания у прошедших проверку (не отсев)
_src_of = defaultdict(list) # ключ конфига -> источники, где он встретился (для эмодзи-меток)
_ru_ms = {}                 # host:port -> средний пинг с российских узлов (мс)
_rescued = set()            # конфиги, недоступные из США, но доступные с российских узлов
_T0 = time.monotonic()


# ============================================================
# ЛОГ (для CI): время от старта + итоговая сводка
# ============================================================

def elapsed():
    s = int(time.monotonic() - _T0)
    return f"{s // 60:02d}:{s % 60:02d}"


_stage_log = []


def stage(title):
    _stage_log.append((title, time.monotonic()))
    print(f"\n[⏱ {elapsed()}] {title}")


def print_stage_times():
    if not _stage_log:
        return
    print("\n[i] Время по этапам:")
    for i, (t, t0) in enumerate(_stage_log):
        t1 = _stage_log[i + 1][1] if i + 1 < len(_stage_log) else time.monotonic()
        d = int(t1 - t0)
        print(f"    {d // 60:02d}:{d % 60:02d}  {t[:70]}")


def write_step_summary(lines):
    """Если CI поддерживает $GITHUB_STEP_SUMMARY — пишем туда короткую сводку (иначе ничего не делаем)."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass


# ============================================================
# НАЗВАНИЯ СТРАН И ГОРОДОВ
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
    "LI": "Лихтенштейн", "MT": "Мальта", "MK": "Македония","CY": "Кипр", "TH": "Таиланд",
    "VN": "Вьетнам", "ID": "Индонезия", "MY": "Малайзия", "PH": "Филиппины",
    "NZ": "Новая Зеландия", "NG": "Нигерия", "CO": "Колумбия",
}

# Длинные названия сокращаем
COUNTRY_NAMES.update({
    "GB": "Британия", "UK": "Британия", "KR": "Юж. Корея",
    "NZ": "Нов. Зеландия", "LI": "Лихтенш.",
})

# Странам из этого списка город в названии НЕ пишем: «🇺🇸 США» вместо «🇺🇸 США — Эшберн».
# Писать можно кодом или по-русски: "US", "США", "DE", "Германия". "*" — не писать город никому.
NO_CITY_COUNTRIES = {
    # "US", "Россия", "NL",
    "Эстония", "Литва", "Индия", "Бельгия", "Украина", "Турция", "Румыния", "Бельгия",
}

# Ручные сокращения городов: «как город приходит (по-русски или по-английски)»: «как его показать».
# Регистр не важен. Пример: "Санкт-Петербург": "СПб".
CITY_SHORT = {
    # "Санкт-Петербург": "СПб",
    # "Лос-Анджелес": "Л.-А.",
    # "Frankfurt am Main": "Франкф.",
    "Франкфурт-на-Майне": "Франкфурт",
    "Лимбург-на-Лане": "Лимбург",
    "Богарнуа-Салаберри": "Богарнуа",
    "Вильнюсское городское самоуправление": "Вильнюс",
}

# Запасной словарь, если сервис вернул город не по-русски
CITY_RU = {
    "Frankfurt am Main": "Франкфурт", "Frankfurt": "Франкфурт", "Amsterdam": "Амстердам",
    "Helsinki": "Хельсинки", "Falkenstein": "Фалькенштайн", "Nuremberg": "Нюрнберг",
    "London": "Лондон", "Paris": "Париж", "Warsaw": "Варшава", "Stockholm": "Стокгольм",
    "Vienna": "Вена", "Prague": "Прага", "Tallinn": "Таллин", "Riga": "Рига",
    "Vilnius": "Вильнюс", "Moscow": "Москва", "Saint Petersburg": "Санкт-Петербург",
    "St Petersburg": "Санкт-Петербург", "New York": "Нью-Йорк", "Los Angeles": "Лос-Анджелес",
    "Tokyo": "Токио", "Istanbul": "Стамбул", "Madrid": "Мадрид", "Milan": "Милан",
    "Zurich": "Цюрих", "Dublin": "Дублин", "Almaty": "Алматы", "Kyiv": "Киев",
    "Berlin": "Берлин", "Rome": "Рим", "Oslo": "Осло", "Copenhagen": "Копенгаген",
    "Brussels": "Брюссель", "Lisbon": "Лиссабон", "Bucharest": "Бухарест",
    "Sofia": "София", "Budapest": "Будапешт", "Belgrade": "Белград", "Athens": "Афины",
    "Tbilisi": "Тбилиси", "Yerevan": "Ереван", "Baku": "Баку", "Dubai": "Дубай",
    "Tel Aviv": "Тель-Авив", "Chicago": "Чикаго", "Miami": "Майами", "Dallas": "Даллас",
    "Seattle": "Сиэтл", "San Jose": "Сан-Хосе", "Ashburn": "Эшберн", "Toronto": "Торонто",
    "Montreal": "Монреаль", "Sydney": "Сидней", "Seoul": "Сеул", "Osaka": "Осака",
    "Mumbai": "Мумбаи", "Sao Paulo": "Сан-Паулу", "Johannesburg": "Йоханнесбург",
}

_CYRILLIC = re.compile("[А-Яа-яЁё]")

# Серверы за этими CDN не считаем каскадом (страна «входа» там ничего не значит)
CDN_WORDS = ("cloudflare", "fastly", "akamai", "cloudfront", "gcore", "bunny")


# ============================================================
# ЗИМА
# Имя конфига: «[{флаг входа} -> ]{флаг выхода} Страна — Город {тег} [📶] [📺] [🤖] [эмодзи источника] [скорость]»
# Флаг остаётся первым (клиенты берут из него значок), тег скорости — после города:
#   ❄️ быстрый (≤ GOOD_PING_MS), ⛄ нормальный (≤ 3×), 🧊 медленный.
# 📺 — YouTube без рекламы и скорость ≥ YT_NOADS_MIN_SPEED. 🤖 — открывается Gemini.
# Самым последним — скорость числом (Мбит/с).
# ============================================================

WINTER_ANNOUNCE = "❄️ Телеграм канал: @PizMod ⛄\n🎄Автообновление раз в 6 часов🧊"


def winter_on():
    if WINTER is True:
        return True
    if WINTER is False:
        return False
    return datetime.date.today().month in (11, 12, 1, 2)  # "auto"


def winter_tag(score):
    if score <= GOOD_PING_MS:
        return WINTER_FAST
    if score <= GOOD_PING_MS * 3:
        return WINTER_MID
    return WINTER_SLOW


def winter_header(lines):
    """Подменяет заголовок подписки (название и анонс) на зимние."""
    out = []
    for line in lines:
        if line.startswith("#profile-title:"):
            title = line.replace("🤯", "❄️")
            if "❄" not in title:
                title = title.rstrip() + "❄️"
            out.append(title)
        elif line.startswith("#announce:"):
            enc = base64.b64encode(WINTER_ANNOUNCE.encode("utf-8")).decode("ascii")
            out.append(f"#announce: base64: {enc}")
        else:
            out.append(line)
    return out


# ============================================================
# HWID
# ============================================================

def make_hwid():
    if HWID_FIXED.strip():
        return HWID_FIXED.strip()
    return hashlib.sha256(HWID_SEED.encode("utf-8")).hexdigest()[:16]


HWID = make_hwid()


def hwid_headers():
    """Заголовки «устройства» (как у Happ): x-hwid, x-device-os, x-ver-os, x-device-model."""
    if not HWID_SPOOF:
        return {}
    return {
        "x-hwid": HWID,
        "x-device-os": HWID_OS,
        "x-ver-os": HWID_OS_VER,
        "x-device-model": HWID_MODEL,
    }


def build_fetch_headers(attempt):
    headers = dict(FETCH_HEADERS_LIST[attempt % len(FETCH_HEADERS_LIST)])
    headers.update(hwid_headers())
    return headers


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
# ФЛАГ / НАЗВАНИЕ СТРАНЫ / ГОРОД
# ============================================================

def get_country_flag(country_code):
    if not country_code or len(country_code) != 2 or not country_code.isalpha():
        return "🌐"
    country_code = country_code.upper()
    return chr(ord(country_code[0]) + 127397) + chr(ord(country_code[1]) + 127397)


def get_country_name(country_code):
    if not country_code:
        return "Неизвестная страна"
    return COUNTRY_NAMES.get(country_code.upper(), country_code.upper())


def city_ru(city):
    """Город по-русски: уже русский — как есть, иначе словарь, иначе None."""
    if not city:
        return None
    city = str(city).strip()
    if not city:
        return None
    if _CYRILLIC.search(city):
        return city
    return CITY_RU.get(city)


_COUNTRY_ALIASES = {
    "великобритания": "GB", "англия": "GB", "америка": "US", "южная корея": "KR",
    "новая зеландия": "NZ", "лихтенштейн": "LI", "македония": "MK",
}


def _nkey(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def no_city_for(country_code):
    """True, если для этой страны город писать не нужно (NO_CITY_COUNTRIES)."""
    if not country_code or not NO_CITY_COUNTRIES:
        return False
    code = country_code.upper()
    code = "GB" if code == "UK" else code
    for item in NO_CITY_COUNTRIES:
        k = _nkey(item)
        if not k:
            continue
        if k == "*" or k.upper() == code or k == _nkey(get_country_name(code)):
            return True
        al = _COUNTRY_ALIASES.get(k)
        if al and al == code:
            return True
    return False


def short_city(raw, ru):
    """Ручное сокращение из CITY_SHORT (ищем и по исходному названию, и по русскому)."""
    if not CITY_SHORT:
        return ru
    table = {_nkey(k): v for k, v in CITY_SHORT.items() if k}
    for name in (raw, ru):
        if name and _nkey(name) in table:
            return table[_nkey(name)]
    return ru


def make_geo_name(country_code, city):
    flag = get_country_flag(country_code)
    country = get_country_name(country_code)
    if no_city_for(country_code):
        return f"{flag} {country}"
    ru = city_ru(city)
    city = short_city(city, ru)
    if city and city != country:
        return f"{flag} {country} — {city}"
    return f"{flag} {country}"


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
# КЛЮЧ ДЛЯ УДАЛЕНИЯ ДУБЛИКАТОВ
# Сравниваются только поля, которые реально влияют на соединение.
# Не влияют: название (#...), порядок параметров, fp, alpn, allowInsecure,
# aid/scy у vmess, регистр хоста, точка в конце домена, [ ] у IPv6.
# ============================================================

def _nh(h):
    """Нормализация хоста."""
    return (h or "").strip().strip("[]").rstrip(".").lower()


def _norm_net(n):
    n = (n or "tcp").lower()
    if n in ("raw", "", "none"):
        return "tcp"
    if n == "splithttp":
        return "xhttp"
    if n in ("h2", "http"):
        return "h2"
    return n


def _stream_sig(params, host, default_security="none"):
    """Подпись транспорта/безопасности: только значимые поля."""
    net = _norm_net(first(params, "type", "network", "net"))
    sec = (first(params, "security") or default_security).lower()
    if sec not in ("tls", "reality"):
        sec = "none"
    sig = [net, sec]

    if net in ("ws", "xhttp", "h2"):
        sig += [unquote(first(params, "path") or "/"),
                _nh(first(params, "host") or host)]
        if net == "xhttp":
            sig.append(first(params, "mode") or "auto")
    elif net == "grpc":
        sig.append(unquote(first(params, "servicename") or ""))
    elif net == "tcp":
        hdr = (first(params, "headertype") or "none").lower()
        if hdr != "none":
            sig += ["hdr", hdr, unquote(first(params, "path") or "/"),
                    _nh(first(params, "host") or "")]

    if sec in ("tls", "reality"):
        sig.append(_nh(first(params, "sni", "servername") or host))
    if sec == "reality":
        sig += [first(params, "pbk", "publickey") or "",
                (first(params, "sid", "shortid") or "").lower()]
    return tuple(sig)


def dedupe_parts(line):
    """(схема, хост, порт, остальное). host=None — не разобрали, сравниваем строку целиком."""
    line = line.strip()
    raw = ("raw", None, None, (line.split("#", 1)[0],))  # регистр НЕ трогаем: пароли чувствительны
    try:
        if line.startswith("vmess://"):
            data = b64decode_safe(line[len("vmess://"):])
            if not data:
                return raw
            o = json.loads(data)
            host, port = _nh(o.get("add")), int(o.get("port"))
            net = _norm_net(o.get("net"))
            params = {
                "type": net,
                "path": o.get("path"),
                "host": o.get("host"),
                "servicename": o.get("path") if net == "grpc" else None,
                "security": "tls" if str(o.get("tls", "")).lower() == "tls" else "none",
                "sni": o.get("sni"),
                "headertype": o.get("type"),
            }
            if not (host and port):
                return raw
            return ("vmess", host, port,
                    (str(o.get("id")).strip().lower(),) + _stream_sig(params, host))

        if line.startswith("ss://"):
            ob = parse_ss(line)
            if not ob:
                return raw
            s = ob["settings"]["servers"][0]
            return ("ss", _nh(s["address"]), s["port"], (s["method"], s["password"]))

        if line.startswith(HY2_SCHEMES):
            parts = split_hy2(line)
            if not parts:
                return raw
            auth, host, ports, params = parts
            single, _ = _parse_ports(ports)
            if not single:
                _, r2 = _parse_ports(first(params, "mport") or "")
                single = int(r2[0].split(":")[0]) if r2 else None
            if not (host and single):
                return raw
            return ("hy2", _nh(host), single, (
                auth,
                _nh(first(params, "sni", "peer") or host),
                (first(params, "obfs") or "").lower(),
                first(params, "obfs-password", "obfs_password") or "",
            ))

        parsed = urlparse(line.split("#", 1)[0])
        scheme = parsed.scheme.lower()
        host, port = _nh(parsed.hostname), parsed.port
        if not (host and port):
            return raw
        user = unquote(parsed.username or "")
        pw = unquote(parsed.password or "")
        params = query_params(parsed)

        if scheme == "vless":
            return ("vless", host, port,
                    (user.lower(), (first(params, "flow") or ""),
                     (first(params, "encryption") or "none"))
                    + _stream_sig(params, host))
        if scheme == "trojan":
            return ("trojan", host, port,
                    (user, pw) + _stream_sig(params, host, default_security="tls"))

        # tuic / ssr / прочее: учётка + непустые параметры
        extra = tuple(sorted((k, v) for k, v in params.items() if v != ""))
        return (scheme, host, port, (user, pw, extra))
    except Exception:
        return raw


def dedupe_key(line):
    """Ключ дубликата (по домену). Название (#...) не влияет."""
    return dedupe_parts(line)


async def dedupe_resolved(configs):
    """Дубли по реальному IP: домен и его IP + те же данные входа = один конфиг.
    Выполняется до проверки — экономит время ядра."""
    if not DEDUPE_RESOLVED:
        return configs

    parts = {c: dedupe_parts(c) for c in configs}
    hosts = {p[1] for p in parts.values() if p[1]}
    sem = asyncio.Semaphore(100)

    async def resolve(h):
        async with sem:
            await resolve_ip(h)

    await asyncio.gather(*(resolve(h) for h in hosts))

    seen, out = set(), []
    for c in configs:
        scheme, host, port, rest = parts[c]
        if host:
            key = (scheme, _dns_cache.get(host) or host, port, rest)
        else:
            key = (scheme, host, port, rest)
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


# ============================================================
# РАЗБОР host:port (с поддержкой IPv6 и списков портов)
# ============================================================

def _split_hostport(hostport):
    """'host:443' -> ('host', '443'); '[::1]:443' -> ('::1', '443');
    'host:443,20000-30000' -> ('host', '443,20000-30000')."""
    hostport = hostport.strip().rstrip("/")
    if hostport.startswith("["):
        host, _, rest = hostport[1:].partition("]")
        return host, rest.lstrip(":")
    if ":" not in hostport:
        return hostport, ""
    host, _, ports = hostport.rpartition(":")
    return host, ports


def _parse_ports(ports):
    """Возвращает (основной_порт | None, [диапазоны 'a:b'])."""
    single, ranges = None, []
    for p in re.split(r"[,;]", ports or ""):
        p = p.strip()
        if not p:
            continue
        if p.isdigit():
            if single is None:
                single = int(p)
        elif re.fullmatch(r"\d+[-:]\d+", p):
            a, b = re.split(r"[-:]", p)
            ranges.append(f"{a}:{b}")
    return single, ranges


# ============================================================
# HY2: разбор URI (для sing-box)
# ============================================================

def split_hy2(line):
    """Возвращает (auth, host, ports_str, params) или None."""
    try:
        body = line.split("://", 1)[1].split("#", 1)[0]
        main, _, query = body.partition("?")
        netloc = main.split("/", 1)[0]
        userinfo, _, hostport = netloc.rpartition("@")
        host, ports = _split_hostport(hostport)
        if not host:
            return None
        params = {k.lower(): v[0]
                  for k, v in parse_qs(query, keep_blank_values=True).items() if v}
        return unquote(userinfo), host, ports, params
    except Exception:
        return None


def parse_hy2(line):
    """Outbound для sing-box или None."""
    try:
        parts = split_hy2(line)
        if not parts:
            return None
        auth, host, ports, params = parts

        single, ranges = _parse_ports(ports)
        mport = first(params, "mport")
        if mport:
            s2, r2 = _parse_ports(mport)
            ranges += r2
            single = single or s2
        if not single and ranges:
            single = int(ranges[0].split(":")[0])
        if not (auth and host and single):
            return None

        sni = first(params, "sni", "peer") or host
        insecure = str(first(params, "insecure", "allowinsecure") or "0").lower() in ("1", "true", "yes")
        if first(params, "pinsha256"):
            insecure = True

        alpn = first(params, "alpn")
        tls = {
            "enabled": True,
            "server_name": sni,
            "insecure": insecure,
            "alpn": [a for a in unquote(alpn).split(",") if a] if alpn else ["h3"],
        }

        outbound = {
            "type": "hysteria2",
            "tag": "proxy",
            "server": host,
            "server_port": single,
            "password": auth,
            "tls": tls,
        }

        if ranges:  # port hopping
            outbound["server_ports"] = ranges
            hop = first(params, "hop_interval", "hopinterval")
            if hop and str(hop).isdigit():
                outbound["hop_interval"] = f"{hop}s"

        if (first(params, "obfs") or "").lower() == "salamander":
            obfs_pw = first(params, "obfs-password", "obfs_password")
            if not obfs_pw:
                return None
            outbound["obfs"] = {"type": "salamander", "password": obfs_pw}

        return outbound
    except Exception:
        return None


# ============================================================
# HOST / PORT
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

    if line.startswith(HY2_SCHEMES):
        parts = split_hy2(line)
        if not parts:
            return None
        _, host, ports, params = parts
        single, ranges = _parse_ports(ports)
        if not single:
            _, r2 = _parse_ports(first(params, "mport") or "")
            if r2:
                single = int(r2[0].split(":")[0])
        return (host, single) if (host and single) else None

    if line.startswith("ss://"):
        ob = parse_ss(line)
        if ob:
            srv = ob["settings"]["servers"][0]
            return srv["address"], srv["port"]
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


def config_sni(line):
    """SNI (или host) конфига в нижнем регистре, либо ''."""
    try:
        if line.startswith("vmess://"):
            data = b64decode_safe(line[len("vmess://"):])
            o = json.loads(data) if data else {}
            return str(o.get("sni") or o.get("host") or "").strip().lower()
        if line.startswith(HY2_SCHEMES):
            parts = split_hy2(line)
            if not parts:
                return ""
            _, host, _, params = parts
            return str(first(params, "sni", "peer") or "").strip().lower()
        params = query_params(urlparse(line))
        return str(first(params, "sni", "servername", "host") or "").strip().lower()
    except Exception:
        return ""


# ============================================================
# МЕТКА 📶 (мобильный интернет РФ с белыми списками)
# Реальный тип сети проверкой не определить, поэтому метка ставится по признаку «белого списка»:
#   • SNI/host конфига — домен из белого списка (встроенный + ru-mobile-whitelist-sni.txt);
#   • IP сервера входа — из ru-mobile-whitelist-ip.txt (отдельные IP и CIDR).
# Списки качаются при каждом запуске; не скачались — работает только встроенный список SNI.
# ============================================================

_lte_sni = set(LTE_SNI_DOMAINS)
_lte_nets = {}   # (версия IP, длина префикса) -> {сетевые адреса как числа}


def _list_tokens(text):
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0].strip()
        for tok in re.split(r"[\s,;]+", line):
            if tok:
                yield tok.lower()


def _lte_add_net(tok):
    try:
        net = ipaddress.ip_network(tok, strict=False)
    except ValueError:
        return False
    _lte_nets.setdefault((net.version, net.prefixlen), set()).add(int(net.network_address))
    return True


def lte_ip_match(ip):
    try:
        addr = ipaddress.ip_address(ip)
    except Exception:
        return False
    bits = 32 if addr.version == 4 else 128
    value = int(addr)
    for (ver, plen), nets in _lte_nets.items():
        if ver != addr.version:
            continue
        mask = (((1 << plen) - 1) << (bits - plen)) if plen else 0
        if (value & mask) in nets:
            return True
    return False


def lte_sni_match(sni):
    s = (sni or "").strip().lower().rstrip(".")
    while "." in s:                      # сам домен и его родительские (a.b.ru -> b.ru)
        if s in _lte_sni:
            return True
        s = s.partition(".")[2]
    return False


def is_lte(line, ip=None):
    """True, если конфиг подходит под белые списки: SNI/host из списка SNI или IP сервера из списка IP."""
    sni_ok = lte_sni_match(config_sni(line))
    ip_ok = bool(ip) and lte_ip_match(ip)
    return (sni_ok and ip_ok) if LTE_REQUIRE_BOTH else (sni_ok or ip_ok)


async def _fetch_plain(session, url, tries=3):
    for _ in range(tries):
        try:
            async with session.get(url, headers={"User-Agent": "Mozilla/5.0"},
                                   timeout=aiohttp.ClientTimeout(total=30),
                                   allow_redirects=True) as r:
                r.raise_for_status()
                return await r.text(errors="ignore")
        except Exception:
            await asyncio.sleep(1.5)
    return None


async def load_lte_lists(session):
    """Скачивает белые списки (SNI и IP/CIDR) и добавляет к встроенным."""
    if not (LTE_TAG_ENABLED and LTE_LISTS_ENABLED):
        return
    sni_text, ip_text = await asyncio.gather(
        _fetch_plain(session, LTE_SNI_LIST_URL), _fetch_plain(session, LTE_IP_LIST_URL))
    add_sni = add_ip = 0
    for tok in _list_tokens(sni_text):
        tok = tok.lstrip("*.").rstrip(".")
        if not tok:
            continue
        if _lte_add_net(tok):            # в списке SNI попался IP — тоже полезен
            add_ip += 1
        elif "/" not in tok and tok not in _lte_sni:
            _lte_sni.add(tok)
            add_sni += 1
    for tok in _list_tokens(ip_text):
        if _lte_add_net(tok):
            add_ip += 1
    if sni_text is None or ip_text is None:
        print(f"[!] {LTE_TAG}: не все белые списки скачались (SNI {'ок' if sni_text else 'нет'}, "
              f"IP {'ок' if ip_text else 'нет'})")
    print(f"[i] {LTE_TAG} белые списки: SNI +{add_sni} (всего {len(_lte_sni)}), IP/CIDR +{add_ip}")


# ============================================================
# DNS (асинхронно, с кэшем)
# ============================================================

_dns_cache = {}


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
                ip = infos[0][4][0]
        except Exception:
            ip = None
    _dns_cache[host] = ip
    return ip


# ============================================================
# CHEBURCHECK: РЕЕСТР РКН + ЗАБЛОКИРОВАННЫЕ CDN (локальная проверка по спискам)
# ============================================================

class _NetSet:
    def __init__(self):
        self.d = {}
        self.n = 0

    def add(self, tok):
        try:
            net = ipaddress.ip_network(tok, strict=False)
        except ValueError:
            return
        if net.version == 4:
            self.d.setdefault(net.prefixlen, set()).add(int(net.network_address))
            self.n += 1

    def has(self, ip):
        try:
            a = ipaddress.ip_address(ip)
        except Exception:
            return False
        if a.version != 4:
            return False
        v = int(a)
        return any((v & (((1 << p) - 1) << (32 - p) if p else 0)) in nets for p, nets in self.d.items())


_cheb_rkn, _cheb_cdn, _cheb_domains = _NetSet(), _NetSet(), set()
_cheb_pen = {}


async def load_cheburcheck(session):
    """Скачивает списки. True — списки РКН загружены (иначе проверка пропускается, ничего не отбрасываем)."""
    if not CHEBUR_CHECK:
        return False
    urls = CHEBUR_RKN_IP_URLS + CHEBUR_RKN_DOMAIN_URLS + (CHEBUR_CDN_URLS if CHEBUR_CDN_MODE != "off" else [])
    texts = await asyncio.gather(*(_fetch_plain(session, u) for u in urls))
    ok_rkn = False
    for u, t in zip(urls, texts):
        if not t:
            continue
        if u in CHEBUR_RKN_IP_URLS:
            ok_rkn = True
            for tok in _list_tokens(t):
                _cheb_rkn.add(tok)
        elif u in CHEBUR_RKN_DOMAIN_URLS:
            ok_rkn = True
            _cheb_domains.update(tok.lstrip("*.").rstrip(".") for tok in _list_tokens(t) if "/" not in tok)
        else:
            for tok in _list_tokens(t):
                _cheb_cdn.add(tok)
    print(f"[i] Cheburcheck: РКН IP/подсетей {_cheb_rkn.n}, доменов {len(_cheb_domains)}, CDN-подсетей {_cheb_cdn.n}"
          + ("" if ok_rkn else "  (списки РКН не скачались — проверка пропущена)"))
    return ok_rkn


def _cheb_domain_hit(name):
    s = (name or "").strip().lower().rstrip(".")
    while "." in s:
        if s in _cheb_domains:
            return True
        s = s.partition(".")[2]
    return False


async def cheburcheck_filter(configs):
    """Убирает конфиги, чей сервер/SNI в реестре РКН; CDN из списка блокируемых — по CHEBUR_CDN_MODE."""
    sem = asyncio.Semaphore(CHEBUR_DNS_CONCURRENCY)
    keep, rkn_n, cdn_n = [], 0, 0

    async def one(c):
        nonlocal rkn_n, cdn_n
        hp = get_host_port(c)
        if not hp:
            return c
        host = hp[0]
        async with sem:
            ip = await resolve_ip(host)
        sni = config_sni(c)
        if (ip and _cheb_rkn.has(ip)) or _cheb_domain_hit(host) or (sni and _cheb_domain_hit(sni)):
            rkn_n += 1
            _reject("в реестре блокировок РКН (Cheburcheck)")
            return None
        if CHEBUR_CDN_MODE != "off" and ip and _cheb_cdn.has(ip):
            if CHEBUR_CDN_MODE == "drop":
                cdn_n += 1
                _reject("IP заблокированного CDN (Cheburcheck)")
                return None
            _cheb_pen[c] = CHEBUR_CDN_PENALTY_MS
            cdn_n += 1
        return c

    res = await asyncio.gather(*(one(c) for c in configs))
    keep = [c for c in res if c]
    print(f"[i] Cheburcheck: РКН убрано {rkn_n}; CDN {'убрано' if CHEBUR_CDN_MODE == 'drop' else 'со штрафом'} {cdn_n}; "
          f"осталось {len(keep)}")
    return keep


# ============================================================
# ПОСТРОЕНИЕ XRAY-КОНФИГА ИЗ URI
# ============================================================

def build_stream_settings(params, default_host, default_security="none"):
    network = (first(params, "type", "network", "net") or "tcp").lower()
    if network in ("raw", ""):
        network = "tcp"
    if network == "splithttp":
        network = "xhttp"
    security = (first(params, "security") or default_security).lower()
    stream = {"network": network}

    if network == "ws":
        stream["wsSettings"] = {
            "path": unquote(first(params, "path") or "/"),
            "headers": {"Host": first(params, "host") or default_host},
        }
    elif network == "grpc":
        stream["grpcSettings"] = {
            "serviceName": unquote(first(params, "servicename") or ""),
        }
    elif network == "httpupgrade":
        stream["httpupgradeSettings"] = {
            "path": unquote(first(params, "path") or "/"),
            "host": first(params, "host") or default_host,
        }
    elif network in ("xhttp", "http", "h2"):
        stream["network"] = "xhttp" if network == "xhttp" else "h2"
        path = unquote(first(params, "path") or "/")
        host = first(params, "host") or default_host
        if stream["network"] == "xhttp":
            xs = {"path": path, "host": host, "mode": first(params, "mode") or "auto"}
            extra = first(params, "extra")          # дополнительные параметры xhttp (JSON)
            if extra:
                try:
                    ex = json.loads(extra)
                    if isinstance(ex, dict):
                        xs["extra"] = ex
                except Exception:
                    pass
            stream["xhttpSettings"] = xs
        else:
            stream["httpSettings"] = {"path": path, "host": [host]}

    if security == "reality":
        pbk = first(params, "pbk", "publickey")
        if not pbk:
            return None  # reality без публичного ключа работать не может
        stream["security"] = "reality"
        stream["realitySettings"] = {
            "serverName": first(params, "sni", "servername") or default_host,
            "fingerprint": first(params, "fp", "fingerprint") or "chrome",
            "publicKey": pbk,
            "shortId": first(params, "sid", "shortid") or "",
            "spiderX": first(params, "spx") or "",
        }
    elif security == "tls":
        tls = {
            "serverName": first(params, "sni", "servername") or default_host,
            "allowInsecure": True,
            "fingerprint": first(params, "fp", "fingerprint") or "chrome",
        }
        alpn = first(params, "alpn")
        if alpn:
            tls["alpn"] = [a for a in unquote(alpn).split(",") if a]
        stream["security"] = "tls"
        stream["tlsSettings"] = tls
    else:
        stream["security"] = "none"

    return stream


def parse_vless(line):
    try:
        parsed = urlparse(line)
        uuid, host, port = parsed.username, parsed.hostname, parsed.port
        if not (uuid and host and port):
            return None
        params = query_params(parsed)
        stream = build_stream_settings(params, host)
        if stream is None:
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
            "streamSettings": stream,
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
        stream = build_stream_settings(params, host, default_security="tls")
        if stream is None:
            return None
        return {
            "protocol": "trojan",
            "settings": {"servers": [{"address": host, "port": port, "password": unquote(password)}]},
            "streamSettings": stream,
        }
    except Exception:
        return None


def parse_ss(line):
    """Shadowsocks (SIP002, без base64, старый формат, IPv6). SS с plugin пропускаем."""
    try:
        body = line[len("ss://"):].split("#", 1)[0]
        main, _, query = body.partition("?")
        if "plugin=" in query.lower():
            return None
        main = main.rstrip("/")

        if "@" not in main:
            decoded = b64decode_safe(unquote(main))
            if not decoded or "@" not in decoded:
                return None
            main = decoded

        userinfo, _, hostport = main.rpartition("@")
        host, ports = _split_hostport(hostport)
        port = int(ports) if ports.isdigit() else None
        if not (host and port):
            return None

        plain = unquote(userinfo)
        creds = plain if ":" in plain else b64decode_safe(plain)
        if not creds or ":" not in creds:
            return None
        method, password = creds.split(":", 1)
        method = method.strip().lower()
        if not method or not password:
            return None

        return {
            "protocol": "shadowsocks",
            "settings": {"servers": [{"address": host, "port": port, "method": method, "password": password}]},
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
        if network in ("raw", ""):
            network = "tcp"
        stream = {"network": network}

        if network == "ws":
            stream["wsSettings"] = {"path": obj.get("path", "/"), "headers": {"Host": obj.get("host", "") or host}}
        elif network == "grpc":
            stream["grpcSettings"] = {"serviceName": obj.get("path", "")}
        elif network == "httpupgrade":
            stream["httpupgradeSettings"] = {"path": obj.get("path", "/") or "/",
                                             "host": obj.get("host", "") or host}
        elif network in ("xhttp", "splithttp"):
            stream["network"] = "xhttp"
            stream["xhttpSettings"] = {"path": obj.get("path", "/") or "/",
                                       "host": obj.get("host", "") or host, "mode": "auto"}
        elif network in ("h2", "http"):
            stream["network"] = "h2"
            stream["httpSettings"] = {"path": obj.get("path", "/") or "/",
                                      "host": [obj.get("host", "") or host]}

        if str(obj.get("tls", "")).lower() == "tls":
            tls = {
                "serverName": obj.get("sni") or obj.get("host") or host,
                "allowInsecure": True,
            }
            alpn = obj.get("alpn")
            if alpn:
                tls["alpn"] = [a for a in str(alpn).split(",") if a]
            stream["security"] = "tls"
            stream["tlsSettings"] = tls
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


def build_core_config(line, port):
    """Выбирает ядро и строит конфиг с SOCKS-входом на 127.0.0.1:port.
    Возвращает (бинарник, конфиг) или None."""
    if line.startswith(HY2_SCHEMES):
        outbound = parse_hy2(line)
        if not outbound:
            return None
        return SINGBOX_BINARY, {
            "log": {"disabled": True},
            "inbounds": [{
                "type": "socks", "tag": "in",
                "listen": "127.0.0.1", "listen_port": port,
            }],
            "outbounds": [outbound],
        }

    outbound = build_outbound(line)
    if not outbound:
        return None
    return XRAY_BINARY, {
        "log": {"loglevel": "error"},
        "inbounds": [{
            "listen": "127.0.0.1",
            "port": port,
            "protocol": "socks",
            "settings": {"udp": False},
        }],
        "outbounds": [outbound],
    }


# ============================================================
# ПУЛ ЛОКАЛЬНЫХ ПОРТОВ
# ============================================================

_port_counter = itertools.count(BASE_LOCAL_PORT)
_port_pool = asyncio.Queue()


def init_port_pool(n):
    for _ in range(n):
        _port_pool.put_nowait(next(_port_counter))


# ============================================================
# БЫСТРАЯ TCP-ПРОВЕРКА (до ядра; к hy2 не применяется — он на UDP)
# ============================================================

async def tcp_ping(line):
    """Время TCP-подключения в мс или None (с повтором: маршрут США→сервер иногда флапает)."""
    hp = get_host_port(line)
    if not hp:
        return None
    host, port = hp
    for attempt in range(1 + TCP_RETRIES):
        start = time.monotonic()
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=MAX_TCP_PING_MS / 1000,
            )
        except Exception:
            if attempt < TCP_RETRIES:
                await asyncio.sleep(0.3)
            continue
        ms = (time.monotonic() - start) * 1000
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass
        return ms
    return None


async def tcp_filter(candidates):
    semaphore = asyncio.Semaphore(TCP_CONCURRENCY)
    alive = []

    async def worker(config):
        async with semaphore:
            ms = await tcp_ping(config)
            if ms is not None and ms <= MAX_TCP_PING_MS:
                alive.append((config, ms))

    await asyncio.gather(*(worker(c) for c in candidates))
    return alive


# ============================================================
# ОЖИДАНИЕ ЛОКАЛЬНОГО ПОРТА ЯДРА
# ============================================================

async def wait_local_port(proc, port, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.returncode is not None:
            return False  # ядро упало — конфиг битый
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection("127.0.0.1", port), timeout=0.5
            )
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            return True
        except Exception:
            await asyncio.sleep(0.05)
    return False


# ============================================================
# ЗАПУСК ЯДРА (xray или sing-box) ДЛЯ ОДНОГО КОНФИГА
# ============================================================

_start_sem = None
_core_errs = []          # примеры ошибок ядра при старте (для лога)
_core_fail = {}          # config -> "crash" | "timeout"


def _get_start_sem():
    global _start_sem
    if _start_sem is None:
        _start_sem = asyncio.Semaphore(START_CONCURRENCY)
    return _start_sem


def _note_core_error(binary, line, log_path):
    try:
        with open(log_path, encoding="utf-8", errors="replace") as f:
            text = f.read(4000)
    except Exception:
        return
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    msg = (lines[-1] if lines else "(пусто)")[:200]
    key = re.sub(r"[0-9a-fA-F:.\-]{8,}", "…", msg)[:90]
    if len(_core_errs) < 12 and all(key != k for k, _, _ in _core_errs):
        _core_errs.append((key, f"{os.path.basename(binary)} {line.split('://', 1)[0]}", msg))


@asynccontextmanager
async def running_core(line):
    port = await _port_pool.get()
    proc = None
    tmp_path = None
    log_path = None
    try:
        spec = build_core_config(line, port)
        if not spec:
            _core_fail[line] = "crash"
            yield None
            return
        binary, cfg = spec

        fd, tmp_path = tempfile.mkstemp(suffix=".json", prefix="core_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f)
        lfd, log_path = tempfile.mkstemp(suffix=".log", prefix="core_")

        # старты ядер ограничены отдельным семафором: иначе десятки процессов
        # одновременно грузят геоданные/CPU и не успевают открыть порт за таймаут
        async with _get_start_sem():
            with os.fdopen(lfd, "wb") as lf:
                proc = await asyncio.create_subprocess_exec(
                    binary, "run", "-c", tmp_path,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=lf,
                )
            ok = await wait_local_port(proc, port, XRAY_STARTUP_TIMEOUT)
        if not ok:
            if proc.returncode is not None:
                _core_fail[line] = "crash"
                _note_core_error(binary, line, log_path)
            else:
                _core_fail[line] = "timeout"
        yield port if ok else None
    finally:
        if proc is not None and proc.returncode is None:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), timeout=3)
            except Exception:
                try:
                    proc.kill()
                    await proc.wait()
                except Exception:
                    pass
        for pth in (tmp_path, log_path):
            if pth:
                try:
                    os.remove(pth)
                except Exception:
                    pass
        await _port_pool.put(port)


# ============================================================
# IP / TRACE / ГЕО / GEMINI ЧЕРЕЗ ПРОКСИ
# ============================================================

async def _noop(value=None):
    return value


async def fetch_ip(session, timeout=8.0):
    """Выходной IP: все эхо-сервисы опрашиваются параллельно, берём первый валидный ответ."""
    t = aiohttp.ClientTimeout(total=timeout)

    async def one(url):
        async with session.get(url, timeout=t) as resp:
            if resp.status != 200:
                raise ValueError(f"status {resp.status}")
            text = (await resp.text()).strip()
        ipaddress.ip_address(text)
        return text

    tasks = [asyncio.ensure_future(one(u)) for u in IP_ECHO_URLS]
    try:
        for fut in asyncio.as_completed(tasks):
            try:
                return await fut
            except Exception:
                continue
        return None
    finally:
        for tk in tasks:
            tk.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def fetch_trace(session, timeout=8.0):
    """Cloudflare trace: (ip, страна) или None."""
    try:
        t = aiohttp.ClientTimeout(total=timeout)
        async with session.get(CF_TRACE_URL, timeout=t) as resp:
            if resp.status != 200:
                return None
            text = await resp.text()
        d = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
        ip = (d.get("ip") or "").strip()
        ipaddress.ip_address(ip)
        loc = (d.get("loc") or "").strip().upper()
        if not (len(loc) == 2 and loc.isalpha()) or loc == "XX":
            loc = ""
        return ip, loc
    except Exception:
        return None


async def fetch_exit_geo(session):
    """Гео через прокси-сессию: (country_code, city, ip) или None."""
    for url in GEO_URLS:
        try:
            async with session.get(url, ssl=False,
                                   timeout=aiohttp.ClientTimeout(total=8)) as r:
                if r.status != 200:
                    continue
                d = await r.json(content_type=None)
                if d.get("success") is True or d.get("status") == "success":
                    cc = d.get("country_code") or d.get("countryCode")
                    if cc:
                        return cc.upper(), d.get("city"), d.get("ip") or d.get("query")
        except Exception:
            continue
    return None


def _gemini_hit(buf):
    """Есть ли в байтах страницы маркер «регион поддерживается»."""
    return any(m.encode("utf-8") in buf for m in GEMINI_MARKERS) or bool(GEMINI_MARKER_RE.search(buf))


async def check_gemini(session):
    """True, если через прокси открывается Gemini (в HTML есть маркер «регион поддерживается»).
    Страницу читаем потоком и останавливаемся, как только маркер найден. Повтор — только при обрыве/окне согласия."""
    to = aiohttp.ClientTimeout(total=GEMINI_TIMEOUT)
    why = "обрыв / таймаут"
    for attempt in range(2):
        try:
            async with session.get(GEMINI_URL, headers=GEMINI_HEADERS, timeout=to) as resp:
                if resp.status != 200:
                    why = f"HTTP {resp.status}"
                elif (resp.url.host or "").startswith("consent."):
                    why = "окно согласия (consent)"
                else:
                    body = bytearray()
                    async for chunk in resp.content.iter_chunked(64 * 1024):
                        body += chunk
                        if _gemini_hit(bytes(body[-(len(chunk) + 64):])):    # хвост + запас на стык чанков
                            _gem_diag["маркер найден (Gemini доступен)"] += 1
                            return True
                        if len(body) >= GEMINI_READ_MAX:
                            break
                    _gem_diag["страница получена, маркера нет"] += 1       # регион не поддерживается или маркер изменился
                    return False
        except Exception as e:
            why = f"ошибка {type(e).__name__}"
        if attempt == 0:
            await asyncio.sleep(0.5)
    _gem_diag[why] += 1
    return False


def _same_family_diff(a, b):
    """True, если оба — IP одной версии и они РАЗНЫЕ."""
    try:
        ia, ib = ipaddress.ip_address(a), ipaddress.ip_address(b)
    except Exception:
        return False
    return ia.version == ib.version and ia != ib


# ============================================================
# ОДИН ТЕСТОВЫЙ ЗАПРОС: бросает исключение при любой ошибке
# ============================================================

async def _fetch_ok(session, url, min_bytes=0, timeout=None, ok_status=(200, 204)):
    start = time.monotonic()
    kw = {"timeout": aiohttp.ClientTimeout(total=timeout)} if timeout else {}
    async with session.get(url, **kw) as resp:
        if resp.status not in ok_status:
            raise ValueError(f"status {resp.status}")
        body = await resp.read()
    if resp.status == 204 and body:
        raise ValueError("204 с телом (подмена ответа)")
    if len(body) < min_bytes:
        raise ValueError("short body")
    return (time.monotonic() - start) * 1000


def _reject(reason):
    _fail[reason] += 1
    return None


# ============================================================
# РЕАЛЬНАЯ ПРОВЕРКА ЧЕРЕЗ ЯДРО (xray / sing-box) — возвращает балл (мс) или None
# Раннер в США, а конфиги нужны в РФ, поэтому проверка МЯГКАЯ:
#   ЖЁСТКО (иначе отсев): туннель отдаёт данные (быстрый шлюз, с одним повтором);
#        соединение не рвётся после паузы; выходной IP не совпал с нашим; страна не исключена.
#   МЯГКО (штраф SOFT_PENALTY_MS к баллу; отсев, если провалов больше SOFT_FAIL_LIMIT):
#        keep-alive, джиттер, нет выходного IP / «плавает», заблокированные сайты,
#        параллельный залп, загрузка, отдача.
# Что закрыто для США (вход только для РФ) спасается отдельно — ru_rescue (check-host.net).
# Балл = медиана пинга + вклад скорости + штрафы. Одинаково для vless / vmess / trojan / ss / hy2.
# ============================================================

async def _yt_page(session):
    """Главная YouTube: 200, не капча, достаточно большой ответ (прошло больше ~16 КБ)."""
    async with session.get(YT_PAGE_URL, headers=YT_HEADERS,
                           timeout=aiohttp.ClientTimeout(total=YT_TIMEOUT)) as resp:
        if resp.status != 200:
            raise ValueError(f"status {resp.status}")
        if "/sorry/" in str(resp.url):
            raise ValueError("капча Google")
        if (resp.url.host or "").endswith("consent.youtube.com"):
            return True                       # окно согласия EU — YouTube достижим
        body = bytearray()
        async for chunk in resp.content.iter_chunked(32 * 1024):
            body += chunk
            if len(body) >= YT_PAGE_READ:
                break
    if len(body) < YT_PAGE_MIN or b"youtube" not in bytes(body).lower():
        raise ValueError("страница YouTube неполная / подменена")
    return True


async def _yt_thumb(session):
    """Миниатюра с i.ytimg.com — тот же CDN-контур Google, что и у видео."""
    async with session.get(YT_THUMB_URL, headers=YT_HEADERS,
                           timeout=aiohttp.ClientTimeout(total=YT_TIMEOUT)) as resp:
        if resp.status != 200:
            raise ValueError(f"status {resp.status}")
        body = await resp.read()
    if len(body) < 3000:
        raise ValueError("миниатюра неполная")
    return True


async def check_youtube(session):
    """True, если через туннель работает YouTube: страница + (миниатюра или generate_204)."""
    for attempt in range(1 + YT_RETRIES):
        page, thumb, g204 = await asyncio.gather(
            _yt_page(session), _yt_thumb(session),
            _fetch_ok(session, YT_204_URL, timeout=YT_TIMEOUT),
            return_exceptions=True,
        )
        ok = lambda r: not isinstance(r, Exception)
        if ok(page) and (ok(thumb) or ok(g204)):
            return True
        if attempt < YT_RETRIES:
            await asyncio.sleep(0.5)
    return False


def speed_value(mbit):
    """Мбит/с -> число в выбранных единицах (SPEED_UNIT)."""
    return mbit / 8.0 if str(SPEED_UNIT).strip().lower() in ("mb", "mbyte", "mbytes", "мб") else mbit


def speed_text(config):
    """Скорость конфига числом для конца названия или ''."""
    mbit = _speed.get(config)
    if mbit is None:
        return ""
    v = speed_value(mbit)
    return str(int(round(v))) if v >= 1 else "0"


async def measure_speed(session):
    """Скорость скачивания через туннель, Мбит/с (заголовки уже получены, т.е. без учёта рукопожатия) или None."""
    for url in SPEED_TEST_URLS:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=SPEED_TEST_MAX_SEC + 10)) as resp:
                if resp.status != 200:
                    continue
                got, t0 = 0, time.monotonic()
                async for chunk in resp.content.iter_chunked(64 * 1024):
                    got += len(chunk)
                    if got >= SPEED_TEST_BYTES or time.monotonic() - t0 >= SPEED_TEST_MAX_SEC:
                        break
                dt = max(time.monotonic() - t0, 0.05)
            if got >= 100_000:
                return got * 8 / dt / 1e6
        except Exception:
            continue
    return None


_YT_AD_RE = re.compile(r'"(?:adPlacements|playerAds|adSlots)"\s*:\s*\[\s*\{')
_YT_OK_RE = re.compile(r'"playabilityStatus"\s*:\s*\{\s*"status"\s*:\s*"OK"')


async def check_youtube_noads(session):
    """True — ролик открылся (плеер ответил OK), а рекламы в ответе плеера нет.
    False — реклама есть. None — не определить (капча, «вы не бот», обрыв)."""
    for attempt in range(2):
        try:
            async with session.get(YT_NOADS_URL, headers=YT_HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=YT_NOADS_TIMEOUT)) as resp:
                if resp.status != 200 or "/sorry/" in str(resp.url) \
                        or (resp.url.host or "").startswith("consent."):
                    raise ValueError("нет доступа")
                body = bytearray()
                async for chunk in resp.content.iter_chunked(64 * 1024):
                    body += chunk
                    if len(body) >= YT_NOADS_READ:
                        break
            txt = bytes(body).decode("utf-8", "ignore")
            if _YT_AD_RE.search(txt):
                return False
            if _YT_OK_RE.search(txt) and '"videoDetails"' in txt:
                return True
        except Exception:
            pass
        if attempt == 0:
            await asyncio.sleep(0.5)
    return None


async def _extras(line, proxy):
    """Скорость и «YouTube без рекламы» для лучших конфигов (отдельная сессия на новых соединениях)."""
    timeout = aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT + SPEED_TEST_MAX_SEC + YT_NOADS_TIMEOUT + 10)
    connector = aiohttp_socks.ProxyConnector.from_url(proxy, force_close=True)
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as sess:
        mbit = await measure_speed(sess) if SPEED_TAG_ENABLED or YT_NOADS_CHECK else None
        if mbit is not None:
            _speed[line] = mbit
        if YT_NOADS_CHECK and mbit is not None and speed_value(mbit) >= YT_NOADS_MIN_SPEED:
            if await check_youtube_noads(sess):
                _yt_noads[line] = True


async def _tunnel_gate(proxy):
    """Жёсткий шаг. -> (холодные, тёплые, провалов тёплых) или None, если туннель не отдаёт данные."""
    timeout = aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT)
    attempts = 2 if QUICK_RETRY else 1
    for attempt in range(attempts):
        try:
            connector = aiohttp_socks.ProxyConnector.from_url(proxy)
            async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
                res = await asyncio.gather(
                    *(_fetch_ok(session, u, timeout=QUICK_TIMEOUT) for u in QUICK_URLS),
                    return_exceptions=True,
                )
                cold = [r for r in res if not isinstance(r, Exception)]
                if len(cold) >= QUICK_MIN_OK:
                    await asyncio.sleep(IDLE_PAUSE)          # рвёт ли сервер keep-alive
                    warm, warm_fails = [], 0
                    for _ in range(max(1, CHECK_ROUNDS)):
                        for url in TEST_URLS:
                            try:
                                warm.append(await _fetch_ok(session, url))   # ssl-проверка ВКЛЮЧЕНА
                            except Exception:
                                warm_fails += 1
                    return cold, warm, warm_fails
        except Exception:
            pass
        if attempt + 1 < attempts:
            await asyncio.sleep(0.7)
    return None


async def _probe(line, port):
    proxy = f"socks5://127.0.0.1:{port}"
    timeout = aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT)
    soft = []

    def bad(reason):
        """Проверка не пройдена. True — пора отсеивать (HARD_REASONS — сразу, остальные — мягко)."""
        if (not SOFT_CHECK) or reason in HARD_REASONS:
            return True
        soft.append(reason)
        _soft[reason] += 1
        return len(soft) > SOFT_FAIL_LIMIT

    gate = await _tunnel_gate(proxy)
    if gate is None:
        return _reject("быстрая проверка: прокси не отвечает")
    cold, warm, warm_fails = gate
    if COLD_MAX_MS and cold and min(cold) > COLD_MAX_MS:
        return _reject("слишком медленный первый запрос (COLD_MAX_MS)")
    if not warm:
        return _reject("соединение рвётся после паузы (keep-alive)")
    if warm_fails > TEST_MAX_FAILS and bad("keep-alive: часть повторных запросов"):
        return _reject("тестовые URL / keep-alive")
    if max(warm) > MAX_JITTER * min(warm) + 100 and bad("нестабильный пинг (джиттер)"):
        return _reject("нестабильный пинг (джиттер)")

    exit_ip = None
    code = None
    connector_b = aiohttp_socks.ProxyConnector.from_url(proxy)
    async with aiohttp.ClientSession(connector=connector_b, timeout=timeout) as session:
        echo_ip, tr, geo, yt_ok = await asyncio.gather(
            fetch_ip(session, XRAY_TEST_TIMEOUT),
            fetch_trace(session, XRAY_TEST_TIMEOUT),
            fetch_exit_geo(session),
            check_youtube(session) if YOUTUBE_CHECK else _noop(True),
        )
        t_ip, t_loc = tr if tr else (None, "")

        exit_ip = echo_ip or t_ip or (geo[2] if geo else None)
        if exit_ip and _my_ip and exit_ip == _my_ip:
            return _reject("выходной IP совпал с моим (прокси не работает)")
        if YOUTUBE_CHECK and not yt_ok:
            if YOUTUBE_HARD:
                return _reject("YouTube не открывается")
            if bad("YouTube не открывается"):
                return _reject("YouTube не открывается (+ другие мягкие замечания)")
        if not exit_ip and REQUIRE_EXIT_IP and bad("нет выходного IP"):
            return _reject("нет выходного IP / совпал с моим")
        if REQUIRE_STABLE_EXIT_IP and echo_ip and t_ip and _same_family_diff(echo_ip, t_ip) \
                and bad("выходной IP «плавает»"):
            return _reject("выходной IP «плавает»")

        if t_loc:
            if t_loc in EXCLUDE_EXIT_COUNTRIES:
                return _reject("выход в исключённой стране")
            code = t_loc

        city = None
        if geo:
            g_cc, g_city, _g_ip = geo
            if not code:
                code = g_cc
                if code in EXCLUDE_EXIT_COUNTRIES:
                    return _reject("выход в исключённой стране")
            if g_cc == code:
                city = g_city  # город берём, только если страна совпала

        if REQUIRE_EXIT_COUNTRY and not code:
            return _reject("страна выхода не определена")

        if exit_ip:
            _exit_ip[line] = exit_ip
        if code:
            EXIT_GEO[line] = (code, make_geo_name(code, city), exit_ip)

        if BLOCKED_URLS and MIN_BLOCKED_OK:
            res_b = await asyncio.gather(
                *(_fetch_ok(session, u, timeout=10, ok_status=range(200, 400)) for u in BLOCKED_URLS),
                return_exceptions=True,
            )
            if sum(not isinstance(r, Exception) for r in res_b) < MIN_BLOCKED_OK \
                    and bad("заблокированные сайты недоступны"):
                return _reject("заблокированные сайты недоступны")

    # параллельный залп на НОВЫХ соединениях + загрузка и отдача
    dl_ms = None
    up_ms = None
    conn2 = aiohttp_socks.ProxyConnector.from_url(proxy, force_close=True)
    async with aiohttp.ClientSession(connector=conn2, timeout=timeout) as s2:
        urls = [TEST_URLS[i % len(TEST_URLS)] for i in range(BURST_PARALLEL)]
        res = await asyncio.gather(*(_fetch_ok(s2, u) for u in urls), return_exceptions=True)
        if sum(isinstance(r, Exception) for r in res) > BURST_MAX_FAILS \
                and bad("параллельные запросы (залп)"):
            return _reject("параллельные запросы (залп)")

        if DOWNLOAD_URLS:
            for url in DOWNLOAD_URLS:
                try:
                    dl_ms = await _fetch_ok(s2, url, DOWNLOAD_BYTES * 0.9, DOWNLOAD_TIMEOUT)
                    break
                except Exception:
                    continue
            if REQUIRE_DOWNLOAD and (dl_ms is None or dl_ms > DOWNLOAD_MAX_MS) \
                    and bad("загрузка 1 МБ не прошла / медленная"):
                return _reject("загрузка 1 МБ не прошла / медленная")

        if UPLOAD_URL:
            try:
                start = time.monotonic()
                async with s2.post(
                    UPLOAD_URL, data=b"0" * UPLOAD_BYTES,
                    timeout=aiohttp.ClientTimeout(total=UPLOAD_TIMEOUT),
                ) as r:
                    await r.read()
                    if r.status in (200, 204):
                        up_ms = (time.monotonic() - start) * 1000
            except Exception:
                up_ms = None
            if REQUIRE_UPLOAD and (up_ms is None or up_ms > UPLOAD_MAX_MS) \
                    and bad("отдача (upload) не прошла / медленная"):
                return _reject("отдача (upload) не прошла / медленная")

        # финал: стабильность выходного IP и Gemini — одновременно
        want_ip2 = REQUIRE_STABLE_EXIT_IP and exit_ip
        ip2, gem = await asyncio.gather(
            fetch_ip(s2, XRAY_TEST_TIMEOUT) if want_ip2 else _noop(),
            check_gemini(s2) if GEMINI_CHECK else _noop(False),
        )
        if want_ip2 and ip2 and _same_family_diff(exit_ip, ip2) and bad("выходной IP «плавает»"):
            return _reject("выходной IP «плавает»")
        if GEMINI_CHECK:
            _gemini[line] = _gemini.get(line, False) or bool(gem)

    return (statistics.median(warm) + ((dl_ms or 0) + (up_ms or 0)) * SPEED_WEIGHT
            + SOFT_PENALTY_MS * len(soft))


async def real_check(line):
    if build_core_config(line, 1) is None:       # причины отказов разделены: парсер или ядро
        return _reject("конфиг не разобран (парсер)")
    try:
        for attempt in range(2):
            _core_fail.pop(line, None)
            async with running_core(line) as port:
                if port is not None:
                    return await _probe(line, port)
            if _core_fail.get(line) != "timeout":
                break                              # ядро упало на конфиге — повтор бесполезен
            await asyncio.sleep(1.0)               # не успело за таймаут (нагрузка) — одна повторная попытка
        why = _core_fail.pop(line, "crash")
        if why == "crash":
            return _reject("ядро упало на старте (битый конфиг / параметр не поддерживается)")
        return _reject("ядро: порт не открылся за таймаут (перегрузка раннера)")
    except Exception:
        return _reject("прочая ошибка")


async def light_check(line, extras=False):
    """Лёгкий повторный прогон (для подтверждения): быстрый шлюз + тёплые запросы. -> мс или None.
    extras=True (последний прогон) — ещё скорость и «YouTube без рекламы»."""
    try:
        async with running_core(line) as port:
            if port is None:
                return None
            proxy = f"socks5://127.0.0.1:{port}"
            gate = await _tunnel_gate(proxy)
            if gate is not None and extras and (SPEED_TAG_ENABLED or YT_NOADS_CHECK):
                try:
                    await _extras(line, proxy)
                except Exception:
                    pass
        if gate is None:
            return None
        _cold, warm, _fails = gate
        return statistics.median(warm) if warm else None
    except Exception:
        return None


# ============================================================
# ГЕО ВХОДА (сервера из конфига) — пачками по 100 IP через ip-api.com/batch
# Нужно для каскадов и как запасная страна, если гео через прокси не ответило.
# ============================================================

async def entry_geo_batch(session, ips):
    """ip -> (country_code, 'org as' в нижнем регистре)."""
    result = {}
    ips = sorted(set(ips))
    for i in range(0, len(ips), 100):
        if i:
            await asyncio.sleep(4.5)  # лимит ip-api: 15 batch-запросов в минуту
        chunk = ips[i:i + 100]
        for _ in range(3):
            try:
                async with session.post(
                    "http://ip-api.com/batch?fields=status,query,countryCode,org,as",
                    json=chunk,
                    timeout=aiohttp.ClientTimeout(total=20),
                ) as r:
                    if r.status == 429:
                        await asyncio.sleep(12)
                        continue
                    if r.status != 200:
                        break
                    data = await r.json(content_type=None)
                for d in data:
                    if d.get("status") == "success" and d.get("countryCode"):
                        result[d["query"]] = (
                            d["countryCode"].upper(),
                            f'{d.get("org", "")} {d.get("as", "")}'.lower(),
                        )
                break
            except Exception:
                await asyncio.sleep(3)
    return result


# ============================================================
# JSON-КОНФИГИ → ССЫЛКИ (vless / vmess / trojan / ss / hy2)
# Подписки иногда отдают не ссылки, а JSON: один xray-конфиг, массив таких конфигов
# (формат Happ / v2rayTun / Streisand) или sing-box. Переводим их в обычные ссылки —
# дальше они идут тем же путём: дедуп → TCP → проверка ядром → переименование.
# Цепочки (dialerProxy / detour), kcp / quic и tcp с http-маскировкой не переводятся.
# ============================================================

def _first_of(v):
    if isinstance(v, (list, tuple)):
        return v[0] if v else None
    return v


def _listify(v):
    if isinstance(v, (list, tuple)):
        return ",".join(str(x) for x in v if x)
    return v


def _hostport_str(h):
    h = str(h).strip()
    return f"[{h}]" if ":" in h and not h.startswith("[") else h


def _qs(params):
    return "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params.items()
                    if v is not None and v != "")


def _frag(remark):
    return f"#{quote(str(remark))}" if remark else ""


def _vmess_link(host, port, uid, aid, scy, p, remark):
    if p["security"] == "reality":
        return None   # vmess + reality не бывает
    net = p["type"]
    obj = {
        "v": "2", "ps": remark or "", "add": host, "port": str(port), "id": uid,
        "aid": str(aid or 0), "scy": scy or "auto", "net": net, "type": "none",
        "host": p.get("host") or "",
        "path": (p.get("serviceName") if net == "grpc" else p.get("path")) or "",
        "tls": "tls" if p["security"] == "tls" else "",
        "sni": p.get("sni") or "", "alpn": p.get("alpn") or "", "fp": p.get("fp") or "",
    }
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "vmess://" + base64.b64encode(raw).decode("ascii")


def _ss_link(host, port, method, password, remark):
    if not (host and port and method and password):
        return None
    cred = base64.urlsafe_b64encode(f"{method}:{password}".encode("utf-8")).decode("ascii").rstrip("=")
    return f"ss://{cred}@{_hostport_str(host)}:{port}{_frag(remark)}"


def _xray_stream_params(ss):
    """streamSettings (xray) -> параметры ссылки. None — транспорт не поддерживается / цепочка."""
    ss = ss or {}
    if (ss.get("sockopt") or {}).get("dialerProxy"):
        return None
    net = str(ss.get("network") or "tcp").lower()
    sec = str(ss.get("security") or "none").lower()
    if net in ("raw", ""):
        net = "tcp"
    p = {"type": net, "security": sec}

    if net == "ws":
        s = ss.get("wsSettings") or {}
        h = s.get("headers") or {}
        p["path"] = s.get("path") or "/"
        p["host"] = s.get("host") or h.get("Host") or h.get("host")
    elif net == "grpc":
        p["serviceName"] = (ss.get("grpcSettings") or {}).get("serviceName")
    elif net in ("xhttp", "splithttp"):
        s = ss.get("xhttpSettings") or ss.get("splithttpSettings") or {}
        p["type"] = "xhttp"
        p["path"] = s.get("path") or "/"
        p["host"] = s.get("host")
        p["mode"] = s.get("mode")
        if s.get("extra"):
            p["extra"] = json.dumps(s["extra"], ensure_ascii=False, separators=(",", ":"))
    elif net == "httpupgrade":
        s = ss.get("httpupgradeSettings") or {}
        p["path"] = s.get("path") or "/"
        p["host"] = s.get("host")
    elif net in ("h2", "http"):
        s = ss.get("httpSettings") or {}
        p["type"] = "h2"
        p["path"] = s.get("path") or "/"
        p["host"] = _first_of(s.get("host"))
    elif net == "tcp":
        hdr = (((ss.get("tcpSettings") or ss.get("rawSettings") or {}).get("header")) or {}).get("type")
        if hdr and str(hdr).lower() != "none":
            return None
    else:
        return None

    if sec == "tls":
        t = ss.get("tlsSettings") or {}
        p["sni"] = t.get("serverName")
        p["fp"] = t.get("fingerprint")
        p["alpn"] = _listify(t.get("alpn"))
        if t.get("allowInsecure"):
            p["allowInsecure"] = 1
    elif sec == "reality":
        r = ss.get("realitySettings") or {}
        p["sni"] = r.get("serverName")
        p["fp"] = r.get("fingerprint")
        p["pbk"] = r.get("publicKey") or r.get("password")
        p["sid"] = r.get("shortId")
        p["spx"] = r.get("spiderX")
    elif sec != "none":
        return None
    return p


def _xray_ob_to_link(ob, remark):
    proto = str(ob.get("protocol") or "").lower()
    if proto not in ("vless", "vmess", "trojan", "shadowsocks", "hysteria") or ob.get("proxySettings"):
        return None
    st = ob.get("settings") or {}
    ss = ob.get("streamSettings")

    if proto in ("vless", "vmess"):
        vn = _first_of(st.get("vnext")) or st          # классический vnext и «плоский» формат
        host, port = vn.get("address"), vn.get("port")
        user = _first_of(vn.get("users")) or vn
        uid = user.get("id")
        p = _xray_stream_params(ss)
        if p is None or not (host and port and uid):
            return None
        if proto == "vmess":
            return _vmess_link(host, port, uid, user.get("alterId"), user.get("security"), p, remark)
        q = {"encryption": user.get("encryption") or "none", "flow": user.get("flow"), **p}
        return f"vless://{uid}@{_hostport_str(host)}:{port}?{_qs(q)}{_frag(remark)}"

    if proto == "trojan":
        sv = _first_of(st.get("servers")) or st
        host, port, pw = sv.get("address"), sv.get("port"), sv.get("password")
        p = _xray_stream_params(ss)
        if p is None or not (host and port and pw):
            return None
        return f"trojan://{quote(str(pw), safe='')}@{_hostport_str(host)}:{port}?{_qs(p)}{_frag(remark)}"

    if proto == "shadowsocks":
        sv = _first_of(st.get("servers")) or st
        return _ss_link(sv.get("address"), sv.get("port"), sv.get("method"), sv.get("password"), remark)

    # hysteria (xray ≥ 26, версия 2) -> hy2://
    host, port = st.get("address"), st.get("port")
    hs = (ss or {}).get("hysteriaSettings") or {}
    auth = hs.get("auth")
    if str(hs.get("version", st.get("version", 2))) != "2" or not (host and port and auth):
        return None
    t = (ss or {}).get("tlsSettings") or {}
    q = {"sni": t.get("serverName"), "alpn": _listify(t.get("alpn")),
         "insecure": 1 if t.get("allowInsecure") else None}
    return f"hy2://{quote(str(auth), safe='')}@{_hostport_str(host)}:{port}?{_qs(q)}{_frag(remark)}"


def _singbox_params(ob):
    tls = ob.get("tls") or {}
    tr = ob.get("transport") or {}
    net = str(tr.get("type") or "tcp").lower()
    p = {"type": net, "security": "none"}
    if net == "ws":
        h = tr.get("headers") or {}
        p["path"] = tr.get("path") or "/"
        p["host"] = _first_of(h.get("Host") or h.get("host"))
    elif net == "grpc":
        p["serviceName"] = tr.get("service_name")
    elif net == "httpupgrade":
        p["path"] = tr.get("path") or "/"
        p["host"] = _first_of(tr.get("host"))
    elif net == "http":
        p["type"] = "h2"
        p["path"] = _first_of(tr.get("path")) or "/"
        p["host"] = _first_of(tr.get("host"))
    elif net != "tcp":
        return None
    if tls.get("enabled"):
        rl = tls.get("reality") or {}
        p["security"] = "reality" if rl.get("enabled") else "tls"
        p["sni"] = tls.get("server_name")
        p["fp"] = (tls.get("utls") or {}).get("fingerprint")
        p["alpn"] = _listify(tls.get("alpn"))
        if tls.get("insecure"):
            p["allowInsecure"] = 1
        if rl.get("enabled"):
            p["pbk"] = rl.get("public_key")
            p["sid"] = rl.get("short_id")
    return p


def _singbox_ob_to_link(ob, remark):
    t = str(ob.get("type") or "").lower()
    if t not in ("vless", "vmess", "trojan", "shadowsocks", "hysteria2") or ob.get("detour"):
        return None
    host, port = ob.get("server"), ob.get("server_port")
    ports = ob.get("server_ports")

    if t == "hysteria2":
        pw = ob.get("password")
        if not port and ports:
            port = str(_first_of(ports)).replace("-", ":").split(":")[0]
        if not (host and port and pw):
            return None
        tls = ob.get("tls") or {}
        q = {"sni": tls.get("server_name"), "alpn": _listify(tls.get("alpn")),
             "insecure": 1 if tls.get("insecure") else None}
        obfs = ob.get("obfs") or {}
        if str(obfs.get("type") or "").lower() == "salamander" and obfs.get("password"):
            q["obfs"] = "salamander"
            q["obfs-password"] = obfs.get("password")
        if ports:
            q["mport"] = ",".join(str(x).replace(":", "-") for x in ports)
        return f"hy2://{quote(str(pw), safe='')}@{_hostport_str(host)}:{port}?{_qs(q)}{_frag(remark)}"

    if not (host and port):
        return None
    if t == "shadowsocks":
        if ob.get("plugin"):
            return None
        return _ss_link(host, port, ob.get("method"), ob.get("password"), remark)

    p = _singbox_params(ob)
    if p is None:
        return None
    if t == "vless":
        uid = ob.get("uuid")
        if not uid:
            return None
        q = {"encryption": "none", "flow": ob.get("flow"), **p}
        return f"vless://{uid}@{_hostport_str(host)}:{port}?{_qs(q)}{_frag(remark)}"
    if t == "vmess":
        uid = ob.get("uuid")
        if not uid:
            return None
        return _vmess_link(host, port, uid, ob.get("alter_id"), ob.get("security"), p, remark)
    pw = ob.get("password")        # trojan
    if not pw:
        return None
    return f"trojan://{quote(str(pw), safe='')}@{_hostport_str(host)}:{port}?{_qs(p)}{_frag(remark)}"


def _json_values(raw):
    """Все JSON-значения из ответа подписки: целиком, из base64 или построчно."""
    texts = [raw or ""]
    if raw and not raw.lstrip().startswith(("{", "[")):
        dec = b64decode_safe(raw)
        if dec and dec.lstrip().startswith(("{", "[")):
            texts.append(dec)
    out = []
    for text in texts:
        t = text.strip()
        if not t:
            continue
        try:
            out.append(json.loads(t))
            continue
        except Exception:
            pass
        for line in t.splitlines():
            line = line.strip()
            if line[:1] in ("{", "["):
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def json_to_links(raw):
    """JSON-подписка (xray / sing-box, объект или массив) -> список обычных ссылок."""
    links = []
    for val in _json_values(raw):
        for obj in (val if isinstance(val, list) else [val]):
            if isinstance(obj, str) and obj.startswith(PROTOCOLS):
                links.append(obj.strip())
                continue
            if not isinstance(obj, dict):
                continue
            remark = obj.get("remarks") or obj.get("remark") or obj.get("ps") or obj.get("name") or ""
            outs = obj.get("outbounds")
            if not isinstance(outs, list):
                outs = [obj] if (obj.get("protocol") or obj.get("type")) else []
            for ob in outs:
                if not isinstance(ob, dict):
                    continue
                try:
                    if "protocol" in ob:
                        link = _xray_ob_to_link(ob, remark)
                    elif "type" in ob:
                        link = _singbox_ob_to_link(ob, remark)
                    else:
                        link = None
                except Exception:
                    link = None
                if link:
                    links.append(link)
    return list(dict.fromkeys(links))


# ============================================================
# СКАЧИВАНИЕ ПОДПИСОК (с подменой HWID, сменой User-Agent и повтором,
# если ответ пустой — частая заглушка у подписок с привязкой к устройству)
# ============================================================

def short_name(url):
    name = urlparse(url).netloc or url
    return name if len(name) <= 28 else name[:27] + "…"


# ============================================================
# MIFA — ссылка берётся автоматически из поста в Telegram (меняется каждый день).
# В посте «защита от ботов»: ребус, ответ-слово = путь ссылки (https://mifa.world/<ответ>).
# Скрипт собирает кандидатов (ответ из MIFA_ANSWER, ссылки и слова из поста и из
# сообщения в чате с подсказкой) и берёт первого, у кого реально отдаются конфиги.
# Ответ на сегодня можно подставить без правки кода: переменная окружения MIFA_ANSWER.
# ============================================================

MIFA_KEY = "https://mifa.world/lightning"          # ключ в SOURCES (метка эмодзи привязана к нему)
MIFA_HOST = "https://mifa.world"
MIFA_POST_URLS = (
    "https://t.me/mifa_world/42161?embed=1&mode=tme",
    "https://t.me/s/mifa_world?before=42162",
)
MIFA_ANSWER = os.environ.get("MIFA_ANSWER", "stellar").strip().lower().strip("/")   # ответ ребуса на сегодня
MIFA_KNOWN = ("stellar", "space", "lightning")
# Смысловые поля эмодзи из ребуса (⭐ → ??? → ✨): ответ — слово, связанное по смыслу с ними.
# Эмодзи из поста сопоставляются со списками слов; новые слова/эмодзи добавляй сюда.
MIFA_THEMES = {
    "⭐": "stellar star stars starry astral celestial cosmic cosmos galaxy nova supernova stardust starlight "
          "starlit starry constellation orbit planet comet meteor sky heaven universe space lunar solar sun moon night",
    "🌟": "stellar star shining bright radiant brilliant glowing luminous starlight",
    "✨": "sparkle sparkling sparkles glitter glittering glimmer shimmer shimmering twinkle twinkling shine shiny "
          "glow glowing gleam magic magical dazzle dazzling radiant brilliant luminous stardust",
    "💫": "dizzy stardust cosmic orbit swirl",
    "🌙": "moon lunar night midnight crescent",
    "☀": "sun solar sunny sunrise sunshine",
    "🔥": "fire flame blaze burn burning inferno",
    "⚡": "lightning thunder electric spark storm bolt",
    "❄": "snow frost winter icy frozen snowflake",
    "🌈": "rainbow colorful spectrum",
    "💎": "diamond gem crystal jewel",
}
MIFA_MAX_TRIES = 120
MIFA_PARALLEL = 8
MIFA_STOP_WORDS = {"https", "http", "mifa", "world", "telegram", "widget", "message", "views", "text", "link"}
_mifa_cache = {}


async def _mifa_get_text(session, url, attempt=0):
    try:
        async with session.get(url, headers=build_fetch_headers(attempt),
                               timeout=aiohttp.ClientTimeout(total=15),
                               allow_redirects=True) as r:
            if r.status != 200:
                return ""
            return await r.text(errors="ignore")
    except Exception:
        return ""


def _mifa_message_text(raw):
    """Текст сообщения из HTML-виджета Telegram (без скриптов и стилей)."""
    parts = re.findall(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', raw, flags=re.S)
    body = "\n".join(parts) if parts else re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    body = re.sub(r"(?i)<br\s*/?>", "\n", body)
    body = re.sub(r"<[^>]+>", " ", body)
    return html_lib.unescape(body)


def _mifa_candidates(*texts):
    cands = [MIFA_ANSWER]
    for text in texts:                                   # 1) ссылки mifa.world/<слово> прямо из текста
        cands += [m.lower() for m in re.findall(r"mifa\.world/([A-Za-z0-9_-]{2,40})", text)]
    for text in texts:                                   # 2) любые латинские слова из поста/чата
        cands += re.findall(r"\b[a-z]{4,14}\b", text.lower())
    for text in texts:                                   # 3) смысловые слова по эмодзи из текста поста
        for emo, words in MIFA_THEMES.items():
            if emo in text:
                cands += words.split()
    cands += list(MIFA_KNOWN)
    for words in MIFA_THEMES.values():                   # 4) в конце — всё остальное из словаря
        cands += words.split()
    out = []
    for c in cands:
        c = c.strip().strip("/")
        if c and c not in out and c not in MIFA_STOP_WORDS:
            out.append(c)
    return out[:MIFA_MAX_TRIES]


async def resolve_mifa(session):
    """Возвращает рабочий URL подписки MIFA (или старый MIFA_KEY, если ничего не подошло)."""
    if "url" in _mifa_cache:
        return _mifa_cache["url"]

    post_text = ""
    for u in MIFA_POST_URLS:
        raw = await _mifa_get_text(session, u)
        if raw:
            txt = _mifa_message_text(raw)
            if "mifa" in txt.lower() or "промо" in txt.lower():
                post_text = txt
                break
    if post_text:
        print(f"[i] MIFA: пост получен ({len(post_text)} симв.)")
    else:
        print("[!] MIFA: пост не скачался — пробую известные ответы")

    chat_text = ""
    m = re.search(r"https?://t\.me/(mifa_world)/(\d+)/(\d+)", post_text)   # сообщение в чате с подсказкой
    if m:
        for u in (f"https://t.me/{m.group(1)}/{m.group(3)}?embed=1&mode=tme",                      # сообщение группы по id
                  f"https://t.me/{m.group(1)}/{m.group(2)}/{m.group(3)}?embed=1&mode=tme"):        # с номером темы
            raw = await _mifa_get_text(session, u)
            if raw:
                chat_text = _mifa_message_text(raw)
                if chat_text.strip():
                    break

    cands = _mifa_candidates(post_text, chat_text)
    print(f"[i] MIFA: кандидатов для ребуса: {len(cands)}")

    async def probe(cand):
        url = f"{MIFA_HOST}/{cand}"
        raw = await _mifa_get_text(session, url)
        if raw and (extract_lines(raw) or json_to_links(raw)):
            return url
        return None

    for i in range(0, len(cands), MIFA_PARALLEL):          # пачками, по порядку приоритета
        batch = cands[i:i + MIFA_PARALLEL]
        found = [u for u in await asyncio.gather(*(probe(c) for c in batch)) if u]
        if found:
            print(f"[i] MIFA: рабочая ссылка {found[0]}")
            _mifa_cache["url"] = found[0]
            return found[0]

    print(f"[!] MIFA: ни один ответ не подошёл (последний известный: {MIFA_ANSWER}). "
          f"Задай новый: переменная окружения MIFA_ANSWER=<слово>")
    _mifa_cache["url"] = MIFA_KEY
    return MIFA_KEY


async def fetch_source(session, url):
    timeout = aiohttp.ClientTimeout(total=FETCH_TIMEOUT)
    last_err = None
    real_url = await resolve_mifa(session) if url == MIFA_KEY else url   # MIFA: ссылка из поста
    for attempt in range(FETCH_RETRIES):
        ssl_opt = False if attempt == FETCH_RETRIES - 1 else None
        try:
            async with session.get(real_url, headers=build_fetch_headers(attempt), timeout=timeout,
                                   allow_redirects=True, ssl=ssl_opt) as response:
                response.raise_for_status()
                raw = await response.text(errors="ignore")
            configs = extract_lines(raw)
            json_links = json_to_links(raw)          # .json-конфиги -> vless / vmess / trojan / ss / hy2
            if json_links:
                configs = list(dict.fromkeys(configs + json_links))
            if configs:
                extra = f" (из JSON: {len(json_links)})" if json_links else ""
                print(f"[i] {short_name(url)}: {len(configs)}{extra}")
                return url, configs
            last_err = "в ответе нет конфигов"
        except Exception as e:
            last_err = e
        if attempt < FETCH_RETRIES - 1:
            await asyncio.sleep(1.0)
    err = str(last_err) or type(last_err).__name__
    print(f"[!] {short_name(url)}: {err[:60]}")
    return url, []


# ============================================================
# ПРОВЕРКА ВСЕХ КАНДИДАТОВ
# ============================================================

def is_plain_ss(line):
    """Shadowsocks без плагина и не SS-2022 (aes-256-gcm и т.п.)."""
    if not line.startswith("ss://"):
        return False
    ob = parse_ss(line)
    if not ob:
        return False
    try:
        method = ob["settings"]["servers"][0]["method"]
    except Exception:
        return False
    return not str(method).startswith("2022-")


async def check_all(candidates, session=None):
    """Возвращает (working, failed): working — [(config, score_ms)], failed — нерабочие."""
    semaphore = asyncio.Semaphore(CONCURRENCY)
    working = []
    failed = []
    stop_at = TARGET_COUNT * EARLY_STOP_MULT if (EARLY_STOP_MULT and TARGET_COUNT) else None
    stop_event = asyncio.Event()
    done = 0
    total = len(candidates)

    async def worker(config):
        nonlocal done
        async with semaphore:
            if stop_event.is_set():
                return
            try:
                latency = await real_check(config)
            except Exception:
                latency = None
            done += 1
            if latency is not None:
                latency += _cheb_pen.get(config, 0)
            if latency is not None and latency <= MAX_PING_MS:
                working.append((config, latency))
                if (session is not None and RU_CHECK and _ru_nodes and config not in _ru_pre
                        and len(_ru_pre) < RU_MAX_CHECKS and not config.startswith(HY2_SCHEMES)):
                    _ru_pre[config] = asyncio.ensure_future(ru_eval(session, config))   # не ждём конца проверки
                if stop_at and len(working) >= stop_at and not stop_event.is_set():
                    stop_event.set()
                    print(f"    проверено {done}/{total} ✓{len(working)} — хватит, стоп")
                    return
            else:
                if latency is not None:
                    _reject("итоговый балл выше MAX_PING_MS")
                failed.append(config)
            if done % PROGRESS_EVERY == 0:
                print(f"    [{elapsed()}] проверено {done}/{total} ✓{len(working)}")

    await asyncio.gather(*(worker(c) for c in candidates))
    return working, failed


# ============================================================
# ПРОВЕРКА «ИЗ РОССИИ» через check-host.net (TCP с российских узлов)
# 1) отсев проверенных, недоступных российским узлам; 2) «спасение» конфигов, закрытых для США.
# ============================================================

_ru_nodes = []
_ru_api_dead = False
_ru_api_fails = 0

_CH_HEADERS = {"Accept": "application/json"}


def parse_ru_result(res, need):
    """Разбор ответа check-result.
    res: {node: [ {"time": 0.03, "address": ...} ] | [ {"error": "..."} ] | None}
    Возвращает (ok_nodes, answered_nodes, passed)."""
    ok = answered = 0
    for _node, val in (res or {}).items():
        if val is None:
            continue
        answered += 1
        try:
            item = val[0]
        except Exception:
            continue
        if isinstance(item, dict) and "time" in item and "error" not in item:
            ok += 1
    if answered == 0:
        return 0, 0, None          # узлы не ответили — результат неизвестен
    return ok, answered, ok >= min(need, answered)


async def ru_load_nodes(session):
    """Список российских узлов check-host.net."""
    try:
        async with session.get(f"{CHECK_HOST_API}/nodes/hosts", headers=_CH_HEADERS,
                               timeout=aiohttp.ClientTimeout(total=15)) as r:
            data = await r.json(content_type=None)
        nodes = [n for n in (data.get("nodes") or {}) if str(n).lower().startswith("ru")]
        return sorted(nodes)[:RU_NODES_MAX]
    except Exception:
        return []


def _ru_api_failed():
    global _ru_api_fails, _ru_api_dead
    _ru_api_fails += 1
    if _ru_api_fails >= 8:
        _ru_api_dead = True


async def ru_tcp_check(session, hostport, min_ok=None):
    """True/False — доступен ли host:port с российских узлов; None — не удалось узнать."""
    global _ru_api_fails
    need = min_ok or RU_MIN_OK
    params = [("host", hostport)] + [("node", n) for n in _ru_nodes]
    rid = None
    for attempt in range(3):
        try:
            async with session.get(f"{CHECK_HOST_API}/check-tcp", params=params, headers=_CH_HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 429:
                    await asyncio.sleep(4 * (attempt + 1))
                    continue
                if r.status != 200:
                    break
                data = await r.json(content_type=None)
            rid = data.get("request_id")
            break
        except Exception:
            await asyncio.sleep(1.5)
    if not rid:
        _ru_api_failed()
        return None

    res = {}
    deadline = time.monotonic() + RU_RESULT_WAIT
    await asyncio.sleep(RU_FIRST_POLL)
    while True:
        try:
            async with session.get(f"{CHECK_HOST_API}/check-result/{rid}", headers=_CH_HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=15)) as r:
                res = await r.json(content_type=None)
        except Exception:
            pass

        ok, answered, passed = parse_ru_result(res, need)
        _ru_note(hostport, res)
        total = max(len(res or {}), len(_ru_nodes))
        pending = max(0, total - answered)

        if ok >= need:                            # достаточно узлов достучались — решение принято
            _ru_api_fails = 0
            return True
        if answered and answered > ok and ok + pending < need:
            _ru_api_fails = 0                     # уже не набрать нужное число — отбрасываем
            return False
        if pending == 0 and answered:             # ответили все
            _ru_api_fails = 0
            return bool(passed)
        if time.monotonic() >= deadline:
            break
        await asyncio.sleep(RU_POLL_EVERY)

    if passed is None:
        _ru_api_failed()
        return None
    _ru_api_fails = 0
    return bool(passed)


def _ru_note(hostport, res):
    """Средний RU-пинг (мс) по ответившим узлам — оценка «спасённых» конфигов."""
    ts = []
    for val in (res or {}).values():
        try:
            item = val[0]
            if isinstance(item, dict) and "time" in item and "error" not in item:
                ts.append(float(item["time"]) * 1000)
        except Exception:
            continue
    if ts:
        _ru_ms[hostport] = sum(ts) / len(ts)


def _hostport_of(config):
    hp = get_host_port(config)
    if not hp:
        return None
    host, port = hp
    return f"[{host}]:{port}" if ":" in host else f"{host}:{port}"


def _endpoints(configs):
    out = set()
    for c in configs:
        hp = get_host_port(c)
        if hp:
            out.add((_dns_cache.get(hp[0]) or hp[0], hp[1]))
    return out


async def ru_rescue(session, failed):
    """Не ответившие из США по TCP -> проверка с российских узлов. Возвращает [(config, балл)]."""
    global _ru_nodes
    if not (RU_RESCUE and failed):
        return []
    _ru_nodes = await ru_load_nodes(session)
    if not _ru_nodes:
        print("[!] check-host.net: российские узлы недоступны — «только для РФ» не проверить")
        return []
    cands = [c for c in failed if not c.startswith(HY2_SCHEMES) and _hostport_of(c)]
    cands.sort(key=lambda c: not is_lte(c))          # сначала подходящие под белые списки (📶)
    cands = cands[:RU_RESCUE_MAX]
    sem = asyncio.Semaphore(RU_CHECK_CONCURRENCY)
    out = []

    async def one(c):
        hostport = _hostport_of(c)
        async with sem:
            if _ru_api_dead:
                return
            ok = await ru_tcp_check(session, hostport, RU_RESCUE_MIN_OK)
        if ok:
            if RU_MAX_TCP_MS and _ru_ms.get(hostport, 0.0) > RU_MAX_TCP_MS:
                _reject("медленный TCP из РФ (RU_MAX_TCP_MS)")
                return
            _rescued.add(c)
            out.append((c, RU_RESCUE_BASE_MS + _ru_ms.get(hostport, 0.0)))

    await asyncio.gather(*(one(c) for c in cands))

    if RU_RESCUE_RECHECK and out and not _ru_api_dead:
        await asyncio.sleep(RU_RESCUE_RECHECK_PAUSE)
        keep = []

        async def again(item):
            c, _score = item
            hostport = _hostport_of(c)
            async with sem:
                ok = await ru_tcp_check(session, hostport, RU_RESCUE_MIN_OK)
            if ok is None or ok:                    # None — API не ответил, не наказываем
                keep.append(item)
            else:
                _rescued.discard(c)
                _reject("«только для РФ»: не прошёл повторную проверку")

        await asyncio.gather(*(again(it) for it in out))
        out = [it for it in out if it in keep]
    print(f"    [{elapsed()}] «только для РФ»: проверено {len(cands)}, доступны с российских узлов {len(out)}")
    return out


def rank_score(config, latency):
    """Балл для сортировки внутри страны: пинг из США + RU-пинг × вес (ближе к РФ = выше).
    Теги скорости (❄️/⛄/🧊) по-прежнему считаются по «чистому» latency."""
    if config in _rescued:
        return latency
    hp = _hostport_of(config)
    ru = _ru_ms.get(hp) if hp else None
    return latency + (ru * RU_SCORE_WEIGHT if ru else 0.0)


def cap_hy2(items):
    """Оставляет не более MAX_HY2 лучших hy2 (UDP из РФ часто режется, проверить его нельзя)."""
    if not MAX_HY2:
        return items
    out, n = [], 0
    for config, score in items:
        if config.startswith(HY2_SCHEMES):
            n += 1
            if n > MAX_HY2:
                _reject("лимит hy2 (MAX_HY2)")
                continue
        out.append((config, score))
    return out


def mix_rescued(verified, rescued, target, quota):
    """Проверенные + «только для РФ»: им резерв quota мест; если проверенных мало — добираем до target."""
    if not rescued:
        return verified[:target] if target else verified
    if not target:
        return verified + rescued
    n = min(len(rescued), max(quota, target - len(verified)))
    return verified[:max(0, target - n)] + rescued[:n]


# ============================================================
# ДУБЛИ ПОСЛЕ ПРОВЕРКИ: по ip:порт / выходному IP / подсети /24
# items уже отсортированы по баллу — при лимитах остаются лучшие.
# ============================================================

async def dedupe_by_ip(items):
    exit_cap = 1 if DEDUPE_BY_EXIT_IP else MAX_PER_EXIT_IP
    endpoint_cap = 1 if DEDUPE_BY_IP_PORT else MAX_PER_ENDPOINT
    if not (endpoint_cap or exit_cap or MAX_PER_SUBNET24):
        return items

    hosts = set()
    for c, _ in items:
        hp = get_host_port(c)
        if hp:
            hosts.add(hp[0])
    await asyncio.gather(*(resolve_ip(h) for h in hosts))

    endpoints, exits, subnets = Counter(), Counter(), Counter()
    result = []
    for config, latency in items:
        hp = get_host_port(config)
        ip = (_dns_cache.get(hp[0]) or hp[0]) if hp else None

        ep_key = (ip, hp[1]) if hp else None
        if endpoint_cap and ep_key and endpoints[ep_key] >= endpoint_cap:
            continue

        ex = _exit_ip.get(config)
        if exit_cap and ex and exits[ex] >= exit_cap:
            continue

        net24 = None
        if MAX_PER_SUBNET24 and ip:
            try:
                if ipaddress.ip_address(ip).version == 4:
                    net24 = ip.rsplit(".", 1)[0]
            except ValueError:
                pass
        if net24 and subnets[net24] >= MAX_PER_SUBNET24:
            continue

        if ep_key:
            endpoints[ep_key] += 1
        if ex:
            exits[ex] += 1
        if net24:
            subnets[net24] += 1
        result.append((config, latency))
    return result


# ============================================================
# ПОВТОРНАЯ ПРОВЕРКА ЛУЧШИХ (отдельным запуском ядра)
# ============================================================

_ru_pre = {}                                   # config -> Future проверки «из РФ» (стартует сразу после ядра)
_ru_st = {"checked": 0, "dropped": 0, "unknown": 0}
_ru_sem_obj = None


async def ru_eval(session, config):
    """True / False — доступен ли сервер с российских узлов (check-host). Нет ответа -> RU_FAIL_OPEN."""
    global _ru_sem_obj
    try:
        hostport = _hostport_of(config)
        if not RU_CHECK or not _ru_nodes or config.startswith(HY2_SCHEMES) or not hostport:
            return True                              # UDP / нераспознанное — не проверить
        if _ru_api_dead or _ru_st["checked"] >= RU_MAX_CHECKS:
            return True
        if _ru_sem_obj is None:
            _ru_sem_obj = asyncio.Semaphore(RU_CHECK_CONCURRENCY)
        async with _ru_sem_obj:
            res = await ru_tcp_check(session, hostport)
        _ru_st["checked"] += 1
        if res is None:
            _ru_st["unknown"] += 1
            return RU_FAIL_OPEN
        if not res:
            _ru_st["dropped"] += 1
            _reject("недоступен из РФ (check-host TCP)")
            return False
        if RU_MAX_TCP_MS and _ru_ms.get(hostport, 0.0) > RU_MAX_TCP_MS:
            _ru_st["dropped"] += 1
            _reject("медленный TCP из РФ (RU_MAX_TCP_MS)")
            return False
        return True
    except Exception:
        return RU_FAIL_OPEN


def ru_failed(config):
    f = _ru_pre.get(config)
    try:
        return bool(f and f.done() and not f.cancelled() and f.result() is False)
    except Exception:
        return False


async def confirm_best(session, items, want):
    """Повторный прогон ядра + проверка «из РФ» (параллельно). Остаются прошедшие оба."""
    global _ru_nodes
    use_ru = RU_CHECK
    if use_ru:
        if not _ru_nodes:
            _ru_nodes = await ru_load_nodes(session)
        if not _ru_nodes:
            print("[!] check-host.net: российские узлы недоступны — проверка «из РФ» пропущена")
            use_ru = False
        else:
            print(f"[i] Проверка «из РФ»: узлы {', '.join(n.split('.')[0] for n in _ru_nodes)}")

    confirmed = []
    idx = 0
    semaphore = asyncio.Semaphore(CONFIRM_CONCURRENCY)
    st = _ru_st

    async def ru_ok(config):
        if not use_ru:
            return True
        t = _ru_pre.get(config)
        if t is None:
            t = _ru_pre[config] = asyncio.ensure_future(ru_eval(session, config))
        return await t

    async def core_once(config, extras=False):
        async with semaphore:
            try:
                return await light_check(config, extras)
            except Exception:
                return None

    async def core(config):
        """CONFIRM_RUNS прогонов ядра подряд: все должны пройти. Возвращает средний балл."""
        scores = []
        for i in range(max(1, CONFIRM_RUNS)):
            if i:
                await asyncio.sleep(CONFIRM_PAUSE)   # пауза вне семафора
            lat = await core_once(config, extras=(i == max(1, CONFIRM_RUNS) - 1))
            if lat is None or lat > MAX_PING_MS:
                return None
            scores.append(lat)
        return sum(scores) / len(scores)

    async def worker(config, first_latency):
        ru, latency = await asyncio.gather(ru_ok(config), core(config))
        if ru and latency is not None and latency <= MAX_PING_MS:
            confirmed.append((config, (first_latency + latency) / 2))

    while idx < len(items) and len(confirmed) < want:
        need = want - len(confirmed)
        chunk = items[idx: idx + need + CONFIRM_SPARE]
        idx += len(chunk)
        await asyncio.gather(*(worker(c, l) for c, l in chunk))
        print(f"    [{elapsed()}] подтверждено {len(confirmed)}/{want} (просмотрено {idx}/{len(items)}; "
              f"из РФ: проверено {st['checked']}, отсеяно {st['dropped']}, неизвестно {st['unknown']})")

    confirmed.sort(key=lambda x: x[1])
    return confirmed


def interleave(a, b):
    """Чередует два списка: a1, b1, a2, b2, ..."""
    return [x for pair in itertools.zip_longest(a, b) for x in pair if x is not None]


# ============================================================
# MAIN
# ============================================================

async def main():
    global _my_ip, _ru_nodes

    try:  # вывод сразу, без буфера (важно для CI) и в UTF-8 (эмодзи в логе)
        sys.stdout.reconfigure(line_buffering=True, encoding="utf-8", errors="replace")
    except Exception:
        pass

    init_port_pool(CONCURRENCY)
    print(f"[i] Ядер параллельно: {CONCURRENCY}, одновременных стартов: {START_CONCURRENCY}")

    winter = winter_on()
    if winter:
        print("[i] ❄️ Зимний режим: названия с тегами скорости")
    if HWID_SPOOF:
        print(f"[i] HWID: {HWID[:6]}… ({HWID_MODEL}, {HWID_OS} {HWID_OS_VER})")

    hy2_enabled = CHECK_HY2 and shutil.which(SINGBOX_BINARY) is not None
    if CHECK_HY2 and not hy2_enabled:
        print(f"[!] {SINGBOX_BINARY} не найден в PATH — hy2 проверяться не будет")

    async with aiohttp.ClientSession() as session:
        # наш реальный IP (без прокси) — для проверки утечки
        try:
            _my_ip = await asyncio.wait_for(fetch_ip(session), 20)
        except Exception:
            _my_ip = None
        print(f"[i] Мой IP: {_my_ip or 'не определён (проверка совпадения с моим IP отключена)'}")

        # ---------- 1. скачиваем ВСЕ подписки ----------
        lte_task = asyncio.ensure_future(load_lte_lists(session))   # белые списки для 📶
        stage("Скачиваю подписки...")
        results = await asyncio.gather(*(fetch_source(session, u) for u in SOURCES),
                                       return_exceptions=True)

        all_configs = []
        source_of = {}
        for i, r in enumerate(results, 1):
            if isinstance(r, tuple):
                url, cfgs = r
                for c in cfgs:
                    k = dedupe_key(c)
                    source_of.setdefault(k, url)
                    if url not in _src_of[k]:
                        _src_of[k].append(url)
                all_configs.extend(cfgs)
            else:
                print(f"[!] Источник #{i}: ошибка {str(r)[:60]}")

        print(f"[i] Всего скачано: {len(all_configs)}")
        if SOURCE_MARK_ENABLED:
            print("[i] Метки источников (эмодзи в конце названия конфига):")
            for u in SOURCES:
                print(f"    {mark_of(u)} {u if len(u) <= 70 else u[:69] + '…'}")

        # ---------- 2. удаляем дубликаты ----------
        pinned = [c.strip() for c in PINNED_CONFIGS if c.strip()]
        seen = {dedupe_key(c) for c in pinned if "://" in c}

        unique = []
        for c in all_configs:
            k = dedupe_key(c)
            if k in seen:
                continue
            seen.add(k)
            unique.append(c)

        print(f"[i] После удаления дубликатов: {len(unique)}")

        if not SS_PLAIN_ALLOWED:                     # голый Shadowsocks в РФ режется по сигнатуре
            kept, ss_n = [], 0
            for c in unique:
                if is_plain_ss(c):
                    ss_n += 1
                    _reject("голый Shadowsocks (в РФ режется по сигнатуре)")
                    continue
                kept.append(c)
            unique = kept
            print(f"[i] Голый Shadowsocks: убрано {ss_n}; осталось {len(unique)}")

        before_res = len(unique)
        unique = await dedupe_resolved(unique)
        if len(unique) != before_res:
            print(f"[i] Дубли по реальному IP: -{before_res - len(unique)} (осталось {len(unique)})")

        # Cheburcheck: реестр РКН / заблокированные CDN — до тяжёлой проверки (экономит время)
        if CHEBUR_CHECK and await load_cheburcheck(session):
            unique = await cheburcheck_filter(unique)

        xray_cands = [c for c in unique if c.startswith(XRAY_SUPPORTED)]
        hy2_cands = [c for c in unique if c.startswith(HY2_SCHEMES)] if hy2_enabled else []
        skipped = len(unique) - len(xray_cands) - len(hy2_cands)
        if skipped:
            what = "tuic/ssr" if hy2_enabled else "hy2/tuic/ssr"
            print(f"[i] Без проверки ({what}): {skipped}")

        if not xray_cands and not hy2_cands:
            print("[x] Нет конфигов для проверки.")
            return

        stats = {}

        def count(config, ok):
            s = stats.setdefault(source_of.get(dedupe_key(config)), [0, 0])
            s[0] += 1
            if not ok:
                s[1] += 1

        def uncount(config):          # конфиг «спасён» проверкой из РФ — не считаем нерабочим
            s = stats.get(source_of.get(dedupe_key(config)))
            if s:
                s[1] = max(0, s[1] - 1)

        # ---------- 3. быстрая TCP-проверка (кроме hy2) ----------
        alive = []
        tcp_failed = []
        rescue_task = None
        if xray_cands:
            stage(f"TCP: проверяю {len(xray_cands)}...")
            alive = await tcp_filter(xray_cands)
            alive_set = {c for c, _ in alive}
            for c in xray_cands:
                if c not in alive_set:
                    count(c, False)
                    tcp_failed.append(c)
            print(f"[i] TCP ок: {len(alive)} из {len(xray_cands)}")
            if RU_RESCUE and tcp_failed:
                await lte_task                               # белые списки нужны для порядка проверки
                print(f"[i] Не ответили из США: {len(tcp_failed)} — проверю с российских узлов "
                      f"(вдруг открыты только для РФ), параллельно с основной проверкой")
                rescue_task = asyncio.ensure_future(ru_rescue(session, tcp_failed))

        alive.sort(key=lambda x: x[1])
        tcp_ok = [c for c, _ in alive]

        if hy2_cands:
            print(f"[i] Hy2 (UDP, без TCP-проверки): {len(hy2_cands)}")

        candidates = interleave(tcp_ok, hy2_cands)
        if not candidates and not rescue_task:
            print("[x] Ни один сервер не ответил по TCP.")
            return

        # ---------- 3.1 реальная проверка ----------
        stage(f"Реальная проверка: {len(candidates)} "
              f"(xray: {len(tcp_ok)}, hy2: {len(hy2_cands)})...")
        if RU_CHECK and not _ru_nodes:
            _ru_nodes = await ru_load_nodes(session)      # check-host идёт параллельно с проверкой ядром
            if _ru_nodes:
                print(f"[i] Проверка «из РФ» идёт параллельно: узлы {', '.join(n.split('.')[0] for n in _ru_nodes)}")
        working, failed = await check_all(candidates, session)
        if _core_errs:
            print("[i] Примеры ошибок ядра при старте:")
            for _k, _what, _msg in _core_errs:
                print(f"    {_what}: {_msg}")
        for c, _ in working:
            count(c, True)
        for c in failed:
            count(c, False)
        hy2_ok = sum(1 for c, _ in working if c.startswith(HY2_SCHEMES))
        print(f"[✓] Рабочих: {len(working)} (из них hy2: {hy2_ok})")

        rescued = []
        if rescue_task:
            rescued = await rescue_task
            for c, _ in rescued:
                uncount(c)
            print(f"[✓] «Только для РФ» (доступны с российских узлов): {len(rescued)}")

        if not working and not rescued:
            print("[x] Рабочих конфигов нет.")
            if _fail:
                print("\n[i] Причины отказов:")
                for reason, n in _fail.most_common():
                    print(f"    {n:>5}  {reason}")
            return

        # ---------- 4. по баллу, (опц.) без дублей, повторная проверка ----------
        working.sort(key=lambda x: x[1])

        if _ru_pre:                                    # check-host уже считался в фоне — дожидаемся и отсеиваем
            await asyncio.gather(*_ru_pre.values(), return_exceptions=True)
            n0 = len(working)
            working = [(c, sc) for c, sc in working if not ru_failed(c)]
            print(f"[i] Недоступны из РФ (check-host): {n0 - len(working)}; осталось {len(working)}")

        before = len(working)
        working = await dedupe_by_ip(working)
        if before != len(working):
            print(f"[i] Убрал дубли: {before - len(working)} (осталось {len(working)})")
        working = cap_hy2(working)

        if CONFIRM_BEST:
            want = (TARGET_COUNT * (2 if MAX_PER_COUNTRY else 1)) if TARGET_COUNT else len(working)
            stage("Повторная проверка лучших...")
            selected = await confirm_best(session, working, want)
        else:
            selected = working
        if rescued:
            rescued.sort(key=lambda x: x[1])
            rescued = await dedupe_by_ip(rescued)
        if TARGET_COUNT and not MAX_PER_COUNTRY:
            selected = mix_rescued(selected, rescued, TARGET_COUNT, RU_RESCUE_QUOTA)
        else:
            selected = selected + rescued
        print(f"[i] После повторной проверки: {len(selected)} "
              f"(из них «только для РФ»: {sum(1 for c, _ in selected if c in _rescued)})")

        if not selected:
            print("[x] После повторной проверки рабочих не осталось.")
            return

        # ---------- 5. гео ВХОДА: для каскадов и как запасная страна ----------
        entry_ip = {}
        need_entry = [c for c, _ in selected if DETECT_CASCADE or LTE_TAG_ENABLED or c not in EXIT_GEO]
        hosts = {get_host_port(c)[0] for c in need_entry if get_host_port(c)}
        await asyncio.gather(*(resolve_ip(h) for h in hosts))
        for c in need_entry:
            hp = get_host_port(c)
            if hp and _dns_cache.get(hp[0]):
                entry_ip[c] = _dns_cache[hp[0]]

        entry_geo = {}
        if entry_ip:
            stage(f"Гео входа (для каскадов): {len(set(entry_ip.values()))} IP...")
            entry_geo = await entry_geo_batch(session, entry_ip.values())

        await lte_task                                  # белые списки для 📶
        print("\n[i] Определяю страны (по реальному выходному IP) и отбираю...")
        per_country = defaultdict(int)
        items = []
        cascades = 0
        gemini_n = 0
        yt_n = 0

        for config, latency in selected:
            if TARGET_COUNT and len(items) >= TARGET_COUNT:
                break

            info = EXIT_GEO.get(config)
            exit_ip = None
            if info:
                code, name, exit_ip = info
            else:
                code = None
                eg = entry_geo.get(entry_ip.get(config))
                if eg:
                    code = eg[0]
                name = make_geo_name(code, None) if code else None

            limit_key = code or "??"
            if MAX_PER_COUNTRY and per_country[limit_key] >= MAX_PER_COUNTRY:
                continue
            per_country[limit_key] += 1

            final_name = name or "🌐 Неизвестно"

            # каскад (как в ЧС): страна ВХОДА ≠ страна выхода, вход не за CDN
            # -> «{флаг входа} -> {флаг выхода} Страна — Город»
            ip = entry_ip.get(config)
            if DETECT_CASCADE and info and code and ip:
                eg = entry_geo.get(ip)
                if eg and ip != exit_ip and eg[0] != code.upper() \
                        and not any(w in eg[1] for w in CDN_WORDS):
                    final_name = f"{get_country_flag(eg[0])} -> {final_name}"
                    cascades += 1

            if winter:
                final_name += f" {winter_tag(latency)}"
            if LTE_TAG_ENABLED and is_lte(config, ip):
                final_name += f" {LTE_TAG}"             # 📶 белые списки

            # 📺 YouTube без рекламы (и скорость не ниже порога)
            if YT_NOADS_CHECK and _yt_noads.get(config) \
                    and speed_value(_speed.get(config, 0)) >= YT_NOADS_MIN_SPEED:
                final_name += f" {YT_NOADS_TAG}"
                yt_n += 1

            # Gemini
            if GEMINI_CHECK and _gemini.get(config):
                final_name += f" {GEMINI_TAG}"
                gemini_n += 1
            if SOURCE_MARK_ENABLED:
                tag = source_tag(config)
                if tag:
                    final_name += f" {tag}"                 # источник
            if SPEED_TAG_ENABLED:
                sp = speed_text(config)
                if sp:
                    final_name += f" {sp}"                  # скорость числом — в самом конце

            country_key = get_country_name(code) if code else "я_Неизвестно"
            items.append((country_key, rank_score(config, latency), rename_config(config, final_name)))

            if len(items) % 100 == 0:
                print(f"    отобрано {len(items)}/{TARGET_COUNT or '∞'}")

        print(f"[i] Отобрано: {len(items)} (стран: {len(per_country)}, "
              f"каскадов: {cascades}, Gemini {GEMINI_TAG}: {gemini_n}, YouTube без рекламы {YT_NOADS_TAG}: {yt_n}, "
              f"со скоростью: {sum(1 for c, _ in selected if c in _speed)})")
        if _gem_diag:
            print(f"[i] Проверка Gemini {GEMINI_TAG} (по всем проверенным конфигам):")
            for why, n in _gem_diag.most_common():
                print(f"    {n:>5}  {why}")

        items.sort(key=lambda x: (x[0], x[1]))
        renamed = [line for _, _, line in items]

    # ---------- 6. сохраняем ----------
    header = winter_header(pinned) if winter else pinned
    final_list = header + renamed

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text("\n".join(final_list) + "\n", encoding="utf-8")

    print()
    print_stage_times()
    print(f"[✓] Готово за {elapsed()}: {len(final_list)} (закр. {len(pinned)} + {len(renamed)})")
    print(f"[✓] Файл: {OUTPUT_FILE}")

    print("\n[i] Распределение по странам:")
    for code, n in sorted(per_country.items(), key=lambda kv: kv[1], reverse=True):
        flag = get_country_flag(code) if code != "??" else "🌐"
        name = get_country_name(code) if code != "??" else "Неизвестно"
        print(f"    {flag} {name:<20} {n:>4}")

    # ---------- 7. почему отсеивались ----------
    if _fail:
        print("\n[i] Причины отказов (подсказка, какой порог ослабить):")
        for reason, n in _fail.most_common():
            print(f"    {n:>5}  {reason}")

    if _soft:
        print("\n[i] Мягкие замечания у прошедших проверку (не отсев, а штраф к баллу):")
        for reason, n in _soft.most_common():
            print(f"    {n:>5}  {reason}")

    # ---------- 8. где больше всего нерабочих ----------
    rows = [(url, tested, bad) for url, (tested, bad) in stats.items() if url and tested]
    if rows:
        rows.sort(key=lambda r: r[2], reverse=True)
        print("\n[i] Нерабочих по источникам:")
        for n, (url, tested, bad) in enumerate(rows):
            icon = "🥴" if n == 0 else "  "
            print(f"{icon} {mark_of(url)} {short_name(url)}: {bad}/{tested} ({bad * 100 // tested}%)")
        top_url, top_tested, top_bad = rows[0]
        print(f"\n[!] Больше всего нерабочих: {mark_of(top_url)} {short_name(top_url)} ({top_bad} из {top_tested})")

    write_step_summary([
        "### PizdukVPN Миксер ❄️",
        f"- Время: **{elapsed()}**",
        f"- В подписке: **{len(renamed)}** (закреплённых {len(pinned)})",
        f"- Стран: {len(per_country)}, каскадов: {cascades}, Gemini {GEMINI_TAG}: {gemini_n}, YouTube без рекламы {YT_NOADS_TAG}: {yt_n}",
    ] + [f"- {n} × {reason}" for reason, n in _fail.most_common(5)])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[!] Остановлено.")
