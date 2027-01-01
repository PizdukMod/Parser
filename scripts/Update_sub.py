#!/usr/bin/env python3
# PizdukVPN «ЧС» ❄️

import asyncio
import aiohttp
import aiohttp_socks
import base64
import datetime
import hashlib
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
# ИСТОЧНИКИ — НЕ МЕНЯТЬ
# ============================================================

SOURCES = [
    "https://sub.safecdn.eu.cc/sub",
    "https://raw.githubusercontent.com/Buffetbarko/Universal-Proxy-Config-Parser-/main/whitelist_vpn.txt",
    "https://github.com/Remiuc0ff/vpn-hiddifycode/raw/refs/heads/main/allhiddifyvpn",
    "https://gidroksi.fun/free",
    "https://bit.ly/4AoghTE",
    "https://clck.ru/3VbV3Z",
    "https://sub.krepost-vpn.shop/dqPQ6ztCCftZsteV",
    "https://raw.githubusercontent.com/iseeyoou26-wq/CryNet-SysTems-VPN-vless/main/subscriptions/vless_all.txt",
    "https://pozor.bond/sub/h4hzbsee53be", #улитка
]

# Источники с датой окончания: начиная с этой даты (включительно) источник пропускается САМ, список SOURCES
# править не нужно. Эмодзи-метки остальных источников при этом не «прыгают» (считаются по полному списку).
# Пустой словарь = отключить. Формат даты: ГГГГ-ММ-ДД.
SOURCE_EXPIRES = {
    # "url":"2027-01-10",
}
ALL_SOURCES = list(SOURCES)

# Доверенные источники: берутся мимо всех фильтров и проверки ядром.
#   "all" — берём всё без проверки;  "tcp" — только те, чей сервер отвечает по TCP (hy2 — без проверки).
# Убрать источник из этого словаря = снова проверять его полностью.
TRUSTED_SOURCES = {
    "https://clck.ru/3VbV3Z": "all",
    "https://raw.githubusercontent.com/iseeyoou26-wq/CryNet-SysTems-VPN-vless/main/subscriptions/vless_all.txt": "tcp",
}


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
)


def build_source_marks():
    marks = dict(SOURCE_MARKS)
    used = set(marks.values())
    for url in ALL_SOURCES + [u for u in SOURCES if u not in ALL_SOURCES]:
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


# Второй этап на «российском» раннере (необязательно): если задан CANDIDATES_URL (например,
# raw-ссылка на sub.txt, собранный первым этапом на GitHub), скрипт берёт кандидатов ТОЛЬКО оттуда
# и проверяет их уже из РФ — это единственная проверка, которая видит блокировки провайдеров.
CANDIDATES_URL = os.environ.get("CANDIDATES_URL", "").strip()
if CANDIDATES_URL:
    SOURCES = [CANDIDATES_URL]

SOURCE_MARK = build_source_marks()      # по ПОЛНОМУ списку, до удаления истёкших источников


def _source_expired(url):
    d = SOURCE_EXPIRES.get(url)
    if not d:
        return False
    try:
        return datetime.date.today() >= datetime.date.fromisoformat(str(d))
    except ValueError:
        return False


_expired_sources = [u for u in SOURCES if _source_expired(u)]
if _expired_sources:
    SOURCES = [u for u in SOURCES if u not in _expired_sources]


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
# ЗАКРЕПЛЁННЫЕ КОНФИГИ — добавляются в начало БЕЗ проверки
# ============================================================

PINNED_CONFIGS = [
    "#profile-title: PizdukVPN ❄️",
    "#announce: base64: 8J+YjiDQotC10LvQtdCz0YDQsNC8INC60LDQvdCw0Ls6IEBQaXpNb2Twn5iNCvCfpbPQkNCy0YLQvtC+0LHQvdC+0LLQu9C10L3QuNC1INC60LDQttC00YvQtSA2INGH0LDRgdC+0LLwn6Sv",
    "#profile-web-page-url: t.me/PizMod",
    "#support-url: t.me/Harachok",
    "#profile-update-interval: 6",
    "vless://01717139-0d84-43c7-943e-11e57c477eb0@welcome.klikvps.ru:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=welcome.klikvps.ru&fp=qq&security=reality&pbk=m6X2_QbKUWAY1tIMWDJoqauPMTFG7FudYL4hG2sp7XU&sid=b878ae6472188818#%F0%9F%87%B3%F0%9F%87%B1%20%D0%A2%D0%B5%D0%BB%D0%B5%D0%B3%D1%80%D0%B0%D0%BC%20%E2%9D%84%EF%B8%8F%20%28telegram-only%29%20",
    "vless://844c9487-184d-4074-aae2-3f16f529f99a@185.35.139.219:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=cli3223.pl1-gkvut.vpvr4ib84nuv6hdkt.ru&fp=firefox&security=reality&pbk=Zqg1MicchommJE9akSpQCxGgRvDRLExZBODRZHHkRAs&sid=81fe0887e987b7db#%F0%9F%87%B3%F0%9F%87%B1%20%D0%9D%D0%B8%D0%B4%D0%B5%D1%80%D0%BB%D0%B0%D0%BD%D0%B4%D1%8B%20%E2%9A%A1%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96",
    "vless://8e45bf00-1479-42fc-93b4-2afea7940557@62.182.192.247:443/?type=tcp&encryption=mlkem768x25519plus.native.0rtt.5aFMniGkPGUo2jclhSpL1uI5_MaiQumT1JZkn0BcggTMXYFhtCpzeThk_JyLcNeZrlEBuuZ3OtWNcbKBfAmUzwd8aNWAJFDFUEOqzhMKXpS8K0l0yiFjnUq-8PpL43RC5WiHRUcR5caYMyybEdR4F-KIaMGsQHCFNRmy6hyYT_pTmQQcJhDHsWaA8Xa4LWJ072NUx8uPE4EU4DSnJ7aXOqQjPCKv1jlDM9wCU_Kf0bZoLmEc8YOkuQuEmADBAJift2kGVpp2snbE8QtyEfMJF1ICtSy1emi6UqyunXOsZYFV-dKjgRCdeyiwoMwzORZDdQFVrxbIt7LO3yFMU5RDRonLQ0pY_UVoc5R_KaE8JHWgObgGviCUhoEtUXOnNAsNV0d4vunCkvgzT0CwiBq1mlYW3nIlXgkMiJos6iN5qgPEL0cgwEd67eq2RnI9pBCZA_OCaENBLmlDlyWaLiFYuQgkKqlXawIz_0W32_wJgMpbEOer6KZRRWqc-2lVBKIdIexEIJeBkIAQRHo4_NJSfPGDRfmZLhWv5FOOOTYZ1sZq7RjJqEBw8Ko-MgWKgvcQuRtphiiqDcQSROoFGWh0EWKxoNPHTzQeiBVQAixRPXSHeLmnHzOM4QFq-tmDpMYx2fZ7hRqefxopaju9iiYR_FF0mkgHnfKH9id9VrBcdYguUVEyX1VINNdwk7YPghcKlvV60BAsLfOv7JyofMBT6psqsUKyUmSdCjaW3dhLbusSEiYYDnGBwoMNsVm6zsXARpSYMLPIYztHPGZi8xSHqTQZR-pyx3CHrhumiya-adkNRwIAW-Q9J7N9-ducilJoFUEazjgATNFfkSODBKudT4tU8UB7gDR5okwSYeWS2OOnMJczCiY_dptWoHOH1KGQHVCCYke2lBwWOJMppXLIqLYmUdYBR1V_vYPNVsQN1Kl_-LhRkOssGqTEERoKjtV0GaUTh7OwLrlYi9x6u2gZSDmgGZk9U-CoQ-ULkGK9VzpmjkmJkGpaYHakQkweNWQQW8Jx8DrLF1wV_adS39lyRiYlh5ExFTuNzOlEd8i4G5IW7rorT_AcvwGZvlY-zHKioKq1yARvVhgStMU3EZdxA-Ueg5eAkafIloC0Uax4QrycG9HE19l4iSUhepgAvBTH60lXpdAZgiVgA_JB_tRxiySg0yIcnRuKoyGngXF7P0N-aceN_dE8ryCQtrUpR1hTTgyZFdorGEHDgnvOJUrJ0eaUq-x5ZNkHzqTDXhIIvSy_4otzmmqj2piREgybMeRwt7wTIZuJ87wxhVR4BjVb0NkBALB10opvo8xYMBcgNdwyPTFP6YSX_JkFB3xkaazKYFdZc3oXQ5ZSGuAHDKom3alZhWlzxut1OhzLpokCIYJT5ltuL3oGd4GHBtTEp0laD-TNDdNtGDpjOnuZjflep5GnXJFMMcqHWUxPihGpnmaEGKMAllg790fNVfVlXLK_o_x3h-wIkcXHvttHmfWOngIYvttfhdxhMHlPQjLC33Jhj7tJjXhxkYQLptYMaiE213fl_HmLHlbnYAadAe6LdBIiaTrSSuvtS3AxByJZsO0&flow=xtls-rprx-vision&security=tls&sni=se.sk33t.lol&alpn=h2&fp=chrome#%F0%9F%87%B8%F0%9F%87%AA%20%D0%A8%D0%B2%D0%B5%D1%86%D0%B8%D1%8F%20%E2%9A%A1%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96",
    "hy2://8e45bf00-1479-42fc-93b4-2afea7940557@62.182.192.247:443/?hop_interval=10&sni=se.sk33t.lol#🇸🇪 Швеция hy2 ⚡ YT 📺 AI🤖",
    "hy2://aa1277571258a76e3274aa6bb30e38aa@48.102.166.185:443/?hop_interval=10&obfs=salamander&obfs-password=da46afcd70aee39439c6bfdafa387235#🇸🇪 Швеция hy2 ⚡ Youtube 📺",
    "vless://daf31a20-feac-44f0-828b-385e0390fdf3@66.81.247.6:2096/?type=ws&encryption=none&flow=&path=%2F&security=tls&sni=dzpwoD64brKn.iw832H37y4.wOrKERS.dev&fp=chrome#%F0%9F%87%AA%F0%9F%87%BA%20%F0%9F%8E%AE%20%D0%90%D0%B2%D1%82%D0%BE%20%E2%9A%A1%20Youtube%20%F0%9F%93%BA",
    "vless://bd935b80-fbcf-4c71-b3bb-f3a56081624b@025d61g.de36.garnetvale.icu:443/?type=grpc&encryption=none&flow=&serviceName=03adf11822f1&sni=025d61g.de36.garnetvale.icu&fp=firefox&security=reality&pbk=VS3MppXjMOf_LKoXVAV-qxG87HVVz4LNktE-x3f6wgg&sid=55ae2cde1ae1588c#%F0%9F%87%A9%F0%9F%87%AA%20DE%20%F0%9F%90%8C%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96%20Bvpn",
    "vless://bd935b80-fbcf-4c71-b3bb-f3a56081624b@e8a4fat.de36.garnetvale.icu:443/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=e8a4fat.de36.garnetvale.icu&fp=firefox&security=reality&pbk=SOVbXd7wgZc7eJ26XVJHHs0SL60TsJLkBk3T_i5rJTA&sid=733489ff15cccdc3#%F0%9F%87%A9%F0%9F%87%AA%20DE%20%F0%9F%90%8C%20YT%20%F0%9F%93%BA%20AI%F0%9F%A4%96%20Bvpn",
    "vless://008a610f-71bd-4e5c-b5c8-a4ca39eca542@89.185.85.140:2066/?type=tcp&encryption=none&flow=xtls-rprx-vision&sni=google.com&fp=firefox&security=reality&pbk=98SdO4vW2YRyfbRClo0GRFXV8yx_Prq-0BK--My5QCY&sid=1b2a3f#%F0%9F%87%A9%F0%9F%87%AA%20%D0%93%D0%B5%D1%80%D0%BC%D0%B0%D0%BD%D0%B8%D1%8F%20%E2%9A%A1%20Gemini%20%F0%9F%A4%96",
    "vless://3772d35b-4edb-4321-ba4f-f1cad0a36ad6@d1.mikiserver.com:443/?type=ws&encryption=none&flow=&host=client.tarazgaran.ir&path=%2Fwp-admin.php%3Fed%3D2083&security=tls&sni=client.tarazgaran.ir&alpn=http%2F1.1&fp=firefox#%F0%9F%87%A9%F0%9F%87%AA%20%D0%93%D0%B5%D1%80%D0%BC%D0%B0%D0%BD%D0%B8%D1%8F%20Gemini%20%F0%9F%A4%96",
    "vless://f8d52ece-fad4-478d-875d-df6eed3befa7@r8.pythonmakemigreat.wiki:443/?type=xhttp&encryption=none&flow=&path=%2F&mode=packet-up&extra=%7B%0A%20%20%22xPaddingBytes%22%3A%20%22100-500%22%2C%0A%20%20%22scMaxEachPostBytes%22%3A%20%22500000-1000000%22%2C%0A%20%20%22scMinPostsIntervalMs%22%3A%20%2220-40%22%2C%0A%20%20%22scMaxBufferedPosts%22%3A%2010%2C%0A%20%20%22xmux%22%3A%20%7B%0A%20%20%20%20%22maxConnections%22%3A%20%223%22%0A%20%20%7D%0A%7D&sni=cdn.study.golangwikito.cfd&fp=edge&security=reality&pbk=QrNs0ew7snHqLfpVXS9RAhlRzgAzzGZK9fXmDcx9xHI&sid=#%F0%9F%87%A9%F0%9F%87%AA%20%D0%93%D0%B5%D1%80%D0%BC%D0%B0%D0%BD%D0%B8%D1%8F%20%F0%9F%90%8C%20Gemini%20%F0%9F%A4%96",
    "amneziawg://W0ludGVyZmFjZV0KQWRkcmVzcyA9IDE3Mi4xNi4wLjIvMzIKQWRkcmVzcyA9IDI2MDY6NDcwMDoxMTA6ODYzYjoxYzk1OjMyYjc6MzQ3NDo4MWI3LzEyOApQcml2YXRlS2V5ID0gWU9YMmp5UVhEWjRHc3doRUVpTkt1U1lER0lyMmZpZjBNZ2dzYnU4VkdVST0KTVRVID0gMTI4MApKYyA9IDYKSm1pbiA9IDEwCkptYXggPSA1MApIMSA9IDEKSDIgPSAyCkgzID0gMwpINCA9IDQKSTEgPSA8YiAweGMxMDAwMDAwMDExNDM2NzA5NmJiMGZiM2Y1OGYzYTNmYjhhYWFjZDYxZDYzYTFjOGE0MGUxNGY3Mzc0YjhhNjJkY2NiYTY0MzE3MTZjM2FiZjZmNWFmYmNmYjM5YmQwMDgwMDAwNDdjMzJlMjY4NTY3YzY1MmU2ZjRkYjU4YmZmNzU5YmM4YzVhYWNhMTgzYjg3Y2I0ZDIyOTM4ZmU3ZDhkY2EyMmE2NzlhNzllNGQ5ZWU2MmU0YmJiM2EzODBkZDc4ZDRlOGU0OGYyNmIzOGExZDQyZDc2YjM3MWE1YTlhMDQ0NDgyN2E2OWQxYWI1ODcyYTg1NzQ5ZjY1YTQxMDRlOTMxNzQwYjRkYzFlMmRkNzc3MzNmYzdmYWM0ZjkzMDExY2Q2MjJmMmJiNDdlODVmNzE5OTJlMmQ1ODVmOGRjNzY1YTdhMTJkZGViODc5NzQ2YTI2NzM5M2FkMDIzZDI2N2M0YmQ3OWYyNTg3MDNlMjczNDUxNTUyNjhiZDNjYzA1MDZlYmQ3MmUyZTNjNmI1YjBmMDA1Mjk5Y2Q5NGI2N2RkYWJlMzAzODljNGY5YjVjMmQ1MTJkY2MyOThjMTRmMTRlOWI3ZjkzMWUxZGMzOTc5MjZjMzFmYmI3Y2ViZmM2NjgzNDljMjE4NjcyNTAxMDMxZWNjZTE1MWQ0Y2IwM2M0YzY2MGI2YzZmZTc3NTRlNzU0NDZjZDdkZTA5YThjODEwMzBjNWY2ZmIzNzcyMDNmNTUxODY0ZjNkODNlMjdkZTdiODY0OTk3MzZjYmJiNTQ5YjJmMzdmNDM2ZGIxY2FlMGE0ZWEzOTkzMGYwNTM0YWFjZGQxZTM1MzRiYzg3ODc3ZTJhZmFiZTk1OWNlZDI2MWYyMjhkNjM2MmU2ZmQyNzdjODhjMzEyZDk2NmM4YjlmNjdlNGE5MmU3NTc3NzNkYjBiMDg2MmZiODEwOGQxZDhmYTI2MmE0MGExYjQxNzE5NjFmMDcwNGM4YmEzMTRkYTI0ODJhYzhlZDliZDI4ZDRiNTBmNzQzMmQ4OWZkODAwYzI1YTUwYzVlMmY1YzA3MTA1NDRmZWY1MjczNDAxMTE2YWEwNTcyMzY2ZDhlNDlhZDc1OGZjYjI5ZTZhOTI5MTJlNjQ0ZGJlMjI3YzI0N2NiMzQxN2VhYmZhYjJkYjE2Nzk2YjJmYmE0MjBkZTNiMWRjOTRlODM2MWYxZjMyNGEzMzFkZGFmMWU2MjY1NTMxMzg4NjA3NTdmZDBiZjY4NzU2NjEwOGI3N2I3MGZiOWY4Zjg5NjJlY2E1OTljNGE3MGVkMzczNjY2OTYxYThjYjUwNmI5Njc1NmQ5ZTI4Yjk0MTIyYjIwZjE2YjU0ZjExOGMwZTYwM2NlMGI4MzFlZmVhNjE0YWQ4MzZkZjZjZjlhZmZiZGQwOTU5NjQxMjU0NzQ5Njk2N2RhNzU4Y2VjOTA4MDI5NWQ4NTNiMDg2MTY3MGI3MWQ5YWJkZTBkNTYyYjFhNmRlODI3ODJhNWIwYzE0ZDI5N2YyNzI4M2E4OTVhYmM4ODlhNWY2NzAzZjBlNmViOTVmNjdiMmRhNDVmMTUwZDBkOGFiODA1NjEyZDU3MGMyZDVjYjY5OTdhYzNhNzc1NjIyNmMyZjVjODk4MmZmYmQ0ODBjNTAwNGIwNjYwYTNjOTQ2ODk0NWVmZGU5MDg2NDAxOWEyYjUxOTQ1ODcyNGI1NWQ3NjZlMTZiMGRhMjVjMDU1N2MwMWYzYzExZGRlYjAyNGI2MmUzMDM2NDBlMTdmZGQ1N2RlZGIzYWViNGEyYzFiN2M5MzA1OWY5YzFkNzExOGQ3N2NhYWMxY2QwZjY1NTZlNDZjYmM5OTFjMWJiMTY5NzAyNzNkZWE4MzNkMDFlNTA5MGQwNjFhMGM2ZDI1YWYyNDE1Y2QyODc4YWY5N2Y2ZDBlN2YxZjkzNjI0N2IzOTRlY2I5YmQ0ODRkYTZiZTkzNmRlZTliMGI5MmRjOTAxMDFhMWI0Mjk1ZTk3YTk3NzJmMjI2M2ViMDk0MzE5OTVhYTE3M2RmNGNhMmFiZDY4N2Q4NzcwNmYwZjkzZWFhNWUxM2NiZTNiNTc0ZmEzY2ZlOTQ1MDJhY2UyNTI2NTc3OGRhNjk2MGQ1NjEzODE3NjljMjRlMGNiZDdhYWM3M2MxNmY5NWFlNzRmZjdlYzM4MTI0ZjdjNzIyYjljYjE1MWQ0YjY4NDEzNDNmMjliZThmMzUxNDVlMWIyNzAyMTA1NjgyMGZlZDc3MDAzZGY4NTU0YjQxNTU3MTZjOGNmNjA0OWVmNWUzMTg0ODE0NjBhOGNlM2JlN2M3YmZhYzY5NTI1NWJlODRkYzQ5MWMxOWU5ZGVkYzQ0OWRkMzQ3MTcyOGNkMmEzZWU1MTMyNGNjYjNlZWYxMjFlM2UwOGY4ZTE4ZjAwMDZlYTg5NTczNzFkOWYyZjczOWYwYjg5ZTRkYjExZTVjNjQzMGFkYTYxNTcyZTU4OTUxOWZiYWQ0NDk4YjQ2MGNlNmU0NDA3ZmMyZDhmMmRkNDI5M2E1MGEwY2I4ZmNhYWYzNWNkOWE4Y2MwOTdlMzYwM2ZiZmEwOGQ5MDM2ZjUyYjNlN2ZjY2UxMWI4M2FkMjhhNGFjMTJkYmEwMzk1YTBjYzg3MWNlZmQxYTI4NTZmZmZiM2YyOGQ4MmNlMzVjZjgwNTc5OTc0Nzc4YmFiMTNkOWIzNTc4ZDhjNzVhMmQxOTYwODdhMmNkNDM5YWZmMmJiMzNmMmRiMjRhYzE3NWZmZjRlZDkxZDM2YTRjZGJmYWYzZjgzMDc0ZjAzODk0ZWE0MGYxNzAzNDYyOTg5MGRhM2VmZGJiNDExNDFiMzgzNjhhYjUzMjIwOWI2OWYwNTdkZGM1NTljMTliYzhhZTYyYmYzZmQ1NjRjOWEzNWQ5YTgzZDE0YTk1ODM0YTkyYmFlNmQ5YTI5YWU1ZThlY2UwNzkxMGQxNjQzM2U0YzYyMzBjOWJkN2Q2OGI0N2RlMGRlOTg0Mzk4OGFmNmRjODhiNTMwMTgyMDQ0M2JkNGQwNTM3Nzc4YmY2YjRjMWRkMDY3ZmNmMTRiODEwMTVmMmE2N2M3ZjJhMjhmOWNiN2UwNjg0ZDNjYjRiMWMyNGQ5YjM0MzEyMmEwODY2MTFiNDg5NTMyZjFjM2EyNjc3OWRhMTcwNmM2NzU5ZDk2ZDhhYj4KUmFuZG9tVHJhaWxlcnMgPSBvbgpEaXNhYmxlQ29va2llcyA9IG9uCgpbUGVlcl0KUHVibGljS2V5ID0gYm1YT0MrRjFGeEVNRjlkeWlLMkg1LzFTVXR6SDBKdVZvNTFoMndQZmd5bz0KRW5kcG9pbnQgPSAxNjIuMTU5LjE5NS4xOjUwMApBbGxvd2VkSVBzID0gMC4wLjAuMC8wLCA6Oi8wCg#🇷🇺 Россия ⚡ YT 📺 awg 3.1",
    "amneziawg://W0ludGVyZmFjZV0KQWRkcmVzcyA9IDE3Mi4xNi4wLjIvMzIKQWRkcmVzcyA9IDI2MDY6NDcwMDoxMTA6OGUwYTplMTk3OmEzMDo3ZTgwOmRiZi8xMjgKUHJpdmF0ZUtleSA9IHo2NjZybWN3MU9XZnhnRjVOckgwb1dsamVCbmZDUlJoREdWeGdzWVY5YVk9Ck1UVSA9IDEyODAKSmMgPSA0CkptaW4gPSA0MApKbWF4ID0gNzAKSDEgPSAxCkgyID0gMgpIMyA9IDMKSDQgPSA0CkkxID0gPGIgMHhjNTAwMDAwMDAxMDgyNmQ4NmY2NmFkN2NlMTYzMDAwMDQ0ZDAyODE3MTFkNzcxMDY4NWExMGJhZmE0ZDI0MWZlMmM5YmYwNmIwNGQ3MGZlMDhiZjgxNzlhYmJhOTBkMGI2YTk2NjlmZThhZmFlNTYwMDkzNGMyZGE4OWJjYmQzYzU1NDY5MTQzMjNhYmU1OWUxNzk2M2QxODIxNDQ4N2MyNDM1MWE3MGY5ZTI0OWQ0NjQ4MTg3OTgyNTMwMWNkMGUyNzEyNzdkNzQ2MTgyN2YyMjM3YjZkZGZkYTdiZWNkMTQwMmFiNzUyMGM2MWJmMDAwODlmNTUzOWRlYTUwODBmMjg3OTA2ZmFhMjNjYTc5ZWQxMzliYWE5MGNhNzM2MjAzODQ3N2U5OTQ3MTk0YzJlNzI4NWU2NDliZDQwNzJmNWNhYWQ3YTA5ZTE4Y2NhYzk4YThlNWQxMjhjZWIzODkyNzRlYzRlYzgzYWQyZGY1NmM3YmNmNmYzMWFjNDY5MTVhN2Q3OTM5ODNhZjFhMDllN2MxNDg1N2VmY2Q2N2Y2NmI3YzZjN2NhZWM5YmZiOTRjZTY5ZWRhOTg0YWNmN2QwMzQxOGZmZGUyOGRmYzgzNTY0YjBmYmQ5Yzg3ZGE4MWE3YzNhN2Q5MmFlZmI5OWNlNmI4MzlmYjAzNGM2OGYzNWI1YzlhMWM2NWQxNGUxZGI1ZDg0MzEyMjRmNGZjNDZmMmZmNjU4MDVjNjlkNGU2ZmQ2M2I3OTgwYTkzOGY2MzM4YWI0ZjU3MTZiMTc3MzBlNzE4MTI4ZmQwMzAyM2NiZTY3ZThhMjMzM2E2NWI5MTM2YTFhNTQ2MDcwZjYyZTIwMmNkNjViMDAwZmE0NmQ4Yzc4MTYxZmMxM2QyMzFjMzM2MTE2YmMxM2JjYzZhZjhiMWJjZTUwNWNiNDc1NDFiMGI0ZTkyYmE5YmM2ZmMxZTMzYmU4MDhkMzljOTdkMjE3MjJjYjZkMTNhMjRhYjI0MzhjNjUyNzQ5NWJkZWQ3MTczMzM3YTk2ZGIxMGU3YzdjYjBkZmYzODU1ZGJhODA2NjVmZjVhOGYzNzFkNGQ0ZGNiOGJmYmM1ZDUxYzljODgyYjIxMzgxYzBjMThiOTVlNTM3MjEzOGE0YzIxZDUyMjU1NTI4Y2UxOTdmYmViMTZlMmQ1ODJhNDdjYzllMTliZGI1MGFjOGRmMGM4OTg0YTBiMzAyYmI2ZTMwNzZjMjY1MzJkMjY0YTczYmQzZmIxNjlkMTZiMGNlMjkwZWQxY2NiMGI3YjhmOTAzMGU2NjMxZGRlYjVmMjZjNjlhMTE1Yzg5NTM1YmRhY2IyY2U4YjQ1MmQxY2VkOWY5YTg5YzM2NTkyYmZhYmY0ZDdkMDM3ZjdlZDFhY2M4NDZlNDJhNzY0OWQyYWJlMTg4YjEwYThmM2JkNWI4NWIyMmIwNTA5Y2I0ZjVjZTBkNDM4OTVjZTUyYjRjYTEzODI4MjEwZWY2Y2Y3MWY2Y2QzYjYzNzJhNTRlZTJhNDljN2VlZTU3NmI3OWY5ZGVjNDU0N2ZlOTFmYzE1NmQ1N2FiMGNjYmZkNzI3ZWJlMGE4MjVlMjJjZTRjMWEwMDJiMTQ4NDgxZTk2NTRkYjZjZDUzYjFjMjRhNjkwNzcyZTIzZGNmNWE0YzVhNGZiOTU1YWRmYzA1MzJkN2NhMzZhYjU3NzkyOWRiNTY4NjViMWVjYjg5NjY3ZjUyODlmZjBhOTgyNGQ0YzI4MDQ1Yjk1YzA2ZWRhZTA5NDI5ZDgwZDJkMmJhZGMzMGExOWFjYmU3ZTgyYTU2YmE5OWZiM2UzMjM4ZWUxZTcyYTI0NDU5MTBiZTVkMjhiNTkzMzcxOTRiMjkyNTYyODhjM2FkMjgwOGY0MzVkZDQ2YmViZDliMGNjZDFlN2M0ZDBmOGRmODExYzgwYmFhMGQyZjZiMzUxZTc5MzMwODQ5OGJjMzBlNWRiY2FiNDA2ZTIzNzc2ZTIyZDk3Y2U0YWI1ZTk2M2QwNjc2ZTM3NmJhYTEzYWU0M2QyNWMwZDNiZWExYjQ3OThhZmFiYWRkNzg3MDk3NjhiOWRlNWRlYmE4MjE3ZDc0NGY1OTU4ZDQ0Y2FjZjQyZDdlYTM3MzMzNzVkZjE2Y2RlZDU3MDFjNmM4ZThkYjg0MTZjNDQwYWExY2I1ZGI2ODRhMWE0ZjM5ZTI0MDM4YjkwZGRkMzViMWU1ZmEyYzEwYTc5MTgwMDIzYzgxYjRlNmJkY2NlMGVkNjMzNTcwMDVlMTgwYjEzMTJlNWQ0YjMzZDI5MmNhMmU5YmRiYmFlNzQ3YmExNWI0ZmMxN2U3OWQwMWIwYzkzMjlkMjAxZDVhNjRmNzk2NzgzMmI2N2E4YzY3M2NhOGYxMjVjMTJiZTMxZDRmYzIyMTA0ZjNlMDYyMWZhNTBjY2MyMjhkNmJiNjg4YzNkMmRlYjU2Y2U1NDdhNzAwMTAwYjAxMGQ4NGQ5MDg3OGRjNTFmZTY3MjQ3ZTczMmVjNmRiOTQ0YzZjZWM0YjE2MDhkNzFiMGY4ZDQ3MTc3MmJkZTZhMTUzNzY4ZmU1M2M5ZDJiZjVhMzM2MzBlOGJkZGRmZmU4YWU5MGNlODUyZmI1MjYzYmQ2YTYxZGYxNDBiMGZlMTE0Y2NhMzlhMjkyZTgyZWYwYTdlNGY0NjM4Yjk5OWU0NjVlMjJjODc1YmJkMDMxMGUyNzViYjcwZTRmNjZkOGRhMjM1ZDkzMDExMjA4ZDdkZWMzZWFkNGU4MjZkNTM1MThiNTNiNjAwZDMwZmM0MGJhNzRlYmZmMGY2ZTViOTk3NTZmNTk0ODI3YjRjMThmYTU0ZDc4NDAxNTZiNDg1ZDFjNDI0NmE3OGZlYTU5NGZhZDYyNmZiNmZiN2E0MGVjYjZlM2E0OTU3YTA1MWE0M2JkZDM0ZmZiNTc2ZGVhMGM1NWI3MjI3ZGY3NGJkZDcxYWQ5ZjJlMjhiMjRiZWUzYWFhZmU4MTIzZjE3OTRlN2I5ZDY3MDkzZmMxYmVhOTMxZjU0NDUzZDllOGNlZWM4ZDU2ODA1MmQ5OWExY2IyYWIwNTFmZjQ5NmVhYTQxMjIxNTZhOGRkMjYxYTlkYTJkYjY0YzBlOTU1NWFjNjU3Nzk0YzlmZjQ2ZTZjM2ViN2VhNTdkZmQ3NjIwMzNmYzA5NGUyNDQ5YmFmMmFlNTc3MjgyOWQwY2FkZDk1NTY1Yzc0MDE1Y2VkNWJjMWQ1NTljOTllYzI4ZTI3OTllNDdmMGE1MzU4OWNjOTM2Y2UwOTRmNWUxOGZjY2Q3Yzk3YWQ4Y2ZmMDUzNDZjZjU1ODhjYmI3YWZhMWUzPgoKW1BlZXJdClB1YmxpY0tleSA9IGJtWE9DK0YxRnhFTUY5ZHlpSzJINS8xU1V0ekgwSnVWbzUxaDJ3UGZneW89CkVuZHBvaW50ID0gdGVsLmRlLmxsaW1vbml4LnB3Ojg1OQpBbGxvd2VkSVBzID0gMC4wLjAuMC8wLCA6Oi8wCg#🇩🇪 Германия 📶 awg",
    # не трогай!
]


# ============================================================
# НАСТРОЙКИ
# ============================================================

TARGET_COUNT = 150          # сколько конфигов взять в итоге (не считая закреплённых)
EARLY_STOP_MULT = 5        # остановить проверку, когда найдено TARGET_COUNT * N рабочих
                           # (запас нужен: часть отсеется проверкой «из РФ»). 0 = проверять все (было 5)

MAX_PING_MS = 5000         # отсечка совсем медленных (итоговый балл: пинг + вклад скорости)
GOOD_PING_MS = 300         # «быстрый» сервер (❄️ в названии); ≤3× — ⛄, дальше — 🧊

MAX_TCP_PING_MS = 4000     # TCP-пинг выше этого (или нет ответа) — в ядро не идёт
TCP_CONCURRENCY = 500      # одновременных TCP-проверок (было 200)

# --- Зима ---
# True — всегда, False — никогда, "auto" — только с 1 ноября по 28 февраля
WINTER = True
WINTER_FAST = "❄️"         # быстрый (≤ GOOD_PING_MS)
WINTER_MID = "⛄"           # нормальный (≤ 3×)
WINTER_SLOW = "🧊"         # медленный

# --- Подмена HWID (подписки с привязкой к устройству: Happ / Remnawave / Marzban и т.п.) ---
# HWID один и тот же при каждом запуске (берётся из seed) — чтобы не плодить «новые устройства» если ты это видишь сделай рандомную генерацию HWID и как то реализуй хорошо
# и не упираться в лимит устройств на подписке. Одинаковый seed в МИКС и ЧС = одно «устройство».
HWID_SPOOF = True
HWID_SEED = os.environ.get("HWID_SEED", "PizMod")
HWID_FIXED = os.environ.get("SUB_HWID", "")   # если задан — используется как есть
HWID_OS = "PizdukVPN"
HWID_OS_VER = "100"
HWID_MODEL = "Pizduk 007"

# --- Gemini: если через конфиг открывается Gemini — в конец названия добавляется 🤖 ---
GEMINI_CHECK = True
GEMINI_URL = "https://gemini.google.com"
GEMINI_MARKERS = ("45631641,null,true",)   # маркер «регион поддерживается» в HTML страницы
GEMINI_BAD_WORDS = ("isn't currently supported", "isn’t currently supported", "not available in your country",
                    "gemini-app-unavailable", "isn't available in your")
GEMINI_NO_MARKERS = ("45631641,null,false",)      # явный маркер «регион закрыт»
GEMINI_OK_COUNTRIES = {                            # запасной критерий, если маркера в HTML нет вообще
    "US", "CA", "GB", "DE", "NL", "FR", "FI", "SE", "NO", "DK", "PL", "JP", "SG", "KR", "AU", "IT", "ES",
    "CH", "AT", "IE", "BE", "CZ", "LT", "LV", "EE", "RO", "BG", "PT", "IN", "BR", "MX", "NZ", "IL", "AE",
}
GEMINI_RETRIES = 2                                 # повтор при тайм-ауте / обрыве соединения
GEMINI_TIMEOUT = 15.0
GEMINI_READ_BYTES = 400_000                        # сколько байт страницы читаем (маркер региона лежит в начале HTML)
GEMINI_BAD_WORDS_MAX_BODY = 40_000                 # «плохие слова» смотрим только в КОРОТКОЙ странице-заглушке: в полной странице
                                                   # Gemini такие фразы лежат среди локализованных строк ВСЕГДА (раньше из-за этого 🤖 не ставилась ни разу)
GEMINI_TAG = "🤖"
GEMINI_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "SOCS=CAISNQgDEitib3FfaWRlbnRpdHlmcm9udGVuZHVpc2VydmVyXzIwMjQwNTI4LjA4X3AwGgJlbiADGgYIgJnPsgY; CONSENT=YES+",      # без окна согласия для EU-выходов
}


# --- Cheburcheck: реестр блокировок РКН + заблокированные CDN (те же списки, что использует cheburcheck.ru) ---
CHEBUR_CHECK = False
CHEBUR_RKN_IP_URLS = ["https://antifilter.download/list/allyouneed.lst"]        # IP/подсети из реестра РКН
CHEBUR_RKN_DOMAIN_URLS = ["https://antifilter.download/list/domains.lst"]       # домены из реестра РКН
CHEBUR_CDN_URLS = ["https://raw.githubusercontent.com/123jjck/cdn-ip-ranges/main/all/all_plain_ipv4.txt"]
CHEBUR_CDN_MODE = "penalty"     # "drop" — выкинуть, "penalty" — штраф к баллу (уйдёт вниз списка), "off" — не проверять
CHEBUR_CDN_PENALTY_MS = 800
CHEBUR_DNS_CONCURRENCY = 150

# --- Скачивание подписок ---
FETCH_TIMEOUT = 20.0
FETCH_RETRIES = 3          # сколько раз пробовать каждый источник
FETCH_HEADERS_LIST = [     # User-Agent меняется от попытки к попытке
    {"User-Agent": "v2rayN/6.42"},
    {"User-Agent": "Happ/7.0.0"},
    {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64;)"},
]

def _auto_concurrency(default=45):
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
START_CONCURRENCY = int(_sc) if _sc.isdigit() and int(_sc) > 0 else max(4, (os.cpu_count() or 2) * 3)   # одновременных СТАРТОВ ядра (CONCURRENCY — сколько ядер живёт одновременно, ~30-50 МБ RAM на процесс)
XRAY_STARTUP_TIMEOUT = 15.0 # сек: максимум ждём, пока ядро откроет локальный порт
XRAY_TEST_TIMEOUT = 10.0   # сек на ОДИН тестовый запрос через прокси
XRAY_BINARY = "xray"       # должен быть в PATH

# --- TLS как в клиенте ---
# Раньше ядро проверяло конфиги с allowInsecure=true: сервер с самоподписанным / чужим сертификатом проходил проверку,
# а в клиенте (проверка сертификата включена) давал вечный «Тайм-аут». Теперь allowInsecure берётся из самой ссылки
# (allowInsecure=1 / insecure=1), по умолчанию — строгая проверка. TLS_STRICT=0 (переменная окружения) — как раньше.
TLS_STRICT = os.environ.get("TLS_STRICT", "1").strip() != "0"

# --- Hy2 (проверяется через sing-box, т.к. это UDP/QUIC) ---
CHECK_HY2 = True           # False — не проверять hy2 вообще
SINGBOX_BINARY = "sing-box"  # должен быть в PATH (нужна версия 1.11+)
MAX_HY2 = 4                # максимум hy2 в итоге (UDP/QUIC из РФ часто режется; 0 = без лимита)

# Тестовые URL — те же, что обычно использует клиент (google/gstatic) + cloudflare
TEST_URLS = [
    "https://cp.cloudflare.com/generate_204",
    "https://www.gstatic.com/generate_204",
    "https://www.google.com/generate_204",
]

# --- БЫСТРЫЙ ШЛЮЗ (первый шаг полной проверки, на том же запущенном ядре) ---
# Два лёгких запроса параллельно. Отсеивает конфиги, у которых порт открыт, но сам прокси
# не работает (неверный ключ, мёртвый reality и т.п.), за QUICK_TIMEOUT секунд, а не за минуту.
QUICK_CHECK = True
QUICK_URLS = TEST_URLS[:2]  # какие URL дёргаем
QUICK_TIMEOUT = 8.0         # сек на запрос
QUICK_MIN_OK = 1            # сколько из QUICK_URLS должны ответить (оба; есть повторная попытка)

# Проверка: тестовые URL должны отвечать, но одиночный сбой прощается.
# Холодный раунд = быстрый шлюз; тёплые запросы (keep-alive и доп. раунды) идут в пинг.
CHECK_ROUNDS = 1            # раундов всего (1 = холодный + один тёплый проход после паузы)
TEST_MAX_FAILS = 2          # сколько запросов можно провалить

# --- Защита от «соединение закрыто» и тайм-аутов ---
IDLE_PAUSE = 1.0            # пауза перед повторным запросом по тому же соединению (было 2.0)
BURST_PARALLEL = 8          # параллельных запросов на новых соединениях
BURST_MAX_FAILS = 4         # сколько из них можно провалить (из 8)

# --- YouTube (ЖЁСТКО: не открылся — конфиг отсеивается) ---
# Три запроса через туннель: главная страница (большой ответ — заодно ловит обрыв соединения
# после первых ~16 КБ, как делают российские DPI), миниатюра с i.ytimg.com и generate_204.
# Нужно: страница + хотя бы один из двух остальных. Страница-капча (/sorry/) = провал.
YOUTUBE_CHECK = True
YT_PAGE_URL = "https://www.youtube.com/"
YT_THUMB_URL = "https://i.ytimg.com/vi/jNQXAC9IVRw/hqdefault.jpg"
YT_204_URL = "https://www.youtube.com/generate_204"
YT_TIMEOUT = 10.0
YT_RETRIES = 1                 # одна повторная попытка (маршрут нестабилен)
YT_PAGE_READ = 150_000         # сколько байт страницы читаем (хватает, чтобы прошло >16 КБ)
YT_PAGE_MIN = 60_000           # меньше этого — подмена / обрыв (считаем БЕЗ сжатия, см. Accept-Encoding)
YT_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "identity",                 # без сжатия: иначе 30 КБ текста = <16 КБ по проводу и обрыв не виден
    "Cookie": "SOCS=CAI; CONSENT=PENDING+987",     # без окна согласия для EU-выходов
}

# --- «Глубокая» загрузка: ловит НОВУЮ блокировку ТСПУ (ноябрь–декабрь 2026) ---
# Симптом: TCP открывается, рукопожатие и мелкие ответы (generate_204, пинг, IP-эхо) проходят, а после
# ~14–24 КБ ответа сервер->клиент данные перестают доходить (соединение «висит»). В клиенте это вечная
# загрузка / «Тайм-аут», хотя все обычные проверки зелёные. Поэтому: несколько параллельных загрузок
# по >= DEEP_BYTES байт ПО ПРОВОДУ (Accept-Encoding: identity), на новых соединениях; зависание дольше
# DEEP_STALL сек или обрыв = отсев. ВАЖНО: по-настоящему блокировку видно только с раннера в РФ;
# из-за границы эта проверка ловит лишь «полусломанные» туннели.
DEEP_CHECK = os.environ.get("DEEP_CHECK", "1").strip() != "0"
DEEP_URLS = [
    "https://speed.cloudflare.com/__down?bytes=600000",
    "https://cachefly.cachefly.net/10mb.test",
    "https://proof.ovh.net/files/10Mb.dat",
]
DEEP_BYTES = 200_000           # сколько байт по проводу должно прийти (порог блокировки ~14–24 КБ)
DEEP_STREAMS = 3               # параллельных загрузок на новых соединениях
DEEP_MIN_OK = 1                # сколько из них должны дойти до конца (один из URL может быть недоступен)
DEEP_STALL = 4.0               # сек без единого байта — зависание (признак блокировки)
DEEP_TIMEOUT = 12.0            # сек на одну загрузку
DEEP_RETRIES = 1               # повтор, если часть потоков прошла (шаткий URL), а не ни одного
DEEP_CONFIRM = False            # повторить глубокую загрузку в подтверждающем прогоне (отсев «мигающих»)
# Анти-троттлинг: ТСПУ часто не рвёт поток, а душит его до единиц КБ/с — 200 КБ «доезжают» за 10 сек и
# проверка зелёная, а в клиенте вечная загрузка. Поэтому у КАЖДОГО потока есть минимальная скорость
# (после DEEP_RATE_AFTER сек) и максимальная пауза между кусками данных.
DEEP_MIN_KBPS = 30             # КБ/с на один поток (после DEEP_RATE_AFTER сек); 0 = не проверять
DEEP_RATE_AFTER = 2.5          # сек: с этого момента начинаем требовать DEEP_MIN_KBPS
DEEP_MAX_GAP = 0             # сек без данных посреди потока — «рваный» поток (0 = не проверять)
DEEP_URLS_EXTRA = [            # запасные адреса: потоки берутся по кругу, один недоступный URL не губит конфиг
    "https://speedtest.tele2.net/10MB.zip",
    "https://download.thinkbroadband.com/10MB.zip",
]

# Скорость из глубокой загрузки: те же потоки, что ловят обрыв/троттлинг, заодно дают КБ/с — отдельный
# этап замера не нужен. Быстрее = ниже балл (выше в списке); медленный не отсеивается, а уходит вниз.
DEEP_SCORE_MS = 120.0          # добавка к баллу: DEEP_SCORE_MS / (МБ/с), не больше DEEP_SCORE_CAP_MS
DEEP_SCORE_CAP_MS = 700.0
DEEP_SLOW_KBPS = 250           # медленнее этого (медиана потоков) — «мягкое» замечание (штраф SOFT_PENALTY_MS не даём)

# --- Telegram через туннель (мягко): в РФ его душат отдельно от YouTube ---
TELEGRAM_CHECK = True
TELEGRAM_URLS = (
    "https://web.telegram.org/k/",
    "https://t.me/telegram",
)
TELEGRAM_MIN_OK = 1            # сколько из TELEGRAM_URLS должны открыться

# --- Риск-скоринг входа (когда раннер НЕ в РФ и настоящую блокировку не увидеть) ---
# Данные: в реестре блокировок заметная доля IP у Hetzner / Contabo / OVH / DigitalOcean / Aeza, на части
# сегментов МТС «зависают» ВСЕ Vultr / Hetzner / DO / Contabo / OVH. Это штраф к баллу (не отсев): такие
# серверы уходят вниз; вход в самой РФ (каскад) для блокировки зарубежных IP не уязвим — небольшой бонус.
ENTRY_RISK = True
HOSTER_PENALTY_MS = 700
RU_ENTRY_BONUS_MS = 500
HOSTER_RISK_RE = re.compile(
    r"hetzner|contabo|\bovh|digitalocean|digital ocean|vultr|choopa|aeza|selectel"
    r"|\bas(?:24940|51167|16276|14061|20473|210644|49505)\b")
HY2_MAX_NON_RU = 2             # UDP/QUIC с октября режут; с зарубежного раннера hy2 не проверить — берём не больше

# --- Скорость (отдельный этап после основной проверки, при малой параллельности:
# при 40 одновременных ядрах скорость каждого искажается, поэтому тут её не меряем) ---
# Качаем большой файл через туннель, счёт скорости — после «разгона» (рукопожатие и slow start
# не в счёт). Обрыв посреди скачивания = нерабочий. Скорость ниже MIN_SPEED_MBPS — «медленный».
MIN_SPEED_MBPS = 0           # МБ/с (1 МБ = 1 000 000 байт); 0 = скорость не проверять
SPEED_STRICT = False           # False — «желательно»: медленные (но выше SPEED_FLOOR_MBPS) идут
                               #   ПОСЛЕ быстрых и берутся, только если быстрых не хватило.
                               # True — только конфиги со скоростью >= MIN_SPEED_MBPS.
SPEED_FLOOR_MBPS = 0.3         # ниже этого — не берём ни при каких условиях
SPEED_URLS = [                 # пробуются по очереди, пока не получится замер
    "https://speed.cloudflare.com/__down?bytes=25000000",
    "https://cachefly.cachefly.net/10mb.test",
    "https://proof.ovh.net/files/10Mb.dat",
]
SPEED_ATTEMPTS = 2             # сколько URL пробовать на конфиг (берётся лучший замер)
SPEED_CONCURRENCY = 8          # одновременных замеров (больше — канал раннера искажает результат)
SPEED_WARMUP_BYTES = 256 * 1024  # «разгон»: первые байты в скорость не входят
SPEED_WARMUP_MAX = 4.0         # сек: разогнаться дольше этого — слишком медленно
SPEED_BYTES = 8_000_000        # сколько байт максимум качаем после разгона
SPEED_MAX_SECONDS = 4.0        # сек замера после разгона
SPEED_EARLY_CHECK = 2.5        # через сколько сек замера можно прервать безнадёжный (< половины нормы)
SPEED_MIN_SAMPLE = 1_000_000   # файл закончился раньше этого объёма — замер недействителен
SPEED_STALL = 6.0              # сек без данных — обрыв
SPEED_KEEP_MULT = 1.5            # остановить замеры, когда быстрых набралось TARGET_COUNT * N
SPEED_SCORE_MS = 400.0         # вклад скорости в балл: + SPEED_SCORE_MS / (МБ/с)  (быстрее = лучше)
SPEED_WEIGHT = 0.1             # вклад времени отдачи (upload) в итоговый балл

# --- Отдача (upload): ловит «полусломанные» туннели, где вниз идёт, а вверх нет ---
# Раньше выполнялась для КАЖДОГО конфига (до 15 сек), хотя при REQUIRE_UPLOAD=False она только чуть сдвигает балл
# (+0.1 × мс). Теперь выключена: экономит время запуска. Вернуть: UPLOAD_CHECK=1 (переменная окружения).
UPLOAD_URL = "https://speed.cloudflare.com/__up" if os.environ.get("UPLOAD_CHECK", "0").strip() == "1" else ""
UPLOAD_BYTES = 256 * 1024
UPLOAD_TIMEOUT = 15.0
UPLOAD_MAX_MS = 9000
REQUIRE_UPLOAD = False       # False — если раннер не достаёт до UPLOAD_URL
if REQUIRE_UPLOAD and not UPLOAD_URL:
    UPLOAD_URL = "https://speed.cloudflare.com/__up"

# --- Доступ к заблокированным сайтам (главное для ЧС-подписки) ---
BLOCKED_URLS = [               # YouTube проверяется отдельно и жёстко (YOUTUBE_CHECK)
    "https://www.tiktok.com/",
    "https://www.instagram.com/",
]
MIN_BLOCKED_OK = 1          # сколько из BLOCKED_URLS должны открыться (0 = не проверять)

# --- Стабильность ---
MAX_JITTER = 5.0            # макс/мин пинг в тёплых запросах (+100 мс запаса)
REQUIRE_STABLE_EXIT_IP = True   # выходной IP не должен «плавать» между запросами

# --- Запасные uuid ---
# DEDUPE_BY_SETTINGS оставляет из группы «тот же host:port и настройки, другой uuid» один конфиг. Если его uuid
# просрочен / отозван (в публичных подписках так часто), живой сервер терялся целиком. Теперь для каждого
# упавшего конфига пробуется один запасной uuid того же сервера (отдельным коротким проходом).
SIBLING_RETRY = True
SIBLING_MAX = 150           # максимум запасных за запуск
SIBLING_BUDGET_FRAC = 0.45  # после этой доли TIME_BUDGET_MIN запасных не пробуем

# --- Защита подписки от «плохого» запуска ---
# Если новый результат заметно меньше ожидаемого (например, лёг DNS / источники / раннер), файл НЕ перезаписывается:
# старая рабочая подписка лучше пустой. Порог: новых конфигов < MIN_PUBLISH_RATIO × min(было, закреплённых + TARGET_COUNT).
# 0 = выключить (переменная окружения MIN_PUBLISH_RATIO=0). Файл пишется атомарно (временный файл + замена).
MIN_PUBLISH_RATIO = float(os.environ.get("MIN_PUBLISH_RATIO", "0.4"))

# --- Cloudflare trace: выходной IP + страна ПРЯМО через прокси (без лимитов гео-сервисов) ---
USE_CF_TRACE = True
CF_TRACE_URL = "https://www.cloudflare.com/cdn-cgi/trace"

# Выходы в этих странах отбрасываются (для ЧС-подписки выход в РФ обычно бесполезен).
# Пример: {"RU", "BY"}. Пусто = не фильтровать. Закреплённых это не касается.
EXCLUDE_EXIT_COUNTRIES = set()

# --- Лимит конфигов по странам выхода (чтобы одна страна, обычно США, не занимала пол-подписки) ---
# {"US": 6} — не больше 6 конфигов с выходом в США; остальное место займут другие страны.
# Закреплённые (PINNED_CONFIGS) в лимит не входят. Пусто {} и MAX_PER_COUNTRY_DEFAULT = 0 — без ограничений.
# Код страны — двухбуквенный (US, DE, NL, FI ...). Страны, которых нет в словаре, берут MAX_PER_COUNTRY_DEFAULT.
MAX_PER_COUNTRY = {"US": 20}
MAX_PER_COUNTRY_DEFAULT = 0     # 0 = без лимита для остальных стран (например 12 — не больше 12 на страну)

# --- Реальная проверка выходного IP ---
# Через каждый прокси спрашиваем у IP-эхо сервисов (параллельно), какой у нас IP.
IP_ECHO_URLS = [
    "https://api.ipify.org",
    "https://icanhazip.com",
    "https://ifconfig.me/ip",
]
REQUIRE_EXIT_IP = True      # не получили выходной IP или он = нашему → конфиг нерабочий
DEDUPE_BY_EXIT_IP = True    # дубли по реальному выходному IP
DEDUPE_BY_SETTINGS = True   # дубли: те же host:port и настройки, но разные uuid/пароли
MAX_PER_SUBNET = 8          # максимум серверов из одной подсети /24 (0 = без лимита):
                            # «фермы» из одной подсети разом падают/блокируются

# --- Проверка «для РФ», когда раннер в США ---
# Жёстко (иначе отсев): туннель отдаёт данные (с одним повтором), соединение не рвётся после
# паузы, выходной IP не совпал с нашим. Всё остальное — МЯГКО: проваленная проверка даёт штраф
# к баллу, а отсев только если провалено больше SOFT_FAIL_LIMIT. False — всё жёстко, как раньше.
SOFT_CHECK = True
SOFT_FAIL_LIMIT = 2
SOFT_PENALTY_MS = 700
# Проверки, провал которых = будущий «Тайм-аут» в клиенте: отсев сразу, без «мягкого» прощения.
HARD_REASONS = (
    "keep-alive: часть повторных запросов",
    "параллельные запросы (залп)",
)
# Первый запрос через туннель (рукопожатие + ответ) дольше этого — клиент отвалится по тайм-ауту.
COLD_MAX_MS = 8000          # 0 = не проверять
QUICK_RETRY = True          # быстрый шлюз: одна повторная попытка (маршрут США→мир нестабилен)
TCP_RETRIES = 1             # повтор TCP-проверки (флапы маршрута США→сервер)

# --- Проверка «из России» (check-host.net) ---
# Раньше это был жёсткий фильтр «3 из 5 узлов должны достучаться» — на практике он убивал почти все
# конфиги (узлы check-host мёртвые/в лимитах, 429, GitHub-раннер режется). Теперь:
#   • узлы check-host сперва проверяются контрольными хостами (мёртвые узлы выкидываются);
#   • доверие к check-host калибруется по ЗАКРЕПЛЁННЫМ конфигам (они точно работают в РФ):
#     если из них проходит < RU_CALIB_MIN_RATE — check-host только ранжирует, но не отсеивает;
#   • отсев — только при явном «мертво»: ни один из >= RU_DEAD_MIN_NODES узлов не достучался;
#   • «частично достучались» / медленно — штраф к баллу (конфиг уходит ниже), а не отсев;
#   • предохранитель: если «мёртвыми» оказалось > RU_VALVE_MAX_DEAD проверенных — check-host
#     признаётся ненадёжным, отсев выключается, отсеянные возвращаются;
#   • подписка никогда не остаётся пустой: меньше RU_MIN_KEEP — добираем отсеянными (с штрафом).
RU_CHECK = os.environ.get("RU_CHECK", "0").strip() == "1"   # старый check-host (только TCP); заменён на Globalping
CHECK_HOST_API = "https://check-host.net"
RU_NODES_MAX = 5            # сколько российских узлов использовать (до калибровки)
RU_MIN_OK = 2               # «хорошо»: столько узлов должны достучаться (если ответивших меньше — все они)
RU_GOOD_OK = 2              # решение «хорошо» принимается, как только достучалось столько узлов
RU_DEAD_MIN_NODES = 3       # «мертво» — только если ответили >= стольких узлов и НИ ОДИН не достучался
RU_MAX_TCP_MS = 600         # TCP-пинг из РФ выше этого — только штраф (0 = не проверять)
RU_SLOW_PENALTY_MS = 300
RU_WEAK_PENALTY_MS = 500    # достучались не все нужные узлы (мигает / частично режется)
RU_DEAD_PENALTY_MS = 1500   # добавка к «мёртвым», если их пришлось вернуть
RU_UNCHECKED_PENALTY_MS = 250   # не успели проверить (лимит RU_MAX_CHECKS)
RU_SCORE_WEIGHT = 2.0       # итоговая сортировка внутри страны: балл + RU-пинг × вес (ближе к РФ = выше)
RU_CHECK_CONCURRENCY = 6    # одновременных запросов к check-host (выше — лимиты API, 429)
RU_MAX_CHECKS = 160         # максимум конфигов, которые отправим в check-host за запуск (идут по порядку лучших)
RU_FIRST_POLL = 1.5         # сек до первого опроса результата
RU_POLL_EVERY = 1.0         # сек между опросами
RU_RESULT_WAIT = 11.0       # сек ждать результаты одной проверки
RU_FAIL_OPEN = True         # check-host недоступен -> не отбрасывать (иначе подписка опустеет)
RU_CONTROL_HOSTS = ("ya.ru:443", "1.1.1.1:443")   # контроль живости узлов check-host
RU_CALIB_MAX = 8            # сколько закреплённых конфигов взять для калибровки
RU_CALIB_MIN_RATE = 0.5     # доля закреплённых, которая должна пройти check-host, чтобы ему верить
RU_VALVE_MIN = 25           # предохранитель включается после стольких проверок
RU_VALVE_MAX_DEAD = 0.6     # «мёртвых» больше этой доли — check-host ненадёжен
RU_MIN_KEEP = 20            # меньше стольких после отбора — добираем отсеянными

# --- Проверка из РФ через Globalping (пробы в домашних сетях российских провайдеров) ---
# TLS / Reality: HTTPS-запрос на сервер конфига с его SNI — видит блокировку IP, порта и SNI.
# Остальное: TCP-пинг. Обрыв после ~16 КБ и сам протокол VPN этим НЕ проверяются.
# Наружу уходят только адрес, порт и SNI (без uuid и паролей); замеры в Globalping публичные.
# Токен (бесплатно, dash.globalping.io) поднимает лимит с 250 до 500 тестов в час.
GP_CHECK = os.environ.get("GP_CHECK", "1").strip() != "0"
GP_API = "https://api.globalping.io/v1/measurements"
GP_TOKEN = os.environ.get("GLOBALPING_TOKEN", "").strip()
GP_PROBES = 2                 # проб из РФ на один сервер (1 проба = 1 тест лимита)
GP_BUDGET = int(os.environ.get("GP_BUDGET", "480" if GP_TOKEN else "240"))
GP_CONCURRENCY = 5
GP_SPARE = 20                 # сколько прошедших набрать сверх TARGET_COUNT
GP_PARTIAL_PENALTY_MS = 600
GP_UNCHECKED_PENALTY_MS = 300
GP_VALVE_MIN = 20             # предохранитель: после стольких вердиктов...
GP_VALVE_MAX_DEAD = 0.75      # ...если «мёртвых» больше этой доли — не отсеиваем, а только понижаем
GP_VALVE_MIN_ALIVE = 5        # но если столько серверов из РФ всё же открылись, пробы исправны и отсев остаётся
# Прошедших из РФ (с учётом лимита стран) не меньше этого — непроверенные и «частичные» в подписку не добираются.
# 0 = добирать всегда, как раньше.
GP_STRICT_MIN = int(os.environ.get("GP_STRICT_MIN", "0"))

# Кэш вердиктов Globalping: проверенные недавно не тратят лимит, за несколько запусков покрывается больше серверов.
# Файл должен сохраняться между запусками (коммит output/ или кэш CI).
GP_CACHE_FILE = os.environ.get("GP_CACHE_FILE", "output/gp_cache.json")   # "" = без кэша
GP_CACHE_TTL_H = float(os.environ.get("GP_CACHE_TTL_H", "6"))

# --- Риск блокировки по настройкам конфига (только порядок в списке, не отсев) ---
# С раннера вне РФ заморозку после ~16 КБ не увидеть, поэтому рискованные варианты опускаем ниже:
# они проверяются последними и проигрывают при удалении дублей.
RF_RISK = True
RISK_RAW_TCP_MS = 600        # Reality/TLS поверх обычного TCP (xhttp / grpc в приоритете)
RISK_NO_VISION_MS = 400      # VLESS TCP Reality/TLS без flow=xtls-rprx-vision
RISK_BIG_SNI_MS = 400        # Reality с SNI крупного иностранного бренда (не совпадает с сетью сервера)
RISK_DEAD_SUBNET_MS = 800    # в той же /24 есть сервер, недоступный из РФ
RISK_BIG_SNI_RE = re.compile(
    r"(^|\.)(google|googletagmanager|microsoft|apple|icloud|amazon|mozilla|yahoo|samsung|nvidia|cloudflare)\.[a-z]+$")

# --- Лимиты (check-host.net и время CI) ---
# check-host.net ограничивает частоту запросов (429). Раньше на каждый конфиг уходило 1 запрос + до 14 опросов
# результата, да ещё для ВСЕХ рабочих сразу — лимит выбивался, узлы «молчали», проверка превращалась в лотерею.
# Теперь: общий ограничитель скорости, бюджет запросов на запуск, редкий опрос, при 429 — общая пауза и замедление.
# Если бюджет кончился — остальным конфигам штраф к баллу (не отсев). Значения можно менять переменными окружения.
RU_API_BUDGET = int(os.environ.get("RU_API_BUDGET", "560"))    # максимум HTTP-запросов к check-host за запуск (0 = без лимита)
RU_RATE_PER_MIN = float(os.environ.get("RU_RATE_PER_MIN", "30"))  # новых проверок в минуту (общий ограничитель)
RU_PREFETCH = 0             # 0 = check-host стартует только ПОСЛЕ удаления дублей/«ферм» и идёт по лучшим (раньше часть
                            # лимита сгорала на конфигах, которые потом выкидывал dedupe_by_ip)
RU_POLL_SCHEDULE = (3.5, 2.5, 3.0)   # паузы перед опросами результата (последняя повторяется)
RU_429_COOLDOWN = 20.0      # общая пауза после 429, сек (если сервер не прислал Retry-After)
RU_DEDUPE_BY_IP = True      # один запрос на IP:порт, даже если у него несколько доменов
RU_TIME_FRAC = 0.85         # после этой доли TIME_BUDGET_MIN новые проверки check-host не начинаем (остальным — штраф)
# Кэш вердиктов check-host между запусками (не тратит лимит на тех, кого проверили недавно).
# Работает, если файл сохраняется между запусками (коммит в репозиторий / кэш CI); иначе просто не мешает.
RU_CACHE_FILE = os.environ.get("RU_CACHE_FILE", "output/ru_cache.json")   # "" = без кэша
RU_CACHE_TTL_H = float(os.environ.get("RU_CACHE_TTL_H", "6"))
RU_CACHE_MAX = 3000

# Общий бюджет времени запуска (мин.): CI-лимит. Проверка ядром занимает не больше 60% бюджета,
# отбор — до 90%; по истечении берём то, что уже найдено. 0 = без ограничения.
TIME_BUDGET_MIN = float(os.environ.get("TIME_BUDGET_MIN", "25"))

# Статический «фильтр РФ» (без сети): конфиги, которые российский DPI режет по самому протоколу,
# даже если сервер жив и из США всё открывается: VLESS/VMess/Trojan по голому TCP без TLS/Reality.
RF_STATIC_FILTER = True

# Повторная проверка лучших кандидатов отдельным запуском ядра (идёт ПАРАЛЛЕЛЬНО с проверкой «из РФ»):
# отсекает «мигающие» серверы, которые прошли проверку случайно.
CONFIRM_BEST = True
CONFIRM_RUNS = 1           # сколько ДОПОЛНИТЕЛЬНЫХ прогонов должен пройти конфиг (идёт параллельно с check-host — почти бесплатно)
CONFIRM_PAUSE = 6.0       # пауза между прогонами: «мигающие» и перегруженные серверы сыплются именно через 10-30 сек
CONFIRM_YOUTUBE = False     # в каждом подтверждающем прогоне заново открываем YouTube (главное требование ЧС)
CONFIRM_MAX_DRIFT = 3.0    # подтверждающий пинг хуже первого в N раз (и на +800 мс) — сервер «плывёт», отсев

# --- История стабильности между запусками (output/health.json) ---
# Лучший косвенный признак «в клиенте будет Тайм-аут» — сервер, который мигает от запуска к запуску.
# Храним по каждому host:port серию успехов / провалов. Мигающий (недавно падал) — штраф к баллу,
# стабильный (несколько запусков подряд) — небольшой бонус. Работает, если файл сохраняется между
# запусками (коммит output/ или кэш CI, как у ru_cache.json); иначе просто ничего не меняет.
HEALTH_FILE = os.environ.get("HEALTH_FILE", "output/health.json")   # "" = выключить
HEALTH_TTL_D = 7           # сколько дней помним сервер
HEALTH_MAX = 6000          # максимум записей в файле
HEALTH_FLAP_PENALTY_MS = 500      # за каждый недавний провал подряд (до HEALTH_FLAP_CAP)
HEALTH_FLAP_CAP = 3
HEALTH_STABLE_STREAK = 3          # столько успешных запусков подряд = «стабильный»
HEALTH_STABLE_BONUS_MS = 150
CONFIRM_SPARE = 10         # сколько лишних кандидатов брать с запасом на выбывших
CONFIRM_CONCURRENCY = 25   # (было 5)

# --- «Длинный поток» (последний подтверждающий прогон) ---
# Короткие запросы и даже 200 КБ глубокой загрузки проходят за доли секунды. Дроссель ТСПУ / перегруженный сервер / NAT,
# рвущий соединение через несколько секунд, проявляются только на ДЛИННОЙ загрузке: в клиенте это «видео крутится и встаёт».
# Одна загрузка ~SUSTAIN_SECONDS сек на новом соединении: пауза посреди потока > SUSTAIN_MAX_GAP или средняя скорость
# ниже SUSTAIN_MIN_KBPS = отсев. Достаточно, чтобы выдержал ХОТЯ БЫ ОДИН из SUSTAIN_TRIES адресов (один URL может быть
# просто медленным сам по себе). SUSTAIN_CHECK=0 в переменных окружения — отключить.
SUSTAIN_CHECK = os.environ.get("SUSTAIN_CHECK", "0").strip() != "0"
SUSTAIN_SECONDS = 6.0
SUSTAIN_MAX_GAP = 2.5          # сек без данных посреди потока
SUSTAIN_MIN_KBPS = 150         # средняя скорость одного потока, КБ/с
SUSTAIN_MIN_BYTES = 1_000_000  # файл кончился раньше времени: хватит, если пришло столько и скорость в норме
SUSTAIN_TRIES = 2              # сколько разных адресов пробовать, пока один не пройдёт
SUSTAIN_URLS = [
    "https://speed.cloudflare.com/__down?bytes=25000000",
    "https://speedtest.tele2.net/10MB.zip",
    "https://download.thinkbroadband.com/10MB.zip",
    "https://cachefly.cachefly.net/10mb.test",
]

# --- Фильтр мусорных адресов (до проверки, без сети) ---
# В публичных подписках встречаются 127.0.0.1 / 0.0.0.0 / 192.168.x.x / 100.64.x.x, «example.com», имена без точки,
# порты 0 и >65535. Клиенту они недоступны по определению — не тратим на них ядро.
BOGON_FILTER = True

# --- Строгий режим на раннере в РФ ---
# С российского IP все проверки реальные (видны ТСПУ, замедление, блокировки по IP), поэтому ничего не прощаем:
# Telegram — жёстко, «мягких» провалов 0, «длинный поток» тоже жёсткий. STRICT_ON_RU=0 — как в режиме США.
STRICT_ON_RU = os.environ.get("STRICT_ON_RU", "1").strip() != "0"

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


GEO_CITY_CONCURRENCY = 4   # одновременных запросов города (по IP выхода, бесплатные API)
PROGRESS_EVERY = 50        # как часто писать прогресс проверки (раз в N конфигов)
BASE_LOCAL_PORT = 21000

OUTPUT_FILE = Path("output/sub.txt")

# --- Обратная связь из клиента: чёрный список ---
# Файл bad_endpoints.txt (рядом со скриптом или в корне репозитория): по одной записи в строке —
#   ip:port | ip | домен | домен:порт | подсеть (1.2.3.0/24);  «#» — комментарий.
# Сюда копируются адреса, которые в твоём приложении показали «Тайм-аут». Такие конфиги
# не проверяются вообще (экономит время) и никогда не попадают в подписку.
BAD_ENDPOINTS_FILE = os.environ.get("BAD_ENDPOINTS_FILE", "bad_endpoints.txt")

# Голый Shadowsocks (aes-*-gcm / chacha20 без SS-2022 и без плагина) в РФ режется по сигнатуре
# трафика: в клиенте у такого 100% «Тайм-аут», хотя из США он проходит. False — не брать.
SS_PLAIN_ALLOWED = False

# check-host не ответил по конфигу («неизвестно»): повторить, а если так и не ответил — не брать.
# Если API мёртв целиком (RU_FAIL_OPEN = True), такие конфиги берутся как раньше, чтобы подписка не опустела.
RU_UNKNOWN_RETRIES = 2
RU_UNKNOWN_RETRY_PAUSE = 8.0

# --- Раннер в России (Gitverse / Hub.mos.ru и т.п.) ---
# Если скрипт запущен с российского IP, проверка через ядро — это РЕАЛЬНАЯ проверка «из РФ»
# (DPI, блокировки по IP, замедление YouTube видны напрямую), поэтому check-host не нужен.
# "auto" — определить по стране нашего IP (Cloudflare trace); 1 / 0 — задать вручную
# (переменная окружения RU_RUNNER=1 или RU_RUNNER=0).
_ru_env = os.environ.get("RU_RUNNER", "auto").strip().lower()
RU_RUNNER = True if _ru_env in ("1", "true", "yes") else False if _ru_env in ("0", "false", "no") else "auto"
ON_RU = False                        # итог: True — проверка идёт с российского IP

if CANDIDATES_URL:                   # второй этап уже идёт с российского узла
    RU_RUNNER = True
    RU_CHECK = False

PROTOCOLS = (
    "vless://", "vmess://", "trojan://", "ss://",
    "ssr://", "hysteria2://", "hy2://", "tuic://",
)

# Через xray проверяются эти протоколы.
XRAY_SUPPORTED = ("vless://", "vmess://", "trojan://", "ss://")

# Hy2 — через sing-box (UDP, TCP-пинг к нему неприменим).
HY2_SCHEMES = ("hy2://", "hysteria2://")

# Наш реальный IP (без прокси) и выходные IP конфигов
_my_ip = None
_exit_ip = {}               # config -> выходной IP
_trace_loc = {}             # config -> страна выхода по Cloudflare trace
_speed = {}                 # config -> скорость через туннель, МБ/с
_gemini = {}                # config -> True, если Gemini открылся хотя бы в одном прогоне
_deep_kbps = {}             # config -> медиана скорости потоков глубокой загрузки, КБ/с
_sustain_kbps = {}          # config -> скорость «длинного потока», КБ/с
_deep_pen0 = {}             # config -> штраф за скорость, уже вошедший в первый балл (чтобы не считать дважды)
_fail = Counter()           # причина отказа -> сколько конфигов
_soft = Counter()           # мягкие замечания у прошедших проверку (не отсев)
_src_of = defaultdict(list) # ключ конфига -> источники, где он встретился (для эмодзи-меток)
_ru_ms = {}                 # host:port -> средний пинг с российских узлов (мс)
_siblings = defaultdict(list)   # settings_key -> запасные конфиги (те же настройки, другой uuid/пароль)
_infra_failed = set()       # конфиги, упавшие из-за перегрузки раннера (не вина сервера — в историю не пишем)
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


def over_budget(frac=1.0):
    """True, если прошло больше frac от TIME_BUDGET_MIN (0 = бюджета нет)."""
    return bool(TIME_BUDGET_MIN) and (time.monotonic() - _T0) > TIME_BUDGET_MIN * 60 * frac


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
    "LI": "Лихтенштейн", "MT": "Мальта", "CY": "Кипр", "TH": "Таиланд",
    "VN": "Вьетнам", "ID": "Индонезия", "MY": "Малайзия", "PH": "Филиппины",
    "NZ": "Новая Зеландия",
}

# Длинные названия сокращаем
COUNTRY_NAMES.update({
    "GB": "Британия", "UK": "Британия", "KR": "Юж. Корея",
    "NZ": "Нов. Зеландия", "LI": "Лихтенш.",
})

# Запасной словарь, если ни один сервис не вернул город по-русски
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

# Длинные названия городов сокращаем (применяется ко всем городам после перевода)
CITY_SHORT = {
    "Франкфурт-на-Майне": "Франкфурт",
    "Франкфурт-на-Одере": "Франкфурт",
    "Франкфурт-Майн": "Франкфурт",
    "Frankfurt am Main": "Франкфурт",
    "Шяуляйское городское самоуправление": "Шауляй",
}


def short_city(city):
    city = str(city).strip()
    if city in CITY_SHORT:
        return CITY_SHORT[city]
    # «Франкфурт-на-...» / «Франкфурт am Main» → «Франкфурт»
    return re.sub(r"^(Франкфурт)(?:-на-[А-Яа-яЁё]+|\s+am\s+Main)$", r"\1", city)


# Серверы за этими CDN не считаем каскадом (страна «входа» там ничего не значит)
CDN_WORDS = ("cloudflare", "fastly", "akamai", "cloudfront", "gcore", "bunny")


# ============================================================
# ЗИМА
# Имя конфига: «[{флаг входа} -> ]{флаг выхода} Страна — Город {тег} [📶] [🤖]»
# Флаг остаётся первым (клиенты берут из него значок), тег скорости — после города:
#   ❄️ быстрый (≤ GOOD_PING_MS), ⛄ нормальный (≤ 3×), 🧊 медленный.
# Для каскада впереди добавляется «флаг входа -> ». Метка 📶 — если конфиг подходит под белые списки.
# 🤖 — в самом конце, только если через конфиг открывается Gemini.
# ============================================================

WINTER_TITLE = "PizdukVPN ❄️"      # название подписки в зимнем режиме
WINTER_ANNOUNCE = "❄️ Телеграм канал: @PizMod ⛄\n🎄Автообновление каждые 6 часов🧊"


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
            out.append(f"#profile-title: {WINTER_TITLE}")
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
# ФЛАГ / НАЗВАНИЕ СТРАНЫ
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


def make_geo_name(country_code, city):
    flag = get_country_flag(country_code)
    country = get_country_name(country_code)
    if city:
        city = short_city(city)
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
# Дубль = один и тот же сервер (протокол + хост + порт + uuid/пароль).
# Название (#...) и мелкие параметры (fp, sni, sid, flow...) на ключ не влияют:
# на одном порту всё равно работает один конфиг.
# ============================================================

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
        scheme = "hy2"  # hy2:// и hysteria2:// — один и тот же протокол
    netloc = re.split(r"[/?#]", rest, maxsplit=1)[0]
    userinfo, _, hostport = netloc.rpartition("@")
    return (scheme, userinfo, hostport.lower())


# Параметры, по которым сравниваются «настройки» конфига (без uuid/пароля и названия)
_SETTINGS_PARAMS = ("type", "security", "sni", "pbk", "path", "servicename", "host",
                    "mode", "obfs", "alpn")


def settings_key(line):
    """Ключ «одинаковые настройки»: сервер (host:port) + транспорт/безопасность/SNI/ключ,
    но БЕЗ uuid/пароля. Один сервер, выданный разным пользователям с разными uuid,
    даёт один и тот же ключ."""
    if line.startswith("vmess://"):
        data = b64decode_safe(line[len("vmess://"):])
        if data:
            try:
                o = json.loads(data)
                return ("vmess", str(o.get("add")).strip().lower(), str(o.get("port")),
                        str(o.get("net")), str(o.get("path")), str(o.get("host")),
                        str(o.get("tls")), str(o.get("sni")))
            except Exception:
                pass
        return (line,)

    scheme, _, rest = line.partition("://")
    scheme = scheme.lower()
    if scheme == "hysteria2":
        scheme = "hy2"
    body = rest.split("#", 1)[0]
    main, _, query = body.partition("?")
    netloc = main.split("/", 1)[0]
    _, _, hostport = netloc.rpartition("@")
    params = {k.lower(): v[0] for k, v in parse_qs(query, keep_blank_values=True).items() if v}
    return (scheme, hostport.lower(),
            tuple((k, params.get(k, "")) for k in _SETTINGS_PARAMS))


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
# HY2: разбор URI
# hy2://auth@host:port/?sni=...&insecure=1&obfs=salamander&obfs-password=...&mport=...#name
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
            insecure = True  # закрепление сертификата здесь не проверяем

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


# ============================================================
# ТИП ИНТЕРНЕТА (метка 📶)
# ============================================================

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
# DNS (асинхронно, с кэшем) — нужен для удаления дублей по IP и для гео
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

def _allow_insecure(value):
    """allowInsecure для tlsSettings: из ссылки; при TLS_STRICT=0 — всегда True (старое поведение)."""
    if not TLS_STRICT:
        return True
    return str(value or "0").strip().lower() in ("1", "true", "yes")


def build_stream_settings(params, default_host, default_security="none"):
    network = (first(params, "type", "network", "net") or "tcp").lower()
    # "raw" (так называет клиент) = обычный tcp; "splithttp" = старое имя xhttp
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
            # как в клиентах: нет sni -> host (CDN / ws), иначе адрес сервера
            "serverName": first(params, "sni", "servername") or first(params, "host") or default_host,
            "allowInsecure": _allow_insecure(first(params, "allowinsecure", "insecure")),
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
        # у trojan по умолчанию TLS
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
    """Shadowsocks. Понимает:
      ss://BASE64(method:password)@host:port#name        (SIP002)
      ss://method:password@host:port#name                (без base64, в т.ч. SS-2022)
      ss://BASE64(method:password@host:port)#name        (старый формат)
      IPv6-хосты [::1]:port.
    SS с plugin (obfs/v2ray-plugin) xray не умеет — такие пропускаем."""
    try:
        body = line[len("ss://"):].split("#", 1)[0]
        main, _, query = body.partition("?")
        if "plugin=" in query.lower():
            return None
        main = main.rstrip("/")

        if "@" not in main:
            # старый формат: всё целиком в base64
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
                "allowInsecure": _allow_insecure(obj.get("allowInsecure") or obj.get("allowinsecure") or obj.get("insecure")),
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


def _to_current_xray(outbound):
    """Новый Xray не принимает vnext/servers-массивы и allowInsecure — приводим к плоскому формату."""
    st = dict(outbound.get("settings") or {})
    for key in ("vnext", "servers"):
        items = st.pop(key, None)
        if items:
            server = dict(items[0])
            users = server.pop("users", None)
            st.update(server)
            if users:
                st.update(users[0])
    stream = dict(outbound.get("streamSettings") or {})
    if "tlsSettings" in stream:
        stream["tlsSettings"] = {k: v for k, v in stream["tlsSettings"].items() if k != "allowInsecure"}
    res = dict(outbound, settings=st)
    if stream:
        res["streamSettings"] = stream
    return res


def build_core_config(line, port):
    """Выбирает ядро и строит его конфиг с SOCKS-входом на 127.0.0.1:port.
    Возвращает (бинарник, конфиг) или None, если конфиг не разобрать."""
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
        "outbounds": [_to_current_xray(outbound)],
    }


# ============================================================
# ПУЛ ЛОКАЛЬНЫХ ПОРТОВ
# ============================================================

_port_counter = itertools.count(BASE_LOCAL_PORT)
_port_pool = asyncio.Queue()


def _proxy_connector(url, **kw):
    """SOCKS-коннектор с УДАЛЁННЫМ разрешением имён (rdns): домены резолвит сервер, а не раннер —
    иначе проверка идёт по «чужому» DNS и не совпадает с клиентом."""
    try:
        return aiohttp_socks.ProxyConnector.from_url(url, rdns=True, **kw)
    except TypeError:                              # старая версия aiohttp_socks без rdns в from_url
        return aiohttp_socks.ProxyConnector.from_url(url, **kw)


def init_port_pool(n):
    for _ in range(n):
        _port_pool.put_nowait(next(_port_counter))


# ============================================================
# БЫСТРАЯ TCP-ПРОВЕРКА (до xray; к hy2 не применяется — он на UDP)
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
    """Оставляет только отвечающие по TCP. Возвращает список (config, tcp_ms)."""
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
# Отдаёт локальный SOCKS-порт или None, если ядро не поднялось /
# конфиг не разобрался. По выходу всё гасит и освобождает порт.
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
                    stdout=lf,                      # Xray пишет причину падения именно в stdout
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
# IP / TRACE / GEMINI ЧЕРЕЗ ПРОКСИ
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
        ipaddress.ip_address(text)  # убедимся, что это именно IP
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
    """Cloudflare trace через прокси: возвращает (ip, страна) или None."""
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


_gem_why = Counter()        # почему Gemini не засчитан (для сводки в конце лога)


async def check_gemini(session, loc=""):
    """True, если Gemini доступен с выходного IP прокси.
    Маркер «регион поддерживается» -> True; маркер «закрыт» / редирект на FAQ / короткая заглушка -> False;
    маркера нет (Google поменял вёрстку) -> страница открылась (200) и страна выхода в GEMINI_OK_COUNTRIES.
    Тайм-аут и обрыв соединения — повтор (GEMINI_RETRIES), а не отказ.
    ВАЖНО: фразы вроде «isn't currently supported» есть в ПОЛНОЙ странице всегда (это строки интерфейса),
    поэтому слова-заглушки учитываются только в коротком ответе (GEMINI_BAD_WORDS_MAX_BODY)."""
    to = aiohttp.ClientTimeout(total=GEMINI_TIMEOUT, sock_connect=8, sock_read=6)
    country_ok = (loc or "").upper() in GEMINI_OK_COUNTRIES
    for attempt in range(1 + GEMINI_RETRIES):
        buf = bytearray()
        status, final = 0, ""
        try:
            async with session.get(GEMINI_URL, headers=GEMINI_HEADERS, timeout=to,
                                   allow_redirects=True) as r:
                status, final = r.status, str(r.url).lower()
                try:                                   # страница тяжёлая: читаем только начало, обрыв на середине не страшен
                    async for chunk in r.content.iter_chunked(32 * 1024):
                        buf += chunk
                        if len(buf) >= GEMINI_READ_BYTES:
                            break
                except Exception:
                    pass
        except Exception:
            if not status:
                if attempt < GEMINI_RETRIES:
                    await asyncio.sleep(0.5)
                    continue
                _gem_why["сеть: тайм-аут / обрыв (даже заголовки не пришли)"] += 1
                return False
        body = bytes(buf).decode("utf-8", errors="ignore")
        low = body.lower()
        if any(m in body for m in GEMINI_MARKERS):
            _gem_why["ок: маркер региона"] += 1
            return True
        if any(m in body for m in GEMINI_NO_MARKERS):
            _gem_why["закрыто: маркер «регион закрыт»"] += 1
            return False
        if "/faq" in final or "unavailable" in final or status in (403, 451):
            _gem_why["закрыто: редирект / отказ"] += 1
            return False
        if len(body) < GEMINI_BAD_WORDS_MAX_BODY and any(w in low for w in GEMINI_BAD_WORDS):
            _gem_why["закрыто: страница-заглушка"] += 1
            return False
        if status != 200:
            _gem_why[f"статус {status}"] += 1
            return False
        if len(body) < 3000:                               # обрезанный ответ — ещё раз
            if attempt < GEMINI_RETRIES:
                continue
            _gem_why["короткий ответ"] += 1
            return False
        if country_ok:
            _gem_why["ок: страница открылась, страна в списке"] += 1
            return True
        _gem_why["нет маркера, страна не в списке"] += 1
        return False
    return False


def _same_family_diff(a, b):
    """True, если оба — IP одной версии (v4/v6) и они РАЗНЫЕ."""
    try:
        ia, ib = ipaddress.ip_address(a), ipaddress.ip_address(b)
    except Exception:
        return False
    return ia.version == ib.version and ia != ib


# ============================================================
# ОДИН ТЕСТОВЫЙ ЗАПРОС: бросает исключение при любой ошибке
# (статус не из ok_status, обрыв, тайм-аут, слишком короткое тело)
# Возвращает время в мс.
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
    """Фиксирует причину отказа (для сводки в конце) и возвращает None."""
    _fail[reason] += 1
    return None


async def _blocked_count(session):
    res = await asyncio.gather(
        *(_fetch_ok(session, u, timeout=10, ok_status=range(200, 400)) for u in BLOCKED_URLS),
        return_exceptions=True,
    )
    return sum(not isinstance(r, Exception) for r in res)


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


class _Throttled(Exception):
    """Поток идёт, но медленно / рывками — признак троттлинга ТСПУ или перегруженного сервера."""


async def _deep_stream(session, url):
    """Тянет DEEP_BYTES по проводу (без сжатия). Исключение: обрыв, зависание, короткий ответ."""
    timeout = aiohttp.ClientTimeout(total=DEEP_TIMEOUT, sock_read=DEEP_STALL)
    headers = {"Accept-Encoding": "identity", "Cache-Control": "no-cache",
               "User-Agent": YT_HEADERS["User-Agent"]}
    got = 0
    t0 = last = time.monotonic()
    async with session.get(url, headers=headers, timeout=timeout) as resp:
        if resp.status != 200:
            raise ValueError(f"status {resp.status}")
        if (resp.headers.get("Content-Encoding") or "identity").lower() != "identity":
            raise ValueError("сжатый ответ (объём по проводу неизвестен)")
        async for chunk in resp.content.iter_chunked(16 * 1024):
            now = time.monotonic()
            if DEEP_MAX_GAP and got and now - last > DEEP_MAX_GAP:
                raise _Throttled(f"пауза {now - last:.1f} с посреди потока")
            last = now
            got += len(chunk)
            if got >= DEEP_BYTES:
                return got / 1024 / max(now - t0, 0.05)      # КБ/с по всему потоку
            if DEEP_MIN_KBPS and now - t0 >= DEEP_RATE_AFTER and got / 1024 / (now - t0) < DEEP_MIN_KBPS:
                raise _Throttled(f"{got / 1024 / (now - t0):.0f} КБ/с")
    raise ValueError(f"ответ короче {DEEP_BYTES} байт ({got})")


async def check_deep(session):
    """-> (None, КБ/с) если глубокая загрузка прошла; иначе (строка-причина, 0.0).
    Сессия должна быть на новых соединениях (force_close=True)."""
    reason = "глубокая загрузка не прошла"
    for attempt in range(1 + DEEP_RETRIES):
        pool = DEEP_URLS + DEEP_URLS_EXTRA
        shift = attempt * DEEP_STREAMS             # повтор идёт на других адресах — один плохой URL не виноват
        urls = [pool[(shift + i) % len(pool)] for i in range(DEEP_STREAMS)]
        res = await asyncio.gather(*(_deep_stream(session, u) for u in urls), return_exceptions=True)
        rates = [r for r in res if not isinstance(r, Exception)]
        if len(rates) >= DEEP_MIN_OK:
            return None, statistics.median(rates)
        errs = [r for r in res if isinstance(r, Exception)]
        if errs and all(isinstance(e, _Throttled) for e in errs):
            reason = "троттлинг: поток душится / идёт рывками (признак ТСПУ)"
        elif errs and all(isinstance(e, (asyncio.TimeoutError, aiohttp.ClientPayloadError,
                                         aiohttp.ServerDisconnectedError, ConnectionResetError, _Throttled))
                          for e in errs):
            reason = "обрыв данных после ~16 КБ (зависание потока — блокировка ТСПУ)"
        if not rates:
            return reason, 0.0            # ни один поток не дошёл — повтор бесполезен
        if attempt < DEEP_RETRIES:
            await asyncio.sleep(0.5)
    return reason, 0.0


def deep_penalty(config):
    """Добавка к баллу за скорость глубокой загрузки (0, если не мерили)."""
    k = _deep_kbps.get(config)
    if not k:
        return 0.0
    return min(DEEP_SCORE_CAP_MS, DEEP_SCORE_MS / max(k / 1000.0, 0.05))


_BOGON_NAME_RE = re.compile(
    r"(^|\.)(localhost|local|localdomain|internal|invalid|test|lan|home|corp|example)$"
    r"|(^|\.)example\.(com|org|net)$", re.I)


def bogon_reject(line):
    """Причина отказа или None. Адрес, который клиенту недоступен по определению (без сети)."""
    hp = get_host_port(line)
    if not hp:
        return None                                  # разбор адреса — дело парсера, не этого фильтра
    host, port = str(hp[0]).strip().strip("[]").lower(), hp[1]
    try:
        port = int(port)
    except (TypeError, ValueError):
        return "некорректный порт"
    if not 1 <= port <= 65535:
        return "некорректный порт"
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        if "." not in host or _BOGON_NAME_RE.search(host):
            return "служебное имя хоста (localhost / example / .local и т.п.)"
        return None
    if not ip.is_global or ip.is_multicast:
        return "локальный / служебный IP (клиенту недоступен)"
    return None


async def _sustain_once(session, url):
    """Одна длинная загрузка. -> КБ/с. _Throttled — поток душится / рвётся (вердикт против конфига).
    ValueError — адрес сам по себе не годится (не 200, короткий файл): это не вина конфига, пробуем другой."""
    timeout = aiohttp.ClientTimeout(total=SUSTAIN_SECONDS + 8, sock_connect=8, sock_read=SUSTAIN_MAX_GAP + 1.5)
    headers = {"Accept-Encoding": "identity", "Cache-Control": "no-cache", "User-Agent": YT_HEADERS["User-Agent"]}
    got = 0
    async with session.get(url, headers=headers, timeout=timeout) as resp:
        if resp.status != 200:
            raise ValueError(f"status {resp.status}")
        if (resp.headers.get("Content-Encoding") or "identity").lower() != "identity":
            raise ValueError("сжатый ответ")
        t0 = last = time.monotonic()                  # отсчёт — после заголовков, рукопожатие в скорость не входит
        try:
            async for chunk in resp.content.iter_chunked(16 * 1024):
                now = time.monotonic()
                if now - last > SUSTAIN_MAX_GAP:
                    raise _Throttled(f"пауза {now - last:.1f} с в длинном потоке")
                last = now
                got += len(chunk)
                if now - t0 >= SUSTAIN_SECONDS:
                    break
        except (asyncio.TimeoutError, aiohttp.ClientPayloadError, aiohttp.ServerDisconnectedError,
                ConnectionResetError) as e:
            raise _Throttled(f"обрыв длинного потока ({type(e).__name__})")
    dur = max(time.monotonic() - t0, 0.05)
    kbps = got / 1024 / dur
    if dur < SUSTAIN_SECONDS * 0.8 and got < SUSTAIN_MIN_BYTES:
        raise ValueError(f"файл кончился раньше времени ({got} байт)")     # адрес мал — вердикта нет
    if kbps < SUSTAIN_MIN_KBPS:
        raise _Throttled(f"{kbps:.0f} КБ/с в длинном потоке")
    return kbps


async def check_sustain(session):
    """-> (None, КБ/с) если хотя бы один адрес из SUSTAIN_TRIES выдержал длинную загрузку; иначе (причина, 0.0).
    Сессия — на новых соединениях (force_close=True)."""
    reason, tried, i = "длинный поток: нет данных", 0, 0
    while tried < SUSTAIN_TRIES and i < len(SUSTAIN_URLS):
        url = SUSTAIN_URLS[i]
        i += 1
        try:
            return None, await _sustain_once(session, url)
        except _Throttled:
            reason = "длинный поток душится / рвётся (признак ТСПУ или перегруженного сервера)"
            tried += 1
        except ValueError:
            continue                                 # сам адрес не подошёл — не считаем попыткой
        except Exception:
            reason = "длинный поток: соединение оборвалось"
            tried += 1
    return reason, 0.0


async def _telegram_ok(session):
    """Telegram (веб-клиент или t.me) открывается через туннель и отдаёт не заглушку."""
    async def one(url):
        async with session.get(url, headers=YT_HEADERS, allow_redirects=True,
                               timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status >= 400:
                raise ValueError(f"status {resp.status}")
            body = await resp.content.read(4096)
        if b"telegram" not in body.lower():
            raise ValueError("не Telegram (заглушка)")
        return True
    res = await asyncio.gather(*(one(u) for u in TELEGRAM_URLS), return_exceptions=True)
    return sum(not isinstance(r, Exception) for r in res)


async def _tunnel_gate(proxy):
    """Жёсткий шаг. -> (холодные, тёплые, провалов тёплых) или None, если туннель не отдаёт данные."""
    timeout = aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT)
    attempts = 2 if QUICK_RETRY else 1
    for attempt in range(attempts):
        try:
            connector = _proxy_connector(proxy)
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
    connector_b = _proxy_connector(proxy)
    async with aiohttp.ClientSession(connector=connector_b, timeout=timeout) as session:
        echo_ip, tr, blocked_ok, yt_ok, tg_ok = await asyncio.gather(
            fetch_ip(session, XRAY_TEST_TIMEOUT),
            fetch_trace(session, XRAY_TEST_TIMEOUT) if USE_CF_TRACE else _noop(),
            _blocked_count(session) if (BLOCKED_URLS and MIN_BLOCKED_OK) else _noop(MIN_BLOCKED_OK),
            check_youtube(session) if YOUTUBE_CHECK else _noop(True),
            _telegram_ok(session) if TELEGRAM_CHECK else _noop(TELEGRAM_MIN_OK),
        )
        t_ip, t_loc = tr if tr else (None, "")

        exit_ip = echo_ip or t_ip
        if exit_ip and _my_ip and exit_ip == _my_ip:
            return _reject("выходной IP совпал с моим (прокси не работает)")
        if not yt_ok:                                   # главное требование: YouTube
            return _reject("YouTube не открывается")
        if not exit_ip and REQUIRE_EXIT_IP and bad("нет выходного IP"):
            return _reject("нет выходного IP / совпал с моим")
        if REQUIRE_STABLE_EXIT_IP and echo_ip and t_ip and _same_family_diff(echo_ip, t_ip) \
                and bad("выходной IP «плавает»"):
            return _reject("выходной IP «плавает»")
        if t_loc:
            _trace_loc[line] = t_loc
            if t_loc in EXCLUDE_EXIT_COUNTRIES:
                return _reject("выход в исключённой стране")
        if exit_ip:
            _exit_ip[line] = exit_ip

        if blocked_ok < MIN_BLOCKED_OK and bad("заблокированные сайты недоступны"):
            return _reject("заблокированные сайты недоступны")
        if TELEGRAM_CHECK and tg_ok < TELEGRAM_MIN_OK and bad("Telegram не открывается"):
            return _reject("Telegram не открывается")

    # параллельный залп на НОВЫХ соединениях + отдача (скорость скачивания — отдельный этап speed_stage)
    up_ms = None
    conn2 = _proxy_connector(proxy, force_close=True)
    async with aiohttp.ClientSession(connector=conn2, timeout=timeout) as s2:
        if DEEP_CHECK:                                  # обрыв после ~16 КБ: мелкие запросы его не видят
            why, kbps = await check_deep(s2)
            if why:
                return _reject(why)
            _deep_kbps[line] = kbps
            if DEEP_SLOW_KBPS and kbps < DEEP_SLOW_KBPS:
                _soft["медленная загрузка (< DEEP_SLOW_KBPS, только ниже в списке)"] += 1

        urls = [TEST_URLS[i % len(TEST_URLS)] for i in range(BURST_PARALLEL)]
        res = await asyncio.gather(*(_fetch_ok(s2, u) for u in urls), return_exceptions=True)
        if sum(isinstance(r, Exception) for r in res) > BURST_MAX_FAILS \
                and bad("параллельные запросы (залп)"):
            return _reject("параллельные запросы (залп)")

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
            check_gemini(s2, t_loc) if GEMINI_CHECK else _noop(False),
        )
        if want_ip2 and ip2 and _same_family_diff(exit_ip, ip2) and bad("выходной IP «плавает»"):
            return _reject("выходной IP «плавает»")
        if GEMINI_CHECK:
            _gemini[line] = _gemini.get(line, False) or bool(gem)

    _deep_pen0[line] = deep_penalty(line)
    return (statistics.median(warm) + (up_ms or 0) * SPEED_WEIGHT
            + SOFT_PENALTY_MS * len(soft) + _deep_pen0[line])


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
        _infra_failed.add(line)                    # вина раннера, а не сервера — health.json не трогаем
        return _reject("ядро: порт не открылся за таймаут (перегрузка раннера)")
    except Exception:
        return _reject("прочая ошибка")


async def light_check(line, sustain=False):
    """Лёгкий повторный прогон (для подтверждения): быстрый шлюз + тёплые запросы + глубокая загрузка. -> мс или None."""
    try:
        async with running_core(line) as port:
            if port is None:
                return None
            proxy = f"socks5://127.0.0.1:{port}"
            gate = await _tunnel_gate(proxy)
            if gate is None:
                return None
            if CONFIRM_YOUTUBE and YOUTUBE_CHECK:
                conn_y = _proxy_connector(proxy)
                async with aiohttp.ClientSession(connector=conn_y,
                                                 timeout=aiohttp.ClientTimeout(total=XRAY_TEST_TIMEOUT)) as sess_y:
                    if not await check_youtube(sess_y):
                        _reject("подтверждение: YouTube не открылся")
                        return None
            if DEEP_CHECK and DEEP_CONFIRM:
                conn = _proxy_connector(proxy, force_close=True)
                async with aiohttp.ClientSession(connector=conn) as sess:
                    why, kbps = await check_deep(sess)
                if why:
                    _reject("подтверждение: " + why)
                    return None
                if kbps and kbps < _deep_kbps.get(line, kbps):
                    _deep_kbps[line] = kbps          # в баллу — худшая из скоростей (честнее «лучшего раза»)
            if sustain and SUSTAIN_CHECK:
                conn_s = _proxy_connector(proxy, force_close=True)
                async with aiohttp.ClientSession(connector=conn_s) as sess_s:
                    why, kbps_s = await check_sustain(sess_s)
                if why:
                    _reject("подтверждение: " + why)
                    return None
                _sustain_kbps[line] = kbps_s
        _cold, warm, _fails = gate
        return statistics.median(warm) if warm else None
    except Exception:
        return None


# ============================================================
# СКОРОСТЬ ЧЕРЕЗ ТУННЕЛЬ (отдельный этап, малая параллельность)
# ============================================================

async def _speed_once(session, url):
    """Один замер: МБ/с по телу ответа после «разгона». Исключение — обрыв / слишком медленно / файл короток."""
    min_rate = MIN_SPEED_MBPS * 1_000_000
    started = time.monotonic()
    t0 = b0 = None
    got = 0
    last = started
    timeout = aiohttp.ClientTimeout(total=SPEED_WARMUP_MAX + SPEED_MAX_SECONDS + 3, sock_read=SPEED_STALL)
    async with session.get(url, timeout=timeout) as resp:
        if resp.status != 200:
            raise ValueError(f"status {resp.status}")
        async for chunk in resp.content.iter_chunked(64 * 1024):
            last = time.monotonic()
            got += len(chunk)
            if t0 is None:
                if got >= SPEED_WARMUP_BYTES:
                    t0, b0 = last, got                 # счёт скорости начинается здесь
                elif last - started > SPEED_WARMUP_MAX:
                    raise ValueError("слишком медленный разгон")
                continue
            dt = last - t0
            if got - b0 >= SPEED_BYTES or dt >= SPEED_MAX_SECONDS:
                break
            if dt >= SPEED_EARLY_CHECK and (got - b0) / dt < min_rate * 0.5:
                break                                  # безнадёжно медленный — не тратим время
        else:                                          # файл закончился сам
            if t0 is None or got - b0 < SPEED_MIN_SAMPLE:
                raise ValueError("файл слишком короткий для замера")
    dt = max(last - t0, 0.05)
    return (got - b0) / dt / 1_000_000


async def speed_check(config):
    """Скорость конфига, МБ/с (лучший из SPEED_ATTEMPTS замеров) или None, если замерить не удалось."""
    try:
        async with running_core(config) as port:
            if port is None:
                return None
            conn = _proxy_connector(f"socks5://127.0.0.1:{port}", force_close=True)
            async with aiohttp.ClientSession(connector=conn) as sess:
                best = None
                for i in range(max(1, SPEED_ATTEMPTS)):
                    try:
                        v = await _speed_once(sess, SPEED_URLS[i % len(SPEED_URLS)])
                    except Exception:
                        continue
                    best = v if best is None else max(best, v)
                    if best >= MIN_SPEED_MBPS:
                        break
                return best
    except Exception:
        return None


def speed_penalty(config):
    """Добавка к баллу за скорость: быстрее = меньше (0, если скорость не мерили)."""
    v = _speed.get(config)
    return SPEED_SCORE_MS / max(v, 0.5) if v else 0.0


async def speed_stage(items):
    """items: [(config, балл)] по возрастанию балла -> [(config, балл)]:
    сначала быстрые (>= MIN_SPEED_MBPS), затем (если SPEED_STRICT = False) медленные, но выше SPEED_FLOOR_MBPS.
    Не замеренные / оборвавшиеся / ниже порога — отсеиваются."""
    if not MIN_SPEED_MBPS or not items:
        return items
    keep_fast = TARGET_COUNT * SPEED_KEEP_MULT if (TARGET_COUNT and SPEED_KEEP_MULT) else None
    sem = asyncio.Semaphore(SPEED_CONCURRENCY)
    stop = asyncio.Event()
    fast, slow = [], []
    done = 0

    async def one(config, score):
        nonlocal done
        async with sem:
            if stop.is_set():
                return                                  # набрали достаточно — остальных не гоняем
            v = await speed_check(config)
        done += 1
        if v is None:
            _reject("скорость: замер не удался (обрыв / тайм-аут)")
        elif v >= MIN_SPEED_MBPS:
            _speed[config] = v
            fast.append((config, score))
            if keep_fast and len(fast) >= keep_fast and not stop.is_set():
                stop.set()
                print(f"    замерено {done}/{len(items)}: быстрых {len(fast)} — хватит, стоп")
        elif v >= SPEED_FLOOR_MBPS and not SPEED_STRICT:
            _speed[config] = v
            slow.append((config, score))
        else:
            _reject(f"скорость ниже {SPEED_FLOOR_MBPS if not SPEED_STRICT else MIN_SPEED_MBPS:g} МБ/с")
        if done % PROGRESS_EVERY == 0:
            print(f"    [{elapsed()}] скорость: замерено {done}/{len(items)}, "
                  f"быстрых {len(fast)}, медленных {len(slow)}")

    await asyncio.gather(*(one(c, s) for c, s in items))

    def key(it):
        return it[1] + speed_penalty(it[0])

    fast.sort(key=key)
    slow.sort(key=key)
    # медленные берём только если быстрых не хватает до цели
    if TARGET_COUNT and len(fast) >= TARGET_COUNT:
        slow = []
    print(f"[i] Скорость >= {MIN_SPEED_MBPS:g} МБ/с: {len(fast)}; медленнее (запас): {len(slow)}")
    return fast + slow


# ============================================================
# ПРОВЕРКА «ИЗ РОССИИ» через check-host.net (TCP с российских узлов)
# Ловит серверы, которые отвечают зарубежному раннеру, но недоступны
# российским провайдерам (блокировка IP/порта, DNS-подмена) — именно они
# в клиенте показывают «Тайм-аут» и «Соединение закрыто».
# UDP (hy2) так проверить нельзя — они идут без этой проверки (но с лимитом MAX_HY2).
# ВАЖНО: check-host видит только TCP-соединение. Новая блокировка (TCP жив, но данные встают после
# ~16 КБ) им НЕ ловится — её видит лишь глубокая загрузка (DEEP_CHECK) на раннере в РФ.
# Решение принимается как только оно очевидно, не дожидаясь всех узлов.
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


_ru_cache = {}                                 # host:port -> Future результата (одна проверка на адрес)
_ru_pen = {}                                   # config -> штраф к баллу (мс) по итогам проверки «из РФ»
_ru_untrusted = False                          # True — check-host ненадёжен, только ранжирует
_ru_calib_task = None
_ru_sem_obj = None


def _ru_sem():
    global _ru_sem_obj
    if _ru_sem_obj is None:
        _ru_sem_obj = asyncio.Semaphore(RU_CHECK_CONCURRENCY)
    return _ru_sem_obj


_ch_calls = 0                                  # HTTP-запросов к check-host за запуск
_ch_cooldown_until = 0.0                       # общая пауза после 429
_ch_next_slot = 0.0
_ch_gap = 60.0 / RU_RATE_PER_MIN if RU_RATE_PER_MIN else 0.0   # интервал между новыми проверками (растёт при 429)
_ch_lock = None


def ru_budget_left():
    return (not RU_API_BUDGET) or _ch_calls < RU_API_BUDGET


async def _ch_slot():
    """Очередь на новую проверку: не чаще _ch_gap сек и не во время общей паузы после 429."""
    global _ch_next_slot, _ch_lock
    if _ch_lock is None:
        _ch_lock = asyncio.Lock()
    async with _ch_lock:
        wait = max(_ch_next_slot, _ch_cooldown_until) - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        _ch_next_slot = time.monotonic() + _ch_gap


def _ch_throttle(retry_after=None):
    """429: общая пауза для всех задач и замедление потока проверок."""
    global _ch_cooldown_until, _ch_gap
    pause = max(RU_429_COOLDOWN, retry_after or 0.0)
    _ch_cooldown_until = max(_ch_cooldown_until, time.monotonic() + pause)
    _ch_gap = min(max(_ch_gap, 1.0) * 1.5, 20.0)
    _ru_st["throttled"] = _ru_st.get("throttled", 0) + 1


def _ru_api_failed():
    global _ru_api_fails, _ru_api_dead
    _ru_api_fails += 1
    if _ru_api_fails >= 8:
        _ru_api_dead = True


def _ru_node_ok(val):
    try:
        item = val[0]
        return isinstance(item, dict) and "time" in item and "error" not in item
    except Exception:
        return False


async def _ru_probe_run(session, hostport, stop_ok, nodes):
    """Один запрос к check-host -> (ok_nodes, answered_nodes, res) или None, если API не ответил.
    Укладывается в лимиты: общий ограничитель скорости, бюджет запросов, редкий опрос, пауза после 429."""
    global _ru_api_fails, _ch_calls
    params = [("host", hostport)] + [("node", n) for n in nodes]
    rid = None
    for attempt in range(3):
        if not ru_budget_left():
            return None
        await _ch_slot()
        try:
            _ch_calls += 1
            async with session.get(f"{CHECK_HOST_API}/check-tcp", params=params, headers=_CH_HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 429:
                    try:
                        ra = float(r.headers.get("Retry-After", "0") or 0)
                    except ValueError:
                        ra = 0.0
                    _ch_throttle(ra)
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
    ok = answered = 0
    deadline = time.monotonic() + RU_RESULT_WAIT
    polls = 0
    while True:
        sched = RU_POLL_SCHEDULE
        await asyncio.sleep(sched[min(polls, len(sched) - 1)])
        polls += 1
        try:
            _ch_calls += 1
            async with session.get(f"{CHECK_HOST_API}/check-result/{rid}", headers=_CH_HEADERS,
                                   timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 429:
                    _ch_throttle(0.0)
                else:
                    res = await r.json(content_type=None)
        except Exception:
            pass
        if not isinstance(res, dict):
            res = {}
        ok, answered, _p = parse_ru_result(res, 1)
        total = max(len(res), len(nodes))
        pending = max(0, total - answered)
        if ok >= stop_ok:                              # достаточно — решение «хорошо»
            break
        if pending == 0 and answered:                  # ответили все
            break
        if ok == 0 and answered >= RU_DEAD_MIN_NODES:  # явно мертво: никто не достучался
            break
        if time.monotonic() >= deadline or not ru_budget_left():
            break

    if answered == 0:
        _ru_api_failed()
        return None
    _ru_api_fails = 0
    _ru_note(hostport, res)
    return ok, answered, res


_ru_disk = None                                # кэш вердиктов на диске: host:port -> {t, ok, ans, ms}


def _ru_disk_load():
    global _ru_disk
    if _ru_disk is None:
        _ru_disk = {}
        if RU_CACHE_FILE:
            try:
                data = json.loads(Path(RU_CACHE_FILE).read_text(encoding="utf-8"))
                now, ttl = time.time(), RU_CACHE_TTL_H * 3600
                _ru_disk = {k: v for k, v in data.items()
                            if isinstance(v, dict) and now - float(v.get("t", 0)) < ttl}
            except Exception:
                _ru_disk = {}
    return _ru_disk


def _ru_cache_get(hostport):
    v = _ru_disk_load().get(hostport)
    if not v:
        return None
    try:
        if v.get("ms"):
            _ru_ms[hostport] = float(v["ms"])
        _ru_st["cached"] = _ru_st.get("cached", 0) + 1
        return int(v["ok"]), int(v["ans"]), {}
    except Exception:
        return None


def _ru_cache_put(hostport, r):
    try:
        ok, answered, _res = r
        if answered >= 2:                      # вердикт по одному узлу — слишком шумный, не запоминаем
            _ru_disk_load()[hostport] = {"t": time.time(), "ok": ok, "ans": answered,
                                         "ms": round(_ru_ms.get(hostport, 0.0), 1)}
    except Exception:
        pass


def ru_cache_save():
    if not RU_CACHE_FILE or not _ru_disk:
        return
    try:
        items = sorted(_ru_disk.items(), key=lambda kv: kv[1].get("t", 0), reverse=True)[:RU_CACHE_MAX]
        p = Path(RU_CACHE_FILE)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(dict(items), ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[!] Кэш check-host не сохранён: {str(e)[:60]}")


async def ru_probe(session, hostport, stop_ok=None, cache=True, nodes=None):
    """-> (ok, answered, res) | None. С кэшем: один и тот же host:port не проверяется дважды
    (ни в этом запуске, ни в течение RU_CACHE_TTL_H часов — по файлу RU_CACHE_FILE)."""
    nodes = nodes or _ru_nodes
    stop_ok = stop_ok or RU_GOOD_OK
    if not cache:
        return await _ru_probe_run(session, hostport, stop_ok, nodes)
    fut = _ru_cache.get(hostport)
    if fut is None:
        hit = _ru_cache_get(hostport)
        if hit is not None:
            return hit
        fut = _ru_cache[hostport] = asyncio.ensure_future(_ru_probe_run(session, hostport, stop_ok, nodes))
    r = await fut
    if r is not None:
        _ru_cache_put(hostport, r)
    return r


async def ru_tcp_check(session, hostport, min_ok=None):
    """True/False — достучались ли min_ok узлов; None — не удалось узнать (для rescue / повторов)."""
    need = min_ok or RU_MIN_OK
    r = await ru_probe(session, hostport, stop_ok=need, cache=False)
    if r is None:
        return None
    ok, answered, _res = r
    return ok > 0 and ok >= min(need, answered)


async def ru_calibrate(session):
    """1) выкидывает мёртвые узлы check-host (контрольные хосты); 2) решает, верить ли check-host
    (закреплённые конфиги точно работают в РФ — если они не проходят, проверка ненадёжна)."""
    global _ru_nodes, _ru_untrusted
    try:
        if not _ru_nodes:
            return
        nodes = list(_ru_nodes)
        alive, got = set(), 0
        ctl = await asyncio.gather(*(ru_probe(session, h, stop_ok=len(nodes) + 1, cache=False, nodes=nodes)
                                     for h in RU_CONTROL_HOSTS), return_exceptions=True)
        for r in ctl:
            if isinstance(r, tuple):
                got += 1
                for node, val in (r[2] or {}).items():
                    if _ru_node_ok(val):
                        alive.add(node)
        if len(alive) >= 2:
            if len(alive) < len(nodes):
                print(f"[i] check-host: мёртвых узлов выкинуто {len(nodes) - len(alive)}")
            _ru_nodes = [n for n in nodes if n in alive]
        elif got:
            _ru_untrusted = True
            print("[!] check-host: узлы не достучались даже до контрольных хостов — используем только для ранжирования")
            return

        hosts = []
        for c in PINNED_CONFIGS:
            c = c.strip()
            if c.startswith(PROTOCOLS) and not c.startswith(HY2_SCHEMES):
                hp = _hostport_of(c)
                if hp and hp not in hosts:
                    hosts.append(hp)
        hosts = hosts[:RU_CALIB_MAX]
        if not hosts:
            return

        async def one(h):
            async with _ru_sem():
                return await ru_probe(session, h)

        res = [r for r in await asyncio.gather(*(one(h) for h in hosts), return_exceptions=True)
               if isinstance(r, tuple)]
        if len(res) < 3:
            return
        good = sum(1 for ok, ans, _r in res if ok > 0 and ok >= min(RU_MIN_OK, ans))
        rate = good / len(res)
        print(f"[i] Калибровка check-host по закреплённым: {good}/{len(res)} прошли")
        if rate < RU_CALIB_MIN_RATE:
            _ru_untrusted = True
            print("[!] check-host не пропускает даже заведомо рабочие конфиги — он ненадёжен: "
                  "только ранжирование, без отсева")
    except Exception as e:
        print(f"[!] Калибровка check-host не удалась: {str(e)[:80]}")


async def ru_start(session):
    """Загружает узлы и запускает калибровку в фоне. True — проверка «из РФ» доступна."""
    global _ru_nodes, _ru_calib_task
    if _ru_nodes:
        return True
    _ru_nodes = await ru_load_nodes(session)
    if not _ru_nodes:
        return False
    _ru_calib_task = asyncio.ensure_future(ru_calibrate(session))
    return True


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


_health = None
_health_dirty = False


def _health_load():
    global _health
    if _health is None:
        _health = {}
        if HEALTH_FILE:
            try:
                data = json.loads(Path(HEALTH_FILE).read_text(encoding="utf-8"))
                now, ttl = time.time(), HEALTH_TTL_D * 86400
                _health = {k: v for k, v in data.items()
                           if isinstance(v, dict) and now - float(v.get("t", 0)) < ttl}
            except Exception:
                _health = {}
    return _health


def health_note(config, ok):
    """Запоминает исход проверки: ok -> серия успехов +1 (провалы обнуляются), иначе наоборот."""
    global _health_dirty
    if not HEALTH_FILE:
        return
    hp = _hostport_of(config)
    if not hp:
        return
    h = _health_load()
    rec = h.get(hp) or {"ok": 0, "bad": 0, "t": 0}
    if ok:
        rec["ok"], rec["bad"] = min(rec["ok"] + 1, 99), 0
    else:
        rec["ok"], rec["bad"] = 0, min(rec["bad"] + 1, 99)
    rec["t"] = time.time()
    h[hp] = rec
    _health_dirty = True


def health_adjust(config):
    """Поправка к баллу по истории: недавние провалы — штраф, длинная серия успехов — бонус (мс)."""
    if not HEALTH_FILE:
        return 0.0
    hp = _hostport_of(config)
    rec = _health_load().get(hp) if hp else None
    if not rec:
        return 0.0
    if rec.get("bad"):
        _soft["мигал в прошлых запусках (штраф)"] += 1
        return HEALTH_FLAP_PENALTY_MS * min(int(rec["bad"]), HEALTH_FLAP_CAP)
    if rec.get("ok", 0) >= HEALTH_STABLE_STREAK:
        return -float(HEALTH_STABLE_BONUS_MS)
    return 0.0


def health_save():
    if not HEALTH_FILE or not _health_dirty or not _health:
        return
    try:
        items = sorted(_health.items(), key=lambda kv: kv[1].get("t", 0), reverse=True)[:HEALTH_MAX]
        p = Path(HEALTH_FILE)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(dict(items), ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[!] История стабильности не сохранена: {str(e)[:60]}")


def rank_score(config, latency):
    """Балл для сортировки внутри страны: пинг из США + RU-пинг × вес (ближе к РФ = выше).
    Теги скорости (❄️/⛄/🧊) по-прежнему считаются по «чистому» latency."""
    hp = _hostport_of(config)
    ru = _ru_ms.get(hp) if hp else None
    return latency + _risk.get(config, 0) + _ru_pen.get(config, 0) + (ru * RU_SCORE_WEIGHT if ru else 0.0)


def cap_hy2(items):
    """Оставляет не более MAX_HY2 лучших hy2 (UDP из РФ часто режется)."""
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


async def entry_risk_stage(session, items):
    """Для раннера НЕ в РФ: поправка балла по хостеру входа и пересортировка.
    Хостеры из зоны блокировок — штраф HOSTER_PENALTY_MS; вход в РФ (не CDN) — бонус RU_ENTRY_BONUS_MS.
    items: [(config, балл)] -> [(config, балл)]"""
    if not items or over_budget(0.75):
        return items
    ips = {}
    for c, _ in items:
        hp = get_host_port(c)
        if not hp:
            continue
        ip = _dns_cache.get(hp[0]) or (hp[0] if re.fullmatch(r"[0-9.]+", hp[0]) else None)
        if ip:
            ips[c] = ip
    if not ips:
        return items
    geo = await entry_geo_batch(session, set(ips.values()))
    risky = ru_in = 0
    out = []
    for c, sc in items:
        eg = geo.get(ips.get(c))
        if eg:
            if HOSTER_RISK_RE.search(eg[1]):
                sc += HOSTER_PENALTY_MS
                risky += 1
                _soft["хостер из зоны блокировок (штраф)"] += 1
            elif eg[0] == "RU" and not any(w in eg[1] for w in CDN_WORDS):
                sc = max(0.0, sc - RU_ENTRY_BONUS_MS)
                ru_in += 1
        out.append((c, sc))
    out.sort(key=lambda x: (ru_failed(x[0]), risk_key(x)))
    print(f"[i] Риск-скоринг входа: хостеры из зоны блокировок {risky} (штраф {HOSTER_PENALTY_MS} мс), "
          f"вход в РФ {ru_in} (бонус {RU_ENTRY_BONUS_MS} мс), с данными {len(geo)}/{len(set(ips.values()))}")
    return out


# ============================================================
# ГЕО ВЫХОДА
# Страна — Cloudflare trace через прокси (во время проверки), город — по IP выхода
# у бесплатных сервисов (только для итоговых конфигов). Если trace не ответил —
# страна по консенсусу нескольких сервисов.
# Город по-русски: сервисы с lang=ru, иначе словарь CITY_RU, иначе город не пишем.
# ============================================================

GEO_PROVIDERS = [
    ("ipinfo", "https://ipinfo.io/{ip}/json"),
    ("ipwho",  "https://ipwho.is/{ip}?lang=ru"),
    ("geojs",  "https://get.geojs.io/v1/ip/geo/{ip}.json"),
    ("dbip",   "https://api.db-ip.com/v2/free/{ip}"),
    ("ipapico", "https://ipapi.co/{ip}/json/"),
    ("ipapi",  "http://ip-api.com/json/{ip}?fields=status,countryCode,city&lang=ru"),
    ("sypex",  "https://api.sypexgeo.net/json/{ip}"),
]
CITY_PROVIDERS = ("ipwho", "ipapi", "geojs")   # по порядку: сначала те, что отдают русские названия

GEO_MIN_AGREE = 2              # минимум сервисов, согласных по стране (запасной путь)

_CYRILLIC = re.compile("[А-Яа-яЁё]")


def parse_geo(kind, data):
    try:
        if kind == "sypex":
            cc = (data.get("country") or {}).get("iso")
            c = data.get("city") or {}
            city = c.get("name_ru") or c.get("name_en")
        elif kind == "ipwho":
            if not data.get("success"):
                return None, None
            cc, city = data.get("country_code"), data.get("city")
        elif kind == "ipapi":
            if data.get("status") != "success":
                return None, None
            cc, city = data.get("countryCode"), data.get("city")
        elif kind == "ipinfo":
            cc, city = data.get("country"), data.get("city")
        elif kind == "geojs":
            cc, city = data.get("country_code"), data.get("city")
        elif kind == "ipapico":
            if data.get("error"):
                return None, None
            cc, city = data.get("country_code"), data.get("city")
        elif kind == "dbip":
            cc, city = data.get("countryCode"), data.get("city")
        else:
            return None, None
        if cc and len(cc) == 2 and cc.isalpha():
            return cc.upper(), city
    except Exception:
        pass
    return None, None


async def _geo_provider(session, idx, kind, tpl, ip):
    try:
        timeout = aiohttp.ClientTimeout(total=8.0)
        async with session.get(tpl.format(ip=ip), timeout=timeout) as resp:
            if resp.status != 200:
                return idx, None, None
            data = await resp.json(content_type=None)
        code, city = parse_geo(kind, data)
        return idx, code, city
    except Exception:
        return idx, None, None


def pick_city_ru(cities):
    """Из списка названий города выбирает русское; иначе переводит словарём; иначе None."""
    for c in cities:
        if _CYRILLIC.search(c):
            return c
    for c in cities:
        if c in CITY_RU:
            return CITY_RU[c]
    return None


async def city_lookup(session, ip, code):
    """Город по-русски для IP выхода. Страна уже известна (trace) — берём только город
    у того сервиса, чья страна совпала. Идём по сервисам по очереди до первого успеха."""
    if not ip or not code:
        return None
    for kind in CITY_PROVIDERS:
        for idx, (k, tpl) in enumerate(GEO_PROVIDERS):
            if k != kind:
                continue
            _, cc, city = await _geo_provider(session, idx, k, tpl, ip)
            if cc == code.upper() and city:
                ru = pick_city_ru([str(city).strip()])
                if ru:
                    return ru
    return None


async def geo_lookup(session, ip, extra_code=None):
    """Страна по КОНСЕНСУСУ нескольких сервисов (запасной путь, если trace не ответил).
    Возвращает (code, geo_name)."""
    if not ip:
        return None, None

    results = await asyncio.gather(*(
        _geo_provider(session, i, k, t, ip)
        for i, (k, t) in enumerate(GEO_PROVIDERS)
    ))

    votes = {}  # code -> [(priority, city)]
    for idx, code, city in results:
        if code:
            votes.setdefault(code, []).append((idx, city))
    if extra_code:
        votes.setdefault(extra_code.upper(), []).append((-1, None))
    if not votes:
        return None, None

    responded = sum(len(v) for v in votes.values())
    best = max(votes, key=lambda c: (len(votes[c]), -min(i for i, _ in votes[c])))
    agree = len(votes[best])

    # если ответили ≥2 сервиса, но двое не согласились — не верим никому
    if responded >= GEO_MIN_AGREE and agree < GEO_MIN_AGREE:
        return None, None

    cities = [str(c).strip() for _, c in sorted(votes[best], key=lambda x: x[0]) if c]
    city = pick_city_ru(cities)
    return best, make_geo_name(best, city)


# ============================================================
# КАСКАД: вход и выход в разных странах
# Страна выхода — по реальному выходному IP (она в названии конфига),
# страна ВХОДА — по IP сервера из конфига (host:port), пачкой через ip-api.com/batch.
# Серверы за CDN пропускаем.
# В названии: «{флаг входа} -> {флаг выхода} Страна — Город».
# ============================================================

_entry_geo_cache = {}


async def entry_geo_batch(session, ips):
    """ip -> (country_code, 'org as' в нижнем регистре). Результаты кэшируются на время запуска."""
    result = {}
    todo = []
    for ip in sorted(set(ips)):
        if ip in _entry_geo_cache:
            result[ip] = _entry_geo_cache[ip]
        else:
            todo.append(ip)
    for i in range(0, len(todo), 100):
        if i:
            await asyncio.sleep(4.5)  # лимит ip-api: 15 batch-запросов в минуту
        chunk = todo[i:i + 100]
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
                        result[d["query"]] = _entry_geo_cache[d["query"]] = (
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
# если ответ пустой — частая заглушка у подписок с привязкой к устройству;
# на последней попытке — без проверки SSL)
# ============================================================

def short_name(url):
    """Короткое имя источника для лога (только домен)."""
    name = urlparse(_norm_url(url)).netloc or url
    return name if len(name) <= 28 else name[:27] + "…"


def _norm_url(url):
    """Источник без схемы (raw.githubusercontent.com/...) aiohttp не открывает — добавляем https://."""
    u = url.strip()
    return u if "://" in u else "https://" + u


async def fetch_source(session, url):
    timeout = aiohttp.ClientTimeout(total=FETCH_TIMEOUT)
    last_err = None
    for attempt in range(FETCH_RETRIES):
        ssl_opt = False if attempt == FETCH_RETRIES - 1 else None
        try:
            async with session.get(_norm_url(url), headers=build_fetch_headers(attempt), timeout=timeout,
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

_bad_hosts = set()
_bad_nets = []


def load_bad_endpoints():
    """Читает bad_endpoints.txt (см. BAD_ENDPOINTS_FILE). Возвращает число записей."""
    paths = [Path(BAD_ENDPOINTS_FILE)]
    try:
        paths.append(Path(__file__).resolve().parent / Path(BAD_ENDPOINTS_FILE).name)
    except Exception:
        pass
    seen_paths, n = set(), 0
    for p in paths:
        try:
            rp = p.resolve()
            if rp in seen_paths or not p.is_file():
                continue
            seen_paths.add(rp)
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for raw in text.splitlines():
            tok = raw.split("#", 1)[0].strip().lower()
            if not tok:
                continue
            try:
                if "/" in tok:
                    _bad_nets.append(ipaddress.ip_network(tok, strict=False))
                else:
                    _bad_hosts.add(tok)
                n += 1
            except Exception:
                continue
    return n


def is_bad_endpoint(line):
    hp = get_host_port(line)
    if not hp:
        return False
    host, port = str(hp[0]).lower(), hp[1]
    if host in _bad_hosts or f"{host}:{port}" in _bad_hosts or f"[{host}]:{port}" in _bad_hosts:
        return True
    if _bad_nets:
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            return False
        return any(ip in net for net in _bad_nets if net.version == ip.version)
    return False


def rf_static_reject(line):
    """Причина отказа или None. Только признаки, которые в РФ режутся независимо от сервера."""
    try:
        if line.startswith(("vless://", "trojan://")):
            p = query_params(urlparse(line))
            default_sec = "tls" if line.startswith("trojan://") else "none"
            sec = str(first(p, "security") or default_sec).lower()
            net = str(first(p, "type") or "tcp").lower()
            if sec in ("", "none") and net in ("tcp", "raw"):
                return "голый TCP без TLS/Reality (режется DPI)"
        elif line.startswith("vmess://"):
            raw = b64decode_safe(line[len("vmess://"):])
            o = json.loads(raw) if raw else {}
            net = str(o.get("net") or "tcp").lower()
            tls = str(o.get("tls") or "").lower()
            if tls in ("", "none") and net in ("tcp", "raw"):
                return "голый TCP без TLS/Reality (режется DPI)"
    except Exception:
        return None
    return None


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


def _effective_working(working):
    """Сколько рабочих засчитываем для ранней остановки: страна с лимитом даёт не больше
    лимит × EARLY_STOP_MULT. Иначе проверка останавливалась, набрав 300 «американцев» (они быстрее по TCP
    и идут первыми), а остальные страны даже не проверялись — после лимита в подписке оставалось 10 конфигов."""
    if not (MAX_PER_COUNTRY or MAX_PER_COUNTRY_DEFAULT):
        return len(working)
    n = Counter(country_of(c) for c, _ in working)
    total = 0
    for code, k in n.items():
        cap = country_cap(code)
        total += min(k, cap * max(1, EARLY_STOP_MULT)) if cap else k
    return total


async def check_all(candidates, session=None):
    """Проверяет конфиги через xray / sing-box.
    Возвращает (working, failed): working — список (config, score_ms),
    failed — список реально проверенных, но нерабочих конфигов."""
    semaphore = asyncio.Semaphore(CONCURRENCY)
    working = []
    failed = []
    stop_at = TARGET_COUNT * EARLY_STOP_MULT if EARLY_STOP_MULT else None
    stop_event = asyncio.Event()
    done = 0
    total = len(candidates)

    async def worker(config):
        nonlocal done
        async with semaphore:
            if not stop_event.is_set() and over_budget(0.6):
                stop_event.set()
                print(f"    [{elapsed()}] бюджет времени (TIME_BUDGET_MIN={TIME_BUDGET_MIN:g}) — "
                      f"проверка ядром остановлена, ✓{len(working)}")
            if stop_event.is_set():
                return  # после ранней остановки не проверяем и не считаем нерабочим
            try:
                latency = await real_check(config)
            except Exception:
                latency = None
            done += 1
            if latency is not None:
                latency += _cheb_pen.get(config, 0) + health_adjust(config)
            if latency is not None and latency <= MAX_PING_MS:
                working.append((config, latency))
                if (session is not None and RU_CHECK and _ru_nodes and config not in _ru_pre
                        and len(_ru_pre) < min(RU_MAX_CHECKS, RU_PREFETCH) and not config.startswith(HY2_SCHEMES)):
                    _ru_pre[config] = asyncio.ensure_future(ru_eval(session, config))   # не ждём конца проверки
                if stop_at and not stop_event.is_set() and _effective_working(working) >= stop_at:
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
# УДАЛЕНИЕ ДУБЛЕЙ ПО РЕАЛЬНОМУ IP:ПОРТ И ПО ВЫХОДНОМУ IP
# Разные домены/названия на один и тот же ip:порт — это один сервер.
# Конфиги с одинаковым выходным IP — тоже считаем дублями.
# Из группы остаётся самый быстрый. Плюс не больше MAX_PER_SUBNET серверов
# из одной подсети /24 (чтобы «ферма» из 20 соседних IP не заняла всё место).
# ============================================================

def _subnet24(ip):
    if ip and re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip):
        return ".".join(ip.split(".")[:3])
    return None


async def dedupe_by_ip(items, taken=None):
    """items: список (config, latency), уже отсортированный по баллу.
    taken: множество (ip, port), которые уже заняты (закреплённые)."""
    seen = set(taken or ())
    per_subnet = defaultdict(int)

    hosts = {get_host_port(c)[0] for c, _ in items if get_host_port(c)}
    await asyncio.gather(*(resolve_ip(h) for h in hosts))

    result = []
    for config, latency in items:
        hp = get_host_port(config)
        if not hp:
            result.append((config, latency))
            continue
        ip = _dns_cache.get(hp[0]) or hp[0]
        keys = [(ip, hp[1])]
        if DEDUPE_BY_EXIT_IP and config in _exit_ip:
            keys.append(("exit", _exit_ip[config]))
        if any(k in seen for k in keys):
            continue
        sub = _subnet24(ip)
        if MAX_PER_SUBNET and sub and per_subnet[sub] >= MAX_PER_SUBNET:
            _reject("лимит на подсеть /24 (MAX_PER_SUBNET)")
            continue
        seen.update(keys)
        if sub:
            per_subnet[sub] += 1
        result.append((config, latency))
    return result


# ============================================================
# ОТБОР ЛУЧШИХ: проверка «из РФ» + повторный прогон ядра — ОДНОВРЕМЕННО
# Идём по кандидатам (уже по возрастанию балла) пачками. Каждый кандидат
# параллельно проверяется check-host'ом из РФ и повторным запуском ядра
# (отсекает «мигающие»). Остаются те, кто прошёл оба; набрали TARGET_COUNT — стоп.
# Раньше эти этапы шли друг за другом — теперь время считается как максимум, а не сумма.
# ============================================================

_RU_UNKNOWN = object()
_ru_pre = {}                                   # config -> Future проверки «из РФ» (стартует сразу после ядра)
_ru_st = {"checked": 0, "dropped": 0, "unknown": 0, "dead": 0, "weak": 0}


def ru_trusted():
    """Можно ли отсеивать по check-host. Предохранитель: слишком много «мёртвых» = он ненадёжен."""
    global _ru_untrusted
    if _ru_untrusted:
        return False
    c = _ru_st["checked"]
    if c >= RU_VALVE_MIN and _ru_st["dead"] > RU_VALVE_MAX_DEAD * c:
        _ru_untrusted = True
        print(f"[!] check-host назвал «мёртвыми» {_ru_st['dead']} из {c} — это подозрительно много, "
              f"верить перестаю: дальше только ранжирование, отсеянные вернутся")
        return False
    return True


async def ru_eval(session, config):
    """True / False / _RU_UNKNOWN. False — только при явном «мертво» (и если check-host надёжен).
    Частично доступные и медленные получают штраф в _ru_pen и возвращают True."""
    try:
        hp = get_host_port(config)
        if not RU_CHECK or not _ru_nodes or config.startswith(HY2_SCHEMES) or not hp:
            return True                            # UDP/нераспознанное — не проверить
        if _ru_api_dead:
            return _RU_UNKNOWN
        if _ru_calib_task is not None:
            await _ru_calib_task
        if not _ru_nodes:
            return True
        host, port = hp
        if RU_DEDUPE_BY_IP:
            ip = _dns_cache.get(host) or (host if re.fullmatch(r"[0-9.]+", host) else None)
            if ip:
                host = ip                              # домены на один IP — один запрос к check-host
        hostport = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
        if ((not ru_budget_left()) or over_budget(RU_TIME_FRAC)) \
                and hostport not in _ru_cache and hostport not in _ru_disk_load():
            _ru_pen[config] = max(_ru_pen.get(config, 0), RU_UNCHECKED_PENALTY_MS)
            _soft["лимит check-host / время (штраф)"] += 1
            return True
        async with _ru_sem():
            r = await ru_probe(session, hostport)
        _ru_st["checked"] += 1
        if r is None:
            _ru_st["unknown"] += 1
            return _RU_UNKNOWN
        ok, answered, _res = r
        if ok > 0 and ok >= min(RU_MIN_OK, answered):
            if RU_MAX_TCP_MS and _ru_ms.get(hostport, 0.0) > RU_MAX_TCP_MS:
                _ru_pen[config] = RU_SLOW_PENALTY_MS
                _soft["медленный TCP из РФ (штраф)"] += 1
            return True
        dead = ok == 0 and answered >= RU_DEAD_MIN_NODES
        if dead:
            _ru_st["dead"] += 1
            if ru_trusted():
                _ru_st["dropped"] += 1
                _reject("недоступен из РФ (check-host: ни один узел)")
                return False
        _ru_st["weak"] += 1
        _ru_pen[config] = RU_WEAK_PENALTY_MS * (2 if ok == 0 else 1)
        _soft["частично доступен из РФ (штраф)"] += 1
        return True
    except Exception:
        return _RU_UNKNOWN


def ru_failed(config):
    f = _ru_pre.get(config)
    try:
        return bool(f and f.done() and not f.cancelled() and f.result() is False)
    except Exception:
        return False


def country_of(config):
    """Страна выхода (Cloudflare trace из проверки) или '' — для лимита по странам."""
    return (_trace_loc.get(config) or "").upper()


def country_cap(code):
    if not code:
        return 0
    return int(MAX_PER_COUNTRY.get(code, MAX_PER_COUNTRY_DEFAULT) or 0)


def apply_country_cap(items):
    """Страховка на итоговый список [(config, балл)]: не больше лимита на страну (порядок сохраняется)."""
    if not (MAX_PER_COUNTRY or MAX_PER_COUNTRY_DEFAULT):
        return items
    n, out = Counter(), []
    for it in items:
        code = country_of(it[0])
        cap = country_cap(code)
        if cap and n[code] >= cap:
            _reject("лимит на страну (MAX_PER_COUNTRY)")
            continue
        n[code] += 1
        out.append(it)
    return out


# ============================================================
# РИСК БЛОКИРОВКИ В РФ ПО НАСТРОЙКАМ
# ============================================================

_risk = {}   # config -> добавка к баллу для сортировки (на значки скорости не влияет)


def rf_risk_ms(line):
    if not RF_RISK or line.startswith(HY2_SCHEMES):
        return 0
    ob = build_outbound(line)
    if not ob:
        return 0
    stream = ob.get("streamSettings") or {}
    security = stream.get("security")
    if security not in ("tls", "reality"):
        return 0
    pen = 0
    if stream.get("network") == "tcp":
        pen += RISK_RAW_TCP_MS
        if ob.get("protocol") == "vless":
            user = ob["settings"]["vnext"][0]["users"][0]
            if "vision" not in (user.get("flow") or ""):
                pen += RISK_NO_VISION_MS
    if security == "reality":
        sni = str(stream["realitySettings"].get("serverName") or "").lower()
        if RISK_BIG_SNI_RE.search(sni):
            pen += RISK_BIG_SNI_MS
    return pen


def risk_key(item):
    return item[1] + _risk.get(item[0], 0)


def _config_subnet(config):
    hp = get_host_port(config)
    if not hp:
        return None
    return _subnet24(_dns_cache.get(hp[0]) or hp[0])


# ============================================================
# ПРОВЕРКА ИЗ РФ ЧЕРЕЗ GLOBALPING
# ============================================================

_GP_NET_ERRORS = ("timeout", "timed out", "etimedout", "econnreset", "econnrefused",
                  "connection reset", "connection refused", "socket hang up", "ehostunreach", "enetunreach",
                  "socket disconnected before secure tls")   # ТСПУ рвёт рукопожатие по SNI


def gp_request(line):
    """Тело замера (без uuid и паролей) или None, если проверить нечем (UDP, нет адреса)."""
    hp = get_host_port(line)
    ob = build_outbound(line)
    if not hp or not ob:
        return None
    host, port = str(hp[0]), int(hp[1])
    stream = ob.get("streamSettings") or {}
    body = {"target": host, "locations": [{"country": "RU", "tags": ["eyeball-network"], "limit": GP_PROBES}]}
    if stream.get("security") in ("tls", "reality"):
        tls = stream.get("tlsSettings") or stream.get("realitySettings") or {}
        sni = str(tls.get("serverName") or host)
        request = {"method": "HEAD", "path": "/"}
        if re.search(r"[A-Za-z]", sni) and ":" not in sni:
            request["host"] = sni
        proto = "HTTP2" if stream.get("network") in ("grpc", "h2") else "HTTPS"
        body.update(type="http", measurementOptions={"protocol": proto, "port": port, "request": request})
    else:
        body.update(type="ping", measurementOptions={"protocol": "TCP", "port": port, "packets": 3})
    return body


def gp_verdict(kind, results):
    """'ok' | 'partial' | 'dead' | 'unknown' по ответам проб."""
    ok = blocked = 0
    for item in results or []:
        r = item.get("result") or {}
        if kind == "ping":
            if r.get("status") != "finished":
                continue
            if (r.get("stats") or {}).get("rcv"):
                ok += 1
            else:
                blocked += 1
        elif r.get("statusCode") or r.get("tls"):
            ok += 1                                   # TLS-рукопожатие прошло
        elif r.get("status") in ("failed", "finished"):
            text = str(r.get("rawOutput") or "").lower()
            if any(w in text for w in _GP_NET_ERRORS):
                blocked += 1                          # прочие ошибки (HTTP, ALPN) — не вердикт
    if ok:
        return "partial" if blocked else "ok"
    return "dead" if blocked >= min(2, GP_PROBES) else "unknown"


async def gp_measure(session, body):
    headers = {"Authorization": f"Bearer {GP_TOKEN}"} if GP_TOKEN else {}
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with session.post(GP_API, json=body, headers=headers, timeout=timeout) as r:
            if r.status == 429:
                return "limit"
            if r.status != 202:
                return "unknown"
            mid = (await r.json(content_type=None))["id"]
        for _ in range(20):
            await asyncio.sleep(1.0)
            async with session.get(f"{GP_API}/{mid}", headers=headers, timeout=timeout) as r:
                if r.status != 200:
                    continue
                data = await r.json(content_type=None)
            if data.get("status") != "in-progress":
                return gp_verdict(body["type"], data.get("results"))
    except Exception:
        pass
    return "unknown"


def gp_cache_load():
    if not GP_CACHE_FILE:
        return {}
    try:
        data = json.loads(Path(GP_CACHE_FILE).read_text(encoding="utf-8"))
        limit = time.time() - GP_CACHE_TTL_H * 3600
        return {k: v for k, v in data.items() if v["t"] > limit and v["v"] in ("ok", "partial", "dead")}
    except Exception:
        return {}


def gp_cache_save(data):
    if not GP_CACHE_FILE:
        return
    try:
        path = Path(GP_CACHE_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(path, json.dumps(data))
    except Exception as e:
        print(f"[!] Кэш Globalping не сохранён: {str(e)[:60]}")


async def gp_stage(session, items):
    """items: [(config, балл)] по возрастанию балла. Возвращает: сначала прошедшие из РФ, потом остальные."""
    sem = asyncio.Semaphore(GP_CONCURRENCY)
    cache, verdict = {}, {}
    spent, limited = 0, False
    disk = gp_cache_load()
    cached = set()

    async def one(config):
        nonlocal spent, limited
        body = gp_request(config)
        if body is None:
            return
        key = json.dumps(body, sort_keys=True)
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()   # в файл не пишем адреса
        if key not in cache and digest in disk:
            verdict[config] = disk[digest]["v"]
            cached.add(config)
            return
        if key not in cache:
            if limited or spent + GP_PROBES > GP_BUDGET:
                return
            spent += GP_PROBES

            async def run(b=body):
                async with sem:
                    return await gp_measure(session, b)

            cache[key] = asyncio.ensure_future(run())
        res = await cache[key]
        if res == "limit":
            limited = True
        else:
            verdict[config] = res
            if res in ("ok", "partial", "dead"):
                disk[digest] = {"v": res, "t": time.time()}

    def passed_enough():
        n = Counter(country_of(c) for c, _ in items if verdict.get(c) == "ok")
        return sum(min(k, country_cap(code) or k) for code, k in n.items()) >= TARGET_COUNT + GP_SPARE

    for i in range(0, len(items), 20):
        if passed_enough() or over_budget(0.8):
            break                       # лимит проверяется внутри one(): кэш читается и без него
        await asyncio.gather(*(one(c) for c, _ in items[i:i + 20]))

    gp_cache_save(disk)
    stat = Counter(verdict.values())
    judged = stat["ok"] + stat["partial"] + stat["dead"]
    valve = (judged >= GP_VALVE_MIN and stat["dead"] > GP_VALVE_MAX_DEAD * judged
             and stat["ok"] + stat["partial"] < GP_VALVE_MIN_ALIVE)
    dead_nets = set() if valve else {_config_subnet(c) for c, v in verdict.items() if v == "dead"}
    dead_nets.discard(None)
    good, rest = [], []
    for config, score in items:
        v = verdict.get(config)
        if v != "ok" and _config_subnet(config) in dead_nets:
            _risk[config] = _risk.get(config, 0) + RISK_DEAD_SUBNET_MS
        if v == "ok":
            good.append((config, score))
            continue
        if v == "dead" and not valve:
            _reject("из РФ недоступен (Globalping)")
            if config not in cached:
                health_note(config, False)
            continue
        _ru_pen[config] = GP_UNCHECKED_PENALTY_MS if v in (None, "unknown") else GP_PARTIAL_PENALTY_MS
        rest.append((config, score))
    rest.sort(key=lambda x: risk_key(x) + _ru_pen.get(x[0], 0))
    print(f"[i] Globalping (РФ): прошли {stat['ok']}, частично {stat['partial']}, мертво {stat['dead']}, "
          f"неясно {stat['unknown']}; из кэша {len(cached)}; потрачено тестов {spent}/{GP_BUDGET}"
          + (" (лимит API исчерпан)" if limited else "")
          + (" — слишком много «мёртвых», отсев отключён" if valve else ""))
    n = Counter(country_of(c) for c, _ in good)
    good_n = sum(min(k, country_cap(code) or k) for code, k in n.items())
    if GP_STRICT_MIN and good_n >= GP_STRICT_MIN:
        print(f"[i] Беру только прошедших из РФ ({good_n}); непроверенных и частичных отброшено: {len(rest)}")
        return good
    return good + rest


async def select_best(session, items):
    use_ru = RU_CHECK
    if use_ru:
        if not await ru_start(session):
            print("[!] check-host.net: российские узлы недоступны — проверка «из РФ» пропущена")
            use_ru = False
        else:
            if _ru_calib_task is not None:
                await _ru_calib_task
            print(f"[i] Проверка «из РФ»: узлы {', '.join(n.split('.')[0] for n in _ru_nodes)}"
                  f"{'' if ru_trusted() else ' (ненадёжна — только ранжирование)'}")

    cf_sem = asyncio.Semaphore(CONFIRM_CONCURRENCY)
    st = _ru_st
    good, weak, held, ru_rej = [], [], [], []      # held — check-host не ответил («неизвестно»)

    def enough():
        if len(good) >= TARGET_COUNT or len(good) + len(weak) >= TARGET_COUNT * 2:
            return True
        return _ru_api_dead and len(good) + len(held) >= TARGET_COUNT

    async def ru_ok(config):
        if not use_ru:
            return True
        t = _ru_pre.get(config)
        if t is None:
            if len(_ru_pre) >= RU_MAX_CHECKS:      # лимит запросов: не отсев, а штраф (раньше тут обрывался весь отбор)
                _ru_pen[config] = max(_ru_pen.get(config, 0), RU_UNCHECKED_PENALTY_MS)
                return True
            t = _ru_pre[config] = asyncio.ensure_future(ru_eval(session, config))
        return await t

    async def confirm_ok(config, first_score):
        if not CONFIRM_BEST:
            return first_score
        scores = [first_score - _deep_pen0.get(config, 0.0)]
        for i in range(CONFIRM_RUNS):
            if i:
                await asyncio.sleep(CONFIRM_PAUSE)   # пауза вне семафора — слот не занят
            async with cf_sem:
                try:
                    latency = await light_check(config, sustain=(i == CONFIRM_RUNS - 1))   # «длинный поток» — в последнем прогоне
                except Exception:
                    latency = None
            if latency is None or latency > MAX_PING_MS:
                health_note(config, False)
                return None
            base = scores[0]
            if CONFIRM_MAX_DRIFT and latency > base * CONFIRM_MAX_DRIFT and latency - base > 800:
                _reject("подтверждение: пинг «плывёт» (сервер перегружен / мигает)")
                health_note(config, False)
                return None
            scores.append(latency)
        health_note(config, True)
        return sum(scores) / len(scores) + speed_penalty(config) + deep_penalty(config)

    async def one(config, score):
        ru, avg = await asyncio.gather(ru_ok(config), confirm_ok(config, score))
        if avg is None:
            return
        if ru is False:
            ru_rej.append((config, avg))
        elif ru is _RU_UNKNOWN:
            held.append((config, avg))
        elif _ru_pen.get(config):
            weak.append((config, avg))
        else:
            good.append((config, avg))

    pending = list(items)
    seen_n = 0
    cap_on = bool(MAX_PER_COUNTRY or MAX_PER_COUNTRY_DEFAULT)
    while pending and not enough():
        if over_budget(0.9):
            print(f"    [{elapsed()}] бюджет времени — отбор остановлен: берём найденное")
            break
        need = max(1, TARGET_COUNT - len(good))
        size = need + CONFIRM_SPARE
        chunk, rest, quota = [], [], Counter()
        have = Counter(country_of(c) for c, _ in good + weak + held)    # уже подтверждено по странам
        for c, sc in pending:
            if len(chunk) >= size:
                rest.append((c, sc))
                continue
            code = country_of(c)
            cap = country_cap(code) if cap_on else 0
            if cap:
                if have[code] >= cap:                   # лимит страны уже набран подтверждёнными — выбрасываем
                    _reject("лимит на страну (MAX_PER_COUNTRY)")
                    continue
                if have[code] + quota[code] >= cap:     # места заняты теми, кто сейчас проверяется — оставим на потом
                    rest.append((c, sc))
                    continue
                quota[code] += 1
            chunk.append((c, sc))
        pending = rest
        if not chunk:
            break
        seen_n += len(chunk)
        await asyncio.gather(*(one(c, s) for c, s in chunk))
        print(f"    [{elapsed()}] подтверждено {len(good)}/{TARGET_COUNT} (+частично {len(weak)}) "
              f"(просмотрено {seen_n}/{len(items)}; из РФ: проверено {st['checked']}, "
              f"мертво {st['dead']}, неизвестно {st['unknown']})")

    if held and over_budget(0.95):                 # времени нет — не повторяем запросы, «неизвестные» в запас
        for it in held:
            _ru_pen[it[0]] = max(_ru_pen.get(it[0], 0), RU_UNCHECKED_PENALTY_MS)
        weak.extend(held)
        held = []
    if held:
        api_useless = _ru_api_dead or st["unknown"] >= 0.7 * max(1, st["checked"])
        if api_useless:
            if RU_FAIL_OPEN:
                good.extend(held)
                print(f"[!] check-host.net почти не отвечал — {len(held)} конфигов взято БЕЗ проверки «из РФ»")
        else:
            print(f"[i] check-host не ответил по {len(held)} конфигам — повторяю (если не ответит — в запас)")
            retry_sem = asyncio.Semaphore(2)
            recovered = 0

            async def again(item):
                nonlocal recovered
                c, _sc = item
                hp = _hostport_of(c)
                for attempt in range(max(1, RU_UNKNOWN_RETRIES)):
                    await asyncio.sleep(RU_UNKNOWN_RETRY_PAUSE * (attempt + 1))
                    if _ru_api_dead:
                        if RU_FAIL_OPEN:
                            good.append(item)
                        return
                    async with retry_sem:
                        res = await ru_tcp_check(session, hp)
                    if res is None:
                        continue
                    if res:
                        good.append(item)
                        recovered += 1
                    else:
                        _ru_pen[c] = RU_WEAK_PENALTY_MS
                        weak.append(item)
                    return
                _ru_pen[c] = RU_UNCHECKED_PENALTY_MS
                weak.append(item)                  # не ответил — не выкидываем, а в запас

            await asyncio.gather(*(again(it) for it in held))
            print(f"    [{elapsed()}] из «неизвестных» подтверждено {recovered} из {len(held)}")

    if _ru_api_dead:
        print("[!] check-host.net перестал отвечать — часть конфигов взята без проверки «из РФ»")

    result = sorted(good, key=lambda x: x[1])
    if len(result) < TARGET_COUNT and weak:
        weak.sort(key=lambda x: x[1] + _ru_pen.get(x[0], 0))
        result += weak[:TARGET_COUNT - len(result)]
        print(f"[i] Добрал «частично доступных из РФ» (с штрафом): {min(len(weak), TARGET_COUNT - len(good))}")
    if ru_rej and (not ru_trusted() or len(result) < RU_MIN_KEEP):
        for c, _a in ru_rej:
            _ru_pen[c] = _ru_pen.get(c, 0) + RU_DEAD_PENALTY_MS
        ru_rej.sort(key=lambda x: x[1])
        extra = ru_rej[:max(0, TARGET_COUNT - len(result))]
        result += extra
        print(f"[i] Вернул отсеянных check-host'ом ({'он ненадёжен' if not ru_trusted() else 'иначе подписка пуста'}): "
              f"{len(extra)}")
    result = apply_country_cap(result)
    if MAX_PER_COUNTRY or MAX_PER_COUNTRY_DEFAULT:
        cnt = Counter(country_of(c) or "?" for c, _ in result)
        print("[i] По странам выхода (лимит " + ", ".join(f"{k} ≤ {v}" for k, v in MAX_PER_COUNTRY.items())
              + f"): " + ", ".join(f"{k} {v}" for k, v in cnt.most_common(8)))
    return result


def _atomic_write(path, text):
    """Пишет файл целиком или не пишет вовсе (временный файл рядом + замена)."""
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _publish_regression(new_n, expected_n):
    """Строка-причина, если новый результат подозрительно мал по сравнению со старым файлом; иначе ''."""
    if not MIN_PUBLISH_RATIO:
        return ""
    try:
        old = OUTPUT_FILE.read_text(encoding="utf-8")
    except Exception:
        return ""                                   # старого файла нет — писать нечего сравнивать
    old_n = sum(1 for ln in old.splitlines() if ln.strip().startswith(PROTOCOLS))
    base = min(old_n, expected_n)
    if old_n >= 10 and new_n < MIN_PUBLISH_RATIO * base:
        return f"Новых конфигов {new_n} при ожидаемых ~{base} (было {old_n}) — похоже на сбой запуска."
    return ""


def interleave(a, b):
    """Чередует два списка: a1, b1, a2, b2, ... (чтобы hy2 не оказался
    в хвосте и не отрезался ранней остановкой)."""
    return [x for pair in itertools.zip_longest(a, b) for x in pair if x is not None]


# ============================================================
# СТРАНА ДЛЯ ДОВЕРЕННЫХ (без отсева) и запасные способы её узнать
# ============================================================

async def probe_country(line):
    """Узнаёт выходную страну через ядро. Не получилось — конфиг всё равно остаётся в подписке."""
    if line in _trace_loc or over_budget(0.95):
        return
    try:
        async with running_core(line) as port:
            if port is None:
                return
            conn = _proxy_connector(f"socks5://127.0.0.1:{port}")
            async with aiohttp.ClientSession(connector=conn) as sess:
                tr = await fetch_trace(sess)
                ip = tr[0] if tr else await fetch_ip(sess)
            if ip:
                _exit_ip[line] = ip
            if tr and tr[1]:
                _trace_loc[line] = tr[1]
    except Exception:
        pass


def original_name(line):
    """Название конфига из подписки-источника."""
    try:
        if line.startswith("vmess://"):
            return str(json.loads(b64decode_safe(line[len("vmess://"):])).get("ps") or "").strip()
        return unquote(line.split("#", 1)[1]).strip() if "#" in line else ""
    except Exception:
        return ""


def code_from_name(name):
    """Код страны по последнему флагу в названии или None."""
    flags = re.findall("[\U0001F1E6-\U0001F1FF]{2}", name)
    return "".join(chr(ord(ch) - 127397) for ch in flags[-1]) if flags else None


# ============================================================
# МУСОР: заглушки и рекламные «профили»
# ============================================================
JUNK_HOSTS = {"localhost", "example.com", "example.org", "t.me", "telegram.me"}
JUNK_NAME_RE = re.compile(
    r"(подписк\w* (истек|закончил|не активн)|трафик (закончил|исчерпан)|"
    r"обновите подписку|купить (vpn|впн|подписку)|subscription (expired|ended))", re.I)


def is_junk(line):
    """True — это не сервер: нулевой UUID, фиктивный адрес/порт или объявление вместо конфига."""
    try:
        hp = get_host_port(line)
        if not hp:
            return line.startswith(("vless://", "vmess://", "trojan://", "ss://"))
        host, port = str(hp[0]).strip("[]").lower(), int(hp[1])
        if port <= 1 or port > 65535 or host in JUNK_HOSTS:
            return True
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_global or ip.is_multicast:
                return True
        except ValueError:
            if "." not in host:
                return True
        if line.startswith("vmess://"):
            uid = str(json.loads(b64decode_safe(line[len("vmess://"):])).get("id", ""))
        else:
            uid = unquote(line.split("://", 1)[1].split("@", 1)[0]) if "@" in line else ""
        if uid and not uid.strip("0-"):          # 00000000-0000-... и подобное
            return True
        return bool(JUNK_NAME_RE.search(original_name(line)))
    except Exception:
        return False


# ============================================================
# MAIN
# ============================================================

async def main():
    global _my_ip, RU_CHECK, ON_RU, _ru_nodes, MAX_HY2, HARD_REASONS, SOFT_FAIL_LIMIT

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

        # раннер в России? Тогда проверка ядром — настоящая «из РФ», check-host не нужен
        if RU_RUNNER == "auto":
            tr0 = await fetch_trace(session)
            code0 = tr0[1] if tr0 else ""
            if not code0 and _my_ip:                 # trace не ответил / без страны — по IP через гео-сервисы
                try:
                    code0 = (await geo_lookup(session, _my_ip))[0] or ""
                except Exception:
                    code0 = ""
            ON_RU = code0 == "RU"
        else:
            ON_RU = bool(RU_RUNNER)
        if ON_RU:
            RU_CHECK = False
            print("[i] 🇷🇺 Раннер в РФ: проверка YouTube и скорости — реальная «из РФ» (check-host не нужен)")
            if STRICT_ON_RU:
                HARD_REASONS = tuple(HARD_REASONS) + ("Telegram не открывается", "нестабильный пинг (джиттер)")
                SOFT_FAIL_LIMIT = 0
                print("[i] Строгий режим (раннер в РФ): Telegram и стабильность — жёстко, мягкого прощения нет")
        else:
            print("[i] Раннер не в РФ: YouTube и скорость мерятся из-за границы, доступность из РФ — по check-host "
                  "(для полной уверенности запускай с российского раннера)")
            print("[!] Новая блокировка ТСПУ (обрыв данных после ~16 КБ при живом TCP) из-за границы не видна и "
                  "check-host её не ловит: включён риск-скоринг хостеров, hy2 урезан до "
                  f"{HY2_MAX_NON_RU}. Настоящую проверку даёт только раннер в РФ (RU_RUNNER=1 / CANDIDATES_URL).")
            MAX_HY2 = min(MAX_HY2, HY2_MAX_NON_RU) if MAX_HY2 else HY2_MAX_NON_RU

        # ---------- 1. скачиваем ВСЕ подписки ----------
        lte_task = asyncio.ensure_future(load_lte_lists(session))   # белые списки для 📶
        stage("Скачиваю подписки...")
        for u in _expired_sources:
            print(f"[i] Источник истёк ({SOURCE_EXPIRES.get(u)}) и пропущен: {mark_of(u)} {short_name(u)}")
        results = await asyncio.gather(*(fetch_source(session, u) for u in SOURCES),
                                       return_exceptions=True)

        all_configs = []
        source_of = {}  # ключ конфига -> url источника (первого, где он встретился)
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

        # ---------- 2. удаляем дубликаты (до проверки — экономит время) ----------
        # закреплённые никогда не удаляются; из подписок убираются только те,
        # что уже есть среди закреплённых или повторяются внутри подписок
        pinned = [c.strip() for c in PINNED_CONFIGS if c.strip()]
        pinned_protos = [c for c in pinned if c.startswith(PROTOCOLS)]
        seen = {dedupe_key(c) for c in pinned_protos}
        seen_settings = {settings_key(c) for c in pinned_protos} if DEDUPE_BY_SETTINGS else set()

        # доверенные источники забираем ДО фильтров ("all" — первыми)
        trusted, need_tcp = [], []
        got = {r[0]: [c for c in r[1] if not is_junk(c)] for r in results if isinstance(r, tuple)}
        for url, mode in sorted(TRUSTED_SOURCES.items(), key=lambda x: x[1] != "all"):
            for c in got.get(url, []):
                k = dedupe_key(c)
                if k in seen:
                    continue
                if mode == "all" or c.startswith(HY2_SCHEMES + ("tuic://",)):
                    seen.add(k)
                    trusted.append(c)
                else:
                    need_tcp.append(c)
        pings = dict(await tcp_filter(trusted + need_tcp))
        for c in need_tcp:
            k = dedupe_key(c)
            if c in pings and k not in seen:
                seen.add(k)
                trusted.append(c)
        trusted = [(c, pings.get(c, 1000.0)) for c in trusted]
        if DEDUPE_BY_SETTINGS:
            seen_settings.update(settings_key(c) for c, _ in trusted)
        print(f"[i] Из доверенных источников взято без проверки ядром: {len(trusted)}")

        unique = []
        same_settings = 0
        clean = [c for c in all_configs if not is_junk(c)]
        print(f"[i] Мусорных/рекламных профилей убрано: {len(all_configs) - len(clean)}")
        for c in clean:
            k = dedupe_key(c)
            if k in seen:
                continue
            seen.add(k)
            if DEDUPE_BY_SETTINGS:
                sk = settings_key(c)
                if sk in seen_settings:
                    same_settings += 1      # те же настройки, другой uuid/пароль
                    _siblings[sk].append(c)  # запасной, если у первого uuid просрочен
                    continue
                seen_settings.add(sk)
            unique.append(c)

        print(f"[i] После удаления дубликатов: {len(unique)} "
              f"(из них одинаковых настроек с другим uuid убрано: {same_settings})")

        # чёрный список клиента и голый Shadowsocks — до проверки (не тратим на них время)
        n_bad_file = load_bad_endpoints()
        if n_bad_file or not SS_PLAIN_ALLOWED:
            kept, bad_n, ss_n = [], 0, 0
            for c in unique:
                if is_bad_endpoint(c):
                    bad_n += 1
                    _reject("в чёрном списке клиента (bad_endpoints.txt)")
                    continue
                if not SS_PLAIN_ALLOWED and is_plain_ss(c):
                    ss_n += 1
                    _reject("голый Shadowsocks (в РФ режется по сигнатуре)")
                    continue
                kept.append(c)
            unique = kept
            print(f"[i] Чёрный список ({n_bad_file} записей): убрано {bad_n}; "
                  f"голый Shadowsocks: убрано {ss_n}; осталось {len(unique)}")

        # Cheburcheck: реестр РКН / заблокированные CDN — до тяжёлой проверки (экономит время)
        if CHEBUR_CHECK and await load_cheburcheck(session):
            unique = await cheburcheck_filter(unique)

        if RF_STATIC_FILTER:
            kept, n_static = [], 0
            for c in unique:
                why = rf_static_reject(c)
                if why:
                    n_static += 1
                    _reject(why)
                    continue
                kept.append(c)
            unique = kept
            print(f"[i] Статический фильтр РФ: убрано {n_static}; осталось {len(unique)}")

        if BOGON_FILTER:
            kept, n_bogon = [], 0
            for c in unique:
                why = bogon_reject(c)
                if why:
                    n_bogon += 1
                    _reject(why)
                    continue
                kept.append(c)
            unique = kept
            if n_bogon:
                print(f"[i] Мусорные адреса (локальные IP / служебные имена / битые порты): убрано {n_bogon}; осталось {len(unique)}")

        # что проверяем: vless/vmess/trojan/ss через xray, hy2 через sing-box
        xray_cands = [c for c in unique if c.startswith(XRAY_SUPPORTED)]
        hy2_cands = [c for c in unique if c.startswith(HY2_SCHEMES)] if hy2_enabled else []
        skipped = len(unique) - len(xray_cands) - len(hy2_cands)
        if skipped:
            what = "tuic/ssr" if hy2_enabled else "hy2/tuic/ssr"
            print(f"[i] Без проверки ({what}): {skipped}")

        if not xray_cands and not hy2_cands and not trusted:
            print("[x] Нет конфигов для проверки.")
            return

        # статистика по источникам: url -> [проверено, нерабочих]
        stats = {}

        def count(config, ok):
            s = stats.setdefault(source_of.get(dedupe_key(config)), [0, 0])
            s[0] += 1
            if not ok:
                s[1] += 1

        # ---------- 3. быстрая TCP-проверка (только не-hy2) ----------
        alive = []
        if xray_cands:
            stage(f"TCP: проверяю {len(xray_cands)}...")
            alive = await tcp_filter(xray_cands)
            alive_set = {c for c, _ in alive}
            for c in xray_cands:
                if c not in alive_set:
                    count(c, False)
            print(f"[i] TCP ок: {len(alive)} из {len(xray_cands)}")
        # самые быстрые по TCP проверяем первыми
        alive.sort(key=lambda x: x[1])
        tcp_ok = [c for c, _ in alive]

        if hy2_cands:
            print(f"[i] Hy2 (UDP, без TCP-проверки): {len(hy2_cands)}")

        candidates = interleave(tcp_ok, hy2_cands)
        if not candidates and not trusted:
            print("[x] Ни один сервер не ответил по TCP.")
            return

        # ---------- 3.1 реальная проверка (быстрый шлюз — её первый шаг) ----------
        stage(f"Реальная проверка: {len(candidates)} "
              f"(xray: {len(tcp_ok)}, hy2: {len(hy2_cands)})...")
        if RU_CHECK and not _ru_nodes:
            if await ru_start(session):                    # check-host идёт параллельно с проверкой ядром
                print(f"[i] Проверка «из РФ» идёт параллельно: узлы {', '.join(n.split('.')[0] for n in _ru_nodes)}")
        working, failed = await check_all(candidates, session)
        if SIBLING_RETRY and failed and not over_budget(SIBLING_BUDGET_FRAC):
            alts, seen_sk = [], set()
            for c in failed:
                if c in _infra_failed or c.startswith(HY2_SCHEMES):
                    continue                       # не вина uuid / UDP: запасной не поможет
                sk = settings_key(c)
                if sk in seen_sk:
                    continue
                seen_sk.add(sk)
                if _siblings.get(sk):
                    alts.append(_siblings[sk].pop(0))
                if len(alts) >= SIBLING_MAX:
                    break
            if alts:
                print(f"[i] Запасные uuid: у {len(alts)} упавших серверов есть другой uuid с теми же настройками — проверяю")
                w2, f2 = await check_all(alts, session)
                working.extend(w2)
                failed.extend(f2)
                print(f"    запасных рабочих: {len(w2)} из {len(alts)}")
        if _core_errs:
            print("[i] Примеры ошибок ядра при старте:")
            for _k, _what, _msg in _core_errs:
                print(f"    {_what}: {_msg}")
        for c, _ in working:
            count(c, True)
        for c in failed:
            count(c, False)
            if c not in _infra_failed:
                health_note(c, False)
        hy2_ok = sum(1 for c, _ in working if c.startswith(HY2_SCHEMES))
        print(f"[✓] Рабочих: {len(working)} (из них hy2: {hy2_ok})")

        if not working and not trusted:
            print("[x] Рабочих конфигов нет.")
            if _fail:
                print("\n[i] Причины отказов:")
                for reason, n in _fail.most_common():
                    print(f"    {n:>5}  {reason}")
            return

        # ---------- 4. лучшие по баллу: без дублей, «из РФ» + повторная проверка ----------
        for c, _ in working:
            _risk[c] = rf_risk_ms(c)
        working.sort(key=risk_key)
        print(f"[i] Риск по настройкам (ниже в списке): {sum(1 for c, _ in working if _risk[c])} из {len(working)}")

        if _ru_pre:                                    # check-host уже считался в фоне — дожидаемся
            await asyncio.gather(*_ru_pre.values(), return_exceptions=True)
            n_dead = sum(1 for c, _ in working if ru_failed(c))
            # не выкидываем: «мёртвые» по check-host уходят в конец (окончательное решение — в select_best)
            working.sort(key=lambda x: (ru_failed(x[0]), risk_key(x)))
            print(f"[i] check-host: мертво {n_dead} из {len(working)}, частично {_ru_st['weak']}, "
                  f"неизвестно {_ru_st['unknown']} (отсев — только если check-host надёжен)")

        # IP:порт закреплённых тоже считаем занятыми
        taken = set()
        for c in pinned:
            if not c.startswith(PROTOCOLS):
                continue
            hp = get_host_port(c)
            if hp:
                ip = await resolve_ip(hp[0])
                taken.add((ip or hp[0], hp[1]))

        before = len(working)
        working = await dedupe_by_ip(working, taken)
        print(f"[i] Убрал дубли и «фермы» подсетей: {before - len(working)} (осталось {len(working)})")

        working = cap_hy2(working)
        if ENTRY_RISK and not ON_RU:
            working = await entry_risk_stage(session, working)

        if MIN_SPEED_MBPS:
            stage(f"Замер скорости (цель ≥ {MIN_SPEED_MBPS:g} МБ/с): {len(working)} кандидатов...")
            working = await speed_stage(working)
            if not working and not trusted:
                print("[x] После замера скорости рабочих не осталось.")
                if _fail:
                    print("\n[i] Причины отказов:")
                    for reason, n in _fail.most_common():
                        print(f"    {n:>5}  {reason}")
                return

        if GP_CHECK and not ON_RU:
            stage("Проверка из РФ (Globalping)...")
            working = await gp_stage(session, working)

        stage("Отбор лучших (повторный прогон)...")
        best = await select_best(session, working)
        if trusted:
            stage(f"Определяю выходные страны доверенных: {len(trusted)}...")
            await asyncio.gather(*(probe_country(c) for c, _ in trusted))
        best = trusted + best
        speeds = sorted(_deep_kbps[c] for c, _ in best if c in _deep_kbps)
        if speeds:
            print(f"[i] Скорость загрузки через туннель у отобранных (КБ/с): медиана {statistics.median(speeds):.0f}, "
                  f"худший {speeds[0]:.0f}, лучший {speeds[-1]:.0f}")
        sus = sorted(_sustain_kbps[c] for c, _ in best if c in _sustain_kbps)
        if sus:
            print(f"[i] Длинный поток (~{SUSTAIN_SECONDS:g} с) у отобранных, КБ/с: медиана {statistics.median(sus):.0f}, "
                  f"худший {sus[0]:.0f}, лучший {sus[-1]:.0f}")
        print(f"[i] Беру лучших: {len(best)}")

        if best and SOURCE_MARK_ENABLED:
            by_src = Counter(source_of.get(dedupe_key(c)) for c, _ in best)
            top = ", ".join(f"{mark_of(u)} {short_name(u)} — {n}" for u, n in by_src.most_common() if u)
            print(f"[i] В подписку попало по источникам: {top}")
            zero = [u for u in SOURCES if u not in by_src and u != CANDIDATES_URL]
            if zero:
                print("[i] Источники БЕЗ единого конфига в подписке (кандидаты на удаление): "
                      + ", ".join(f"{mark_of(u)} {short_name(u)}" for u in zero))

        if not best:
            print("[x] После отбора рабочих не осталось.")
            if _fail:
                print("\n[i] Причины отказов:")
                for reason, n in _fail.most_common():
                    print(f"    {n:>5}  {reason}")
            return

        # ---------- 5. страна/город по реальному выходному IP + каскады ----------
        await lte_task                                  # белые списки для 📶
        stage("Определяю страны, города и каскады...")
        geo_sem = asyncio.Semaphore(GEO_CITY_CONCURRENCY)

        async def geo_one(config):
            code = _trace_loc.get(config)             # страна — Cloudflare trace (из проверки)
            exit_ip = _exit_ip.get(config)
            async with geo_sem:
                if code:
                    city = await city_lookup(session, exit_ip, code)
                    return code, make_geo_name(code, city)
                if exit_ip:                           # trace не ответил — консенсус сервисов
                    return await geo_lookup(session, exit_ip)
            return None, None

        async def entry_stage():
            entry_ip = {}
            hosts = {get_host_port(c)[0] for c, _ in best if get_host_port(c)}
            await asyncio.gather(*(resolve_ip(h) for h in hosts))
            for c, _ in best:
                hp = get_host_port(c)
                if hp and _dns_cache.get(hp[0]):
                    entry_ip[c] = _dns_cache[hp[0]]
            geo = await entry_geo_batch(session, entry_ip.values()) if entry_ip else {}
            return entry_ip, geo

        geos, (entry_ip, entry_geo) = await asyncio.gather(
            asyncio.gather(*(geo_one(c) for c, _ in best)),
            entry_stage(),
        )

        items = []  # (country_name, latency, renamed_line)
        cascades = 0
        gemini_n = 0
        for (config, latency), (code, name) in zip(best, geos):
            exit_known = bool(code)                   # страна измерена через туннель
            if not code:                              # не измерили: флаг из названия, потом IP сервера
                orig = original_name(config)
                code = code_from_name(orig)
                if code:
                    name = make_geo_name(code, None)
                else:
                    hit = entry_geo.get(entry_ip.get(config))
                    if hit and not any(w in hit[1] for w in CDN_WORDS):
                        code, name = hit[0], make_geo_name(hit[0], None)
            # из исходного названия убираем ссылки и @каналы
            final_name = name or re.sub(r"(https?://|t\.me/|@)\S+", "", original_name(config)).strip() or "🌐 Сервер"

            # каскад: страна ВХОДА (сервер из конфига) ≠ страна выхода; вход не за CDN
            ip = entry_ip.get(config)
            eg = entry_geo.get(ip) if ip else None
            if exit_known and eg and ip != _exit_ip.get(config) and eg[0] != code.upper() \
                    and not any(w in eg[1] for w in CDN_WORDS):
                final_name = f"{get_country_flag(eg[0])} -> {final_name}"  # {флаг входа} -> {флаг выхода} ...
                cascades += 1

            if winter:
                final_name += f" {winter_tag(latency)}"
            if LTE_TAG_ENABLED and is_lte(config, entry_ip.get(config)):
                final_name += f" {LTE_TAG}"             # 📶 белые списки
            if GEMINI_CHECK and _gemini.get(config):
                final_name += f" {GEMINI_TAG}"          # Gemini — самым последним
                gemini_n += 1
            if SOURCE_MARK_ENABLED:
                tag = source_tag(config)
                if tag:
                    final_name += f" {tag}"                 # источник — в самом конце

            country_key = get_country_name(code) if code else "я_Неизвестно"  # неизвестные — в конец
            items.append((country_key, rank_score(config, latency), rename_config(config, final_name)))

        print(f"[i] Каскадов: {cascades}, Gemini {GEMINI_TAG}: {gemini_n}")

        # группируем по стране, внутри страны — по баллу
        items.sort(key=lambda x: (x[0], x[1]))
        renamed = [line for _, _, line in items]

    # ---------- 6. сохраняем ----------
    header = winter_header(pinned) if winter else pinned
    final_list = header + renamed

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    keep_old = _publish_regression(len(pinned_protos) + len(renamed), len(pinned_protos) + TARGET_COUNT)  # доверенные идут сверх TARGET_COUNT
    if not keep_old:
        _atomic_write(OUTPUT_FILE, "\n".join(final_list) + "\n")

    print()
    print_stage_times()
    print(f"[✓] Готово за {elapsed()}: {len(final_list)} (закр. {len(pinned)} + {len(renamed)})")
    if keep_old:
        print(f"[!] {keep_old} Старый {OUTPUT_FILE} оставлен как есть (MIN_PUBLISH_RATIO=0 — отключить защиту).")
    else:
        print(f"[✓] Файл: {OUTPUT_FILE}")
    ru_cache_save()
    health_save()
    if RU_CHECK and (_ch_calls or _ru_st.get("cached")):
        print(f"[i] check-host: запросов {_ch_calls}/{RU_API_BUDGET or '∞'}, из кэша {_ru_st.get('cached', 0)}, "
              f"пауз из-за 429: {_ru_st.get('throttled', 0)}")

    # ---------- 7. почему отсеивались ----------
    if _fail:
        print("\n[i] Причины отказов (подсказка, какой порог ослабить):")
        for reason, n in _fail.most_common():
            print(f"    {n:>5}  {reason}")

    if GEMINI_CHECK and _gem_why:
        print(f"\n[i] Gemini {GEMINI_TAG}: итоги проверок (по всем прогонам):")
        for reason, n in _gem_why.most_common():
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
        "### PizdukVPN ЧС ❄️",
        f"- Время: **{elapsed()}**",
        f"- В подписке: **{len(renamed)}** (закреплённых {len(pinned)})",
        f"- Каскадов: {cascades}, Gemini {GEMINI_TAG}: {gemini_n}",
        f"- check-host: запросов {_ch_calls}/{RU_API_BUDGET or '∞'}, из кэша {_ru_st.get('cached', 0)}, 429: {_ru_st.get('throttled', 0)}",
    ] + [f"- {n} × {reason}" for reason, n in _fail.most_common(5)])


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[!] Остановлено.")
