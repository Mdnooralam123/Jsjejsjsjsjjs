#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════════════════
#  main.py — ALL-IN-ONE (core + match + web panel)
#  Run: python main.py    → http://localhost:8080
# ═══════════════════════════════════════════════════════════════════════════

import os
import sys
import re
import ssl
import json
import time
import uuid
import hmac
import string
import base64
import random
import hashlib
import asyncio
import socket
import struct
import threading
import traceback
import math
import warnings
import itertools
from datetime import datetime

import aiohttp
from aiohttp import web
import requests
import urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# ── protobuf (optional but recommended) ─────────────────────────────────────
try:
    import MajorloginReqBuild_pb2
    import PorTs_pb2
    from MajorloginResp_pb2 import MajorLoginRes as MajorLoginResponse
    HAS_PB2 = True
except ImportError:
    HAS_PB2 = False
    MajorloginReqBuild_pb2 = None
    PorTs_pb2 = None
    MajorLoginResponse = None

try:
    from protobuf_decoder.protobuf_decoder import Parser
    HAS_PARSER = True
except ImportError:
    HAS_PARSER = False
    Parser = None

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore")


# ═══════════════════════════════════════════════════════════════════════════
#  REGION CONFIG
# ═══════════════════════════════════════════════════════════════════════════
REGION_LIST = ["IND", "ID", "TH", "ME", "EUROPE", "VN", "BD", "PK",
               "TW", "RU", "NA", "SAC", "BR", "SG", "US"]

REGION_LANG = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th",
    "BD": "bn", "PK": "ur", "TW": "zh", "EUROPE": "fr", "RU": "ru",
    "NA": "na", "SAC": "es", "BR": "pt", "SG": "ms", "US": "us",
}

REGION_GROUP = {
    "IND": "IND",
    "BR": "AMERICA", "US": "AMERICA", "NA": "AMERICA", "SAC": "AMERICA",
    "ID": "OTHERS", "TH": "OTHERS", "ME": "OTHERS", "EUROPE": "OTHERS",
    "VN": "OTHERS", "BD": "OTHERS", "PK": "OTHERS", "TW": "OTHERS",
    "RU": "OTHERS", "SG": "OTHERS",
}

REGION_URLS = {
    "IND": {"server": "https://loginbp.ppmainecoonghj.com/",
            "client": "https://client.ind.freefiremobile.com/"},
    "AMERICA": {"server": "https://loginbp.ppmainecoonghj.com/",
                "client": "https://client.us.freefiremobile.com/"},
    "OTHERS": {"server": "https://loginbp.ppmainecoonghj.com/",
               "client": "https://clientbp.ggpolarbear.com/"},
}


def region_byte(region):
    reg = str(region or "IND").upper()
    if reg == "IND":
        return 0x14
    if reg == "BD":
        return 0x19
    return 0x15


def region_prefix(region, kind="online"):
    reg = str(region or "IND").upper()
    if reg == "BD":
        return "7119" if kind == "online" else "9219"
    if reg == "IND":
        return "7114" if kind == "online" else "9214"
    return "7115" if kind == "online" else "9215"


# ═══════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════
APP_ID = 100067
CLIENT_TYPE = 2
SOURCE = 2
SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

GARENA_BASE = "https://100067.connect.garena.com/api/v2/oauth"
REGISTER_URL = f"{GARENA_BASE}/guest:register"
GRANT_URL = f"{GARENA_BASE}/guest/token:grant"
DATADOME_URL = "https://datadome.garena.com/js/"
VER_URL_BASE = "https://version.ggwhitehawk.com/live/ver.php"
PLAYSTORE_URL = "https://play.google.com/store/apps/details?id=com.dts.freefireth&hl=en&gl=US"

MIN_REGISTER_INTERVAL = 1.0
REGISTER_BACKOFF_START = 10.0
REGISTER_BACKOFF_MAX = 60.0
REGISTER_MAX_RETRIES = 6
DATADOME_MAX_RETRIES = 4
VER_MAX_ATTEMPTS = 3

USER_AGENT_MSDK = "GarenaMSDK/4.0.44(V2538 ;Android 16;en;US;app 1.132.1 2019121227;)"
USER_AGENT_UNITY = "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
USER_AGENT_WEB = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

SESSION_HASH = "1ac4b80ecf0478a44203bf8fac6120f5"

ACCOUNTS_FILE = "accs.txt"
CLAN_TRACKER_FILE = "clan_tracker.json"
UDP_LOG_FILE = "udp_logs.txt"
SQUAD_ACCOUNTS_FILE = "squad_accounts.json"

REGION = "IND"
LANG_CODE = "hi"

SETTLE_AFTER_ALL_JOIN = 1.5
SQUAD_PLAYERS = 4
SQUAD_TIMEOUT = 600

MOVE_HZ = 15.0
MOVE_INTERVAL = 1.0 / MOVE_HZ
DASH_VEL = 501
STEP_PER_TICK = DASH_VEL / (MOVE_HZ * 0.1)
STICK_DIST = 150.0
CHASE_Y_LERP = 0.5
POSE_STANDING = 0
POSE_DASHING = 2
CMD_PLAYER_STATE_UPLOAD = 2001
CHAT_FOLLOW_TRIGGERS = (1, 2)

JHUND_MAX_AGE = 10.0
JHUND_DASH_DIST = 6000.0
JHUND_SLOT_MIN = 120.0
JHUND_SLOT_MAX = 260.0
LEADER_DEADZONE = 220.0

SEND_HZ = 10.0
MOVE_INTERVAL_BD = 1.0 / SEND_HZ
WALK_SPEED = 5150.0
STEP_PER_TICK_BD = WALK_SPEED / SEND_HZ
ZONE_RADIUS_SCALE = 1000.0

CMD_PLAYER_JOIN = 101
CMD_MATCH_END = 103
CMD_DEAD = 107
CMD_SAFE_ZONE = 117
CMD_SERVER_TIME = 2000
CMD_MY_STATE = 2001
CMD_OTHER_STATES = 2012
CMD_QUICK_CHAT = 551
CMD_GRI_SYNC = 1901

PHASE_PREPARE = 1
PHASE_FIGHT = 3
QUICK_CHAT_FOLLOW = 1
QUICK_CHAT_HELP = 2

_PLAY_VERSION = "1.132.13"
_OB_VERSION = "OB55"

MATCH_MAX_LIFETIME = 700.0
MATCH_INFO_TIMEOUT = 60.0

HARDCODED_CONFIG = {
    "latest_release_version": "OB55",
    "remote_version": "1.132.13",
    "cdn_url": "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/",
    "abhotupdate_cdn_url": "https://core-bs.ggpolarbear.com/live/ABHotUpdates/",
    "client_ip": "103.200.36.133",
    "vercfg_sign": "1.f46ddde8bb35d74e",
    "region": REGION,
    "lang": LANG_CODE,
    "country_code": REGION,
    "server_url": "https://loginbp.ppmainecoonghj.com/",
    "client_url": "https://client.ind.freefiremobile.com/",
}

_print_lock = threading.Lock()
_file_lock = threading.Lock()
_gate_lock = threading.Lock()
_dd_lock = threading.Lock()
_count_lock = threading.Lock()
_log_lock = threading.Lock()

_last_register_time = 0.0
_success_count = 0
_failure_count = 0
_dd_session_cookie = None
_dd_expires_at = 0.0


# ═══════════════════════════════════════════════════════════════════════════
#  BASIC HELPERS
# ═══════════════════════════════════════════════════════════════════════════
def _log(line):
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    with _log_lock:
        print(f"[{ts}] {line}", flush=True)
        try:
            with open(UDP_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"[{ts}] {line}\n")
        except Exception:
            pass


def _tag(i, n):
    return f"{i:>2}/{n}"


def gen_nickname(prefix="vai"):
    chars = string.ascii_lowercase + string.digits
    return f"{prefix}_{''.join(random.choices(chars, k=4))}"


def enc_aes(data):
    return AES.new(KEY, AES.MODE_CBC, IV).encrypt(pad(data, 16))


def dec_aes(data):
    try:
        return unpad(AES.new(KEY, AES.MODE_CBC, IV).decrypt(data), 16)
    except ValueError:
        return AES.new(KEY, AES.MODE_CBC, IV).decrypt(data)


def sign_body(body):
    return hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()


def encode_open_id(open_id):
    return bytes(ord(open_id[i]) ^ _KEYSTREAM[i % len(_KEYSTREAM)] for i in range(len(open_id)))


def decode_jwt_payload(token):
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return {}
        p2 = parts[1] + "=" * (-len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(p2))
    except Exception:
        return {}


def _to_bytes(v):
    if isinstance(v, bytes):
        return v
    if isinstance(v, str):
        try:
            return bytes.fromhex(v)
        except ValueError:
            return v.encode()
    if v is None:
        raise ValueError("cannot convert None")
    return bytes(v)


def _normalize_uid(uid):
    s = str(uid).strip()
    return int(s) if s.isdigit() else s


# ═══════════════════════════════════════════════════════════════════════════
#  PROTOBUF HELPERS
# ═══════════════════════════════════════════════════════════════════════════
def enc_varint(v):
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return bytes(out)


def read_varint(data, off):
    v, s = 0, 0
    while True:
        b = data[off]
        off += 1
        v |= (b & 0x7F) << s
        if not (b & 0x80):
            return v, off
        s += 7


def ptag(f, wt):
    return enc_varint((f << 3) | wt)


def f_vint(f, n):
    return ptag(f, 0) + enc_varint(n)


def f_bytes(f, b):
    return ptag(f, 2) + enc_varint(len(b)) + b


def f_str(f, s):
    b = s.encode("utf-8")
    return ptag(f, 2) + enc_varint(len(b)) + b


def parse_proto(data):
    fields = {}
    i = 0
    while i < len(data):
        try:
            key, i = read_varint(data, i)
        except Exception:
            break
        fn, wt = key >> 3, key & 7
        try:
            if wt == 0:
                v, i = read_varint(data, i)
                fields.setdefault(fn, []).append(("varint", v))
            elif wt == 1:
                v = int.from_bytes(data[i:i+8], "little")
                i += 8
                fields.setdefault(fn, []).append(("u64", v))
            elif wt == 2:
                ln, i = read_varint(data, i)
                raw = data[i:i+ln]
                i += ln
                s_ok = False
                try:
                    s = raw.decode("utf-8")
                    if s.isprintable():
                        fields.setdefault(fn, []).append(("string", s))
                        s_ok = True
                except UnicodeDecodeError:
                    pass
                if not s_ok:
                    fields.setdefault(fn, []).append(("bytes", raw.hex()))
            elif wt == 5:
                v = int.from_bytes(data[i:i+4], "little")
                i += 4
                fields.setdefault(fn, []).append(("u32", v))
            else:
                break
        except Exception:
            break
    return fields


def first_value(fields, field_num, want_kind=None):
    for kind, v in fields.get(field_num, []):
        if want_kind is None or kind == want_kind:
            return v
    return None


# ═══════════════════════════════════════════════════════════════════════════
#  ACCOUNT STORAGE
# ═══════════════════════════════════════════════════════════════════════════
def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    out = []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            p = line.split("|")
            if len(p) < 9:
                continue
            out.append({
                "uid": p[0], "pass": p[1], "name": p[2], "region": p[3],
                "open_id": p[4], "access_token": p[5], "jwt": p[6],
                "ingame_id": int(p[7]) if p[7].isdigit() else 0,
                "game_url": p[8],
            })
    return out


def append_account(acc):
    line = "|".join([
        acc["uid"], acc["pass"], acc["name"], acc["region"],
        acc["open_id"], acc["access_token"], acc["jwt"],
        str(acc["ingame_id"]), acc["game_url"],
    ])
    with _file_lock:
        with open(ACCOUNTS_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def load_squad_accounts(path=SQUAD_ACCOUNTS_FILE):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        out = []
        for rec in data:
            if not isinstance(rec, dict):
                continue
            uid = rec.get("uid")
            pw = rec.get("pass") or rec.get("password")
            if not uid or not pw:
                continue
            out.append(rec)
        return out
    except Exception:
        return []


def _load_json_dict(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def load_clan_tracker():
    return _load_json_dict(CLAN_TRACKER_FILE)


def save_clan_tracker(tracker):
    with _file_lock:
        with open(CLAN_TRACKER_FILE, "w", encoding="utf-8") as f:
            json.dump(tracker, f, indent=2, ensure_ascii=False)


def track_account_clan(uid, clan_id, account_name="", ingame_id=""):
    tracker = load_clan_tracker()
    tracker.setdefault("clans", {})
    tracker.setdefault("accounts", {})
    ck = str(clan_id)
    tracker["clans"].setdefault(ck, {
        "accounts": [],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    if uid not in tracker["clans"][ck]["accounts"]:
        tracker["clans"][ck]["accounts"].append(uid)
    tracker["accounts"][uid] = {
        "clan_id": ck, "name": account_name, "ingame_id": ingame_id,
        "joined_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_clan_tracker(tracker)
    return True


# ═══════════════════════════════════════════════════════════════════════════
#  VERSION / DATADOME
# ═══════════════════════════════════════════════════════════════════════════
def get_play_store_version():
    headers = {"User-Agent": USER_AGENT_WEB, "Accept-Language": "en-US,en;q=0.9"}
    html = requests.get(PLAYSTORE_URL, headers=headers, timeout=15).text
    versions = re.findall(r"\b(1\.\d{1,3}\.\d{1,3})\b", html)
    if not versions:
        raise RuntimeError("no version on playstore page")
    real = [v for v in versions if v != "1.000.000"]
    return (real or versions)[-1]


def fetch_ver_config(initial_version, region=None, lang=None):
    region = region or REGION
    lang = lang or REGION_LANG.get(region, "en")
    version = initial_version
    last = None
    for attempt in range(1, VER_MAX_ATTEMPTS + 1):
        url = (
            f"{VER_URL_BASE}?version={version}"
            f"&lang={lang}&device=android&channel=3rd_party&appstore=thirdparty"
            f"&region={region}&whitelist_version=1.7.0&whitelist_sp_version=1.0.0"
            f"&device_name=vivo%20V2538"
            f"&device_CPU=ARM64%20FP%20ASIMD%20AES"
            f"&device_GPU=Adreno%20%28TM%29%20722"
            f"&device_mem=7282"
        )
        try:
            cfg = requests.get(url, timeout=15).json()
        except Exception as e:
            last = e
            time.sleep(1.0 * attempt)
            continue
        if cfg.get("code") == 0:
            grp = REGION_GROUP.get(region, "OTHERS")
            cfg["region"] = region
            cfg["lang"] = lang
            cfg["country_code"] = region
            cfg["server_url"] = REGION_URLS[grp]["server"]
            cfg["client_url"] = REGION_URLS[grp]["client"]
            return cfg
        if cfg.get("remote_version"):
            version = cfg["remote_version"]
        last = cfg
        time.sleep(1.0 * attempt)
    raise RuntimeError(f"ver.php failed: {last}")


def get_datadome(tag, force=False):
    global _dd_session_cookie, _dd_expires_at
    with _dd_lock:
        now = time.time()
        if not force and _dd_session_cookie and _dd_expires_at > now:
            return _dd_session_cookie
        headers = {
            "User-Agent": USER_AGENT_WEB,
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "Origin": "https://sso.garena.com",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }
        payload = {
            "jsType": "le",
            "eventCounters": '{"mousemove":1,"click":1,"keydown":11}',
            "ddk": "AE3F04AD3F0D3A462481A337485081",
            "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
            "request": "/universal/register?locale=en-SG",
            "responsePage": "origin",
            "ddv": "5.7.0",
        }
        last = None
        for attempt in range(1, DATADOME_MAX_RETRIES + 1):
            try:
                r = requests.post(DATADOME_URL, data=payload, headers=headers, timeout=15)
                r.raise_for_status()
                result = r.json()
            except Exception as e:
                last = e
                time.sleep(1.5 * attempt)
                continue
            if result.get("status") == 200 and result.get("cookie"):
                for part in result["cookie"].split(";"):
                    if "datadome=" in part:
                        dd = part.replace("datadome=", "").strip()
                        if dd:
                            _dd_session_cookie = dd
                            _dd_expires_at = now + 300.0
                            return dd
            last = result
            time.sleep(1.5 * attempt)
        raise RuntimeError(f"DataDome failed: {last}")


def _wait_register_slot(tag):
    global _last_register_time
    while True:
        with _gate_lock:
            now = time.time()
            wait = MIN_REGISTER_INTERVAL - (now - _last_register_time)
            if wait <= 0:
                _last_register_time = now
                return
        time.sleep(min(wait, 0.5))


# ═══════════════════════════════════════════════════════════════════════════
#  GUEST REGISTER / TOKEN
# ═══════════════════════════════════════════════════════════════════════════
def guest_register(tag, device_id, max_retries=REGISTER_MAX_RETRIES):
    pwd = ''.join(random.choices(string.ascii_uppercase + string.digits, k=64))
    payload = {"app_id": APP_ID, "client_type": CLIENT_TYPE,
               "password": pwd, "source": SOURCE}
    body = json.dumps(payload, separators=(",", ":"))
    last_err = None
    for attempt in range(1, max_retries + 1):
        _wait_register_slot(tag)
        datadome = get_datadome(tag, force=(attempt > 1 and attempt % 3 == 0))
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(REGISTER_URL, data=body, headers=headers, timeout=25)
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return str(data["data"]["uid"]), pwd
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        raise RuntimeError(f"guest:register failed: {data}")
    raise RuntimeError(f"guest:register gave up: {last_err}")


def guest_token(tag, uid, device_id, password):
    uid_val = _normalize_uid(uid)
    payload = {
        "client_id": APP_ID, "client_secret": SECRET, "client_type": CLIENT_TYPE,
        "device_id": device_id, "password": password,
        "response_type": "token", "uid": uid_val,
    }
    body = json.dumps(payload, separators=(",", ":"))
    datadome = get_datadome(tag)
    last_err = None
    for attempt in range(1, 5):
        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        try:
            r = requests.post(GRANT_URL, data=body, headers=headers, timeout=20)
            data = r.json()
        except Exception as e:
            last_err = e
            time.sleep(2.0 * attempt)
            continue
        code = data.get("code")
        if code == 0:
            return data["data"]
        if code in (1006, 1005):
            wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
            last_err = data
            time.sleep(wait)
            continue
        last_err = data
        if attempt < 4:
            datadome = get_datadome(tag, force=True)
            time.sleep(1.5 * attempt)
            continue
    raise RuntimeError(f"guest/token:grant failed: {last_err}")


# ═══════════════════════════════════════════════════════════════════════════
#  MAJOR REGISTER
# ═══════════════════════════════════════════════════════════════════════════
def major_register(tag, open_id, access_token, name, password, cfg):
    url = cfg["server_url"].rstrip("/") + "/MajorRegister"
    lang = cfg.get("lang", "en")
    body = f_str(1, name)
    body += f_str(2, access_token)
    body += f_str(3, open_id)
    body += f_vint(5, 102000007)
    body += f_vint(6, 4)
    body += f_vint(7, 1)
    body += f_vint(13, 1)
    body += f_bytes(14, encode_open_id(open_id))
    body += f_str(15, lang)
    body += f_vint(16, 2)
    body += f_str(22, password)
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=enc_aes(body), headers=headers, timeout=20)
    try:
        fields = parse_proto(dec_aes(r.content))
    except Exception:
        fields = parse_proto(r.content)
    result = first_value(fields, 1, "varint")
    return result == 1


# ═══════════════════════════════════════════════════════════════════════════
#  MAJOR LOGIN + GET LOGIN DATA
# ═══════════════════════════════════════════════════════════════════════════
def _build_major_login_pb2(open_id, access_token, platform, client_version,
                           region="IND", country="IND", lang="en"):
    if not HAS_PB2:
        raise RuntimeError("protobuf .py files missing (MajorloginReqBuild_pb2 etc.)")
    p = MajorloginReqBuild_pb2.MajorLogin()
    p.open_id = open_id
    p.access_token = access_token
    p.client_version = client_version
    p.event_time = str(int(time.time()))
    p.game_name = "free fire"
    p.platform_id = 1
    p.system_software = "Android OS 16 / API-36 (BP4A.251205.006/M066BXXS8CZI1)"
    p.system_hardware = "Handheld"
    p.telecom_operator = "WIFI"
    p.network_type = "WIFI"
    p.screen_width = 1600
    p.screen_height = 720
    p.screen_dpi = "300"
    p.processor_details = "ARM64 FP ASIMD AES | 2400 | 8"
    p.memory = 3507
    p.gpu_renderer = "Mali-G57 MC2"
    p.gpu_version = "OpenGL ES 3.2 v1.r38p1"
    p.unique_device_id = "Google|6acc6a56-b955-42d6-9920-7c3faa8992e3"
    p.client_ip = "122.174.21.30"
    p.language = lang
    p.open_id_type = "4"
    p.device_type = "Handheld"
    p.device_model = "samsung SM-M066B"
    p.country_code = country
    p.platform_sdk_id = 1
    p.network_operator_a = "WIFI"
    p.network_type_a = "WIFI"
    p.client_using_version = SESSION_HASH
    p.external_storage_total = 47195
    p.external_storage_available = 19418
    p.internal_storage_total = 5135
    p.internal_storage_available = 5135
    p.game_disk_storage_available = 19546
    p.game_disk_storage_total = 47195
    p.external_sdcard_avail_storage = 19546
    p.external_sdcard_total_storage = 47195
    p.field_70 = 4
    p.login_by = 3
    p.library_path = "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/lib/arm64"
    p.reg_avatar = 3
    p.library_token = ("dd9d4c174e0472d34b7fd34bd5924bc9|"
                       "/data/app/~~bsxEK2UVui2u9YoL_QKi_w==/com.garena.game.ffi-p7Uh_JDc-8hCjRgLvsaRqg==/base.apk")
    p.channel_type = 3
    p.cpu_type = 2
    p.cpu_architecture = "64"
    p.client_version_code = "2019121269"
    p.field_85 = 3
    p.graphics_api = "OpenGLES2"
    p.supported_astc_bitset = 8191
    p.login_open_id_type = 4
    p.loading_time = 13070
    p.release_channel = "android"
    p.extra_info = ("KqsHT3kf8XDT3vqFEnlSSQFMl5SRiWL2SxIxcx47LozWRI7AqvwWJ9eJ/"
                    "fXX0amawG9xA6DLOyWSJCij9Fp7M5o3bzp7/MjO1jDqX8PwDD8qq5vO")
    p.android_engine_init_flag = 111107
    p.field_96 = json.dumps({"cur_rate": [90, 60], "support_etc2": False},
                            separators=(",", ":"))
    p.if_push = 1
    p.is_vpn = 1
    p.origin_platform_type = "4"
    p.primary_platform_type = "4"
    p.field_102 = b""
    p.field_104 = 80395
    p.field_105 = 1
    p.field_106 = ("https://dl-tata.freefireind.in/live/ABHotUpdates/"
                   "|https://core-tata.freefireind.in/live/ABHotUpdates/"
                   "|dff941d41e6e3a9e76f05ed71fdc8d87")
    p.field_107 = "1.6168622e0868ddbd"
    return enc_aes(p.SerializeToString())


def major_login(tag, open_id, access_token, cfg, platform, region=None):
    url = cfg["server_url"].rstrip("/") + "/MajorLogin"
    plain = _build_major_login_pb2(
        open_id, access_token, platform,
        cfg["remote_version"],
        cfg.get("region", "IND"),
        cfg.get("country_code", "IND"),
        cfg.get("lang", "en"),
    )
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=plain, headers=headers, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"MajorLogin HTTP {r.status_code}: {r.text[:200]}")
    body = r.content

    def _try(blob):
        if len(blob) < 10:
            return None
        try:
            m = MajorLoginResponse()
            m.ParseFromString(blob)
            if getattr(m, "token", "") and getattr(m, "account_id", 0):
                return m
        except Exception:
            return None

    cand = _try(body)
    if not cand and len(body) > 64:
        cand = _try(body[64:])
    if not cand:
        for off in range(1, min(128, len(body))):
            cand = _try(body[off:])
            if cand:
                break
    if not cand:
        raise RuntimeError(f"MajorLogin parse failed, raw: {body[:100].hex()}")

    return {
        "account_id": cand.account_id,
        "jwt": cand.token,
        "game_url": getattr(cand, "server_url", "") or cfg["server_url"],
        "region": getattr(cand, "lock_region", "") or cfg.get("region", "IND"),
        "aes_key": getattr(cand, "ak", b""),
        "aes_iv": getattr(cand, "aiv", b""),
        "server_time": getattr(cand, "kts", 0),
    }


def get_login_data(tag, open_id, access_token, cfg, platform, jwt):
    url = cfg["client_url"].rstrip("/") + "/GetLoginData"
    plain = _build_major_login_pb2(
        open_id, access_token, platform,
        cfg["remote_version"],
        cfg.get("region", "IND"),
        cfg.get("country_code", "IND"),
        cfg.get("lang", "en"),
    )
    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "ReleaseVersion": cfg["latest_release_version"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.post(url, data=plain, headers=headers, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"GetLoginData HTTP {r.status_code}: {r.text[:200]}")
    body = r.content

    def _try(blob):
        try:
            m = PorTs_pb2.GetLoginData()
            m.ParseFromString(blob)
            if getattr(m, "AccountUID", 0) or getattr(m, "Online_IP_Port", ""):
                return m
        except Exception:
            return None

    cand = _try(body)
    if not cand and len(body) > 64:
        cand = _try(body[64:])
    if not cand:
        for off in range(1, min(128, len(body))):
            cand = _try(body[off:])
            if cand:
                break
    if not cand:
        raise RuntimeError(f"GetLoginData parse failed, raw: {body[:100].hex()}")
    return {
        "account_id": getattr(cand, "AccountUID", 0),
        "region": getattr(cand, "Region", "") or cfg.get("region", "IND"),
        "nickname": getattr(cand, "Nickname", ""),
        "game_server": getattr(cand, "Online_IP_Port", ""),
        "chat_server": getattr(cand, "Chat_IP_Port", ""),
        "event_url": getattr(cand, "Event_URL", ""),
    }


# ═══════════════════════════════════════════════════════════════════════════
#  REGION CFG BUILDER
# ═══════════════════════════════════════════════════════════════════════════
def build_region_cfg(region):
    region = region.upper()
    grp = REGION_GROUP.get(region, "OTHERS")
    cfg = dict(HARDCODED_CONFIG)
    cfg["region"] = region
    cfg["lang"] = REGION_LANG.get(region, "en")
    cfg["country_code"] = region
    cfg["server_url"] = REGION_URLS[grp]["server"]
    cfg["client_url"] = REGION_URLS[grp]["client"]
    return cfg


def get_cfg_for_region(region):
    cfg = build_region_cfg(region)
    lang = REGION_LANG.get(region, "en")
    try:
        pv = get_play_store_version()
        fresh = fetch_ver_config(pv, region=region, lang=lang)
        for k, v in fresh.items():
            if v:
                cfg[k] = v
    except Exception as e:
        print(f"      {region}: config refresh skipped ({e})")
    return cfg


# ═══════════════════════════════════════════════════════════════════════════
#  ACCOUNT CREATION (with retries — no silent failures)
# ═══════════════════════════════════════════════════════════════════════════
def _create_one_account_attempt(index, total, cfg, custom_name=None):
    tag = _tag(index, total)
    device_id = "02-" + str(uuid.uuid4())

    print(f"  [{tag}] register...", end="", flush=True)
    uid, password = guest_register(tag, device_id)
    print(f" uid={uid}", end="", flush=True)

    print(f"  token...", end="", flush=True)
    tokens = guest_token(tag, uid, device_id, password)
    open_id = tokens["open_id"]
    access_token = tokens["access_token"]
    platform = int(tokens.get("platform",
                              tokens.get("main_active_platform", 4)) or 4)
    print(f" ok", end="", flush=True)

    print(f"  nick...", end="", flush=True)
    nickname = gen_nickname(custom_name if custom_name else "vai")
    print(f" {nickname}", end="", flush=True)

    print(f"  majreg...", end="", flush=True)
    ok = major_register(tag, open_id, access_token, nickname, password, cfg)
    print(f" {'ok' if ok else 'skip'}", end="", flush=True)

    print(f"  login...", end="", flush=True)
    login = major_login(tag, open_id, access_token, cfg, platform,
                        region=cfg["country_code"])
    payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
    lock_reg = (payload.get("lock_region") or cfg["country_code"]).upper()

    cfg_use = cfg
    if lock_reg != cfg.get("country_code", cfg["region"]):
        cfg_use = build_region_cfg(lock_reg)
        login = major_login(tag, open_id, access_token, cfg_use,
                            platform, region=lock_reg)

    print(f"  data...", end="", flush=True)
    ld = get_login_data(tag, open_id, access_token, cfg_use,
                        platform, login["jwt"])
    print(f" done", flush=True)

    return {
        "uid": uid,
        "pass": password,
        "name": nickname,
        "ingame_id": login.get("account_id"),
        "region": lock_reg,
        "open_id": open_id,
        "access_token": access_token,
        "refresh_token": tokens.get("refresh_token"),
        "jwt": login.get("jwt"),
        "game_server": ld.get("game_server"),
        "chat_server": ld.get("chat_server"),
        "game_url": login.get("game_url") or cfg_use["server_url"],
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def create_one_account(index, total, cfg, custom_name=None, max_attempts=3):
    """Never returns None silently — retries up to max_attempts."""
    tag = _tag(index, total)
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            acc = _create_one_account_attempt(index, total, cfg, custom_name)
            global _success_count
            with _count_lock:
                _success_count += 1
            return acc
        except Exception as e:
            last_err = e
            global _failure_count
            with _count_lock:
                _failure_count += 1
            print(f"  ! [{tag}] attempt {attempt}/{max_attempts} failed: {e}")
            if attempt < max_attempts:
                time.sleep(2.0 * attempt)

    print(f"  X [{tag}] FAILED after {max_attempts} attempts: {last_err}")
    return None


# ═══════════════════════════════════════════════════════════════════════════
#  INTERACTIVE — GEN ACCOUNTS (CLI fallback)
# ═══════════════════════════════════════════════════════════════════════════
def ask_region_menu(default="IND"):
    print(f"\n  Choose Region:")
    row = []
    for i, r in enumerate(REGION_LIST, 1):
        row.append(f"{i:>2}. {r}")
        if i % 3 == 0:
            print(f"      " + "      ".join(row))
            row = []
    if row:
        print(f"      " + "      ".join(row))
    while True:
        try:
            raw = input("  > ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)
        if not raw:
            return default
        if raw in REGION_LIST:
            return raw
        if raw.isdigit() and 1 <= int(raw) <= len(REGION_LIST):
            return REGION_LIST[int(raw) - 1]
        print(f"  ! invalid, try again")


def generate_accounts_interactive():
    print(f"\n  Gen Count => ", end="")
    try:
        count = int(input().strip())
    except (ValueError, EOFError, KeyboardInterrupt):
        return []
    if count <= 0:
        return []

    print(f"  Name => ", end="")
    try:
        name_prefix = input().strip()
    except (EOFError, KeyboardInterrupt):
        return []
    if not name_prefix:
        name_prefix = "vai"

    global REGION, LANG_CODE
    REGION = ask_region_menu(default=REGION)
    LANG_CODE = REGION_LANG.get(REGION, "en")
    print(f"\n  Region => {REGION}\n")

    cfg = get_cfg_for_region(REGION)
    print(f"  [*] version={cfg.get('remote_version', '?')} "
          f"server={cfg.get('server_url', '?')}\n")

    accounts = []
    for i in range(1, count + 1):
        try:
            acc = create_one_account(i, count, cfg, name_prefix)
            if acc:
                append_account(acc)
                accounts.append(acc)
                print(f"  Gen => {acc['name']} (region={acc['region']})")
        except Exception as e:
            print(f"  X [{i}/{count}] failed: {e}")
        time.sleep(0.5)

    return accounts


# ═══════════════════════════════════════════════════════════════════════════
#  GUEST TOKEN (async)
# ═══════════════════════════════════════════════════════════════════════════
async def get_guest_token(uid, password, max_retries=6):
    uid_val = _normalize_uid(uid)
    payload = {
        "client_id": APP_ID, "client_secret": SECRET, "client_type": CLIENT_TYPE,
        "device_id": "02-" + str(uuid.uuid4()),
        "password": password,
        "response_type": "token", "uid": uid_val,
    }
    body = json.dumps(payload, separators=(",", ":"))

    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            datadome = await asyncio.to_thread(get_datadome, "[clan]", (attempt > 1))
        except Exception as e:
            last_err = f"DataDome failed: {e}"
            await asyncio.sleep(min(2.0 * attempt, 10.0))
            continue

        headers = {
            "User-Agent": USER_AGENT_MSDK,
            "Authorization": f"Signature {sign_body(body)}",
            "Cookie": f"datadome={datadome}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(GRANT_URL, data=body, headers=headers, timeout=20) as r:
                    if r.status != 200:
                        last_err = f"HTTP {r.status}: {(await r.text())[:200]}"
                        await asyncio.sleep(min(2.0 * attempt, 10.0))
                        continue
                    data = await r.json()
                    code = data.get("code")
                    if code == 0:
                        d = data["data"]
                        return d["open_id"], d["access_token"], int(d.get("platform", 4) or 4)
                    if code in (1006, 1005):
                        wait = min(REGISTER_BACKOFF_START * (2 ** (attempt - 1)), REGISTER_BACKOFF_MAX)
                        last_err = data
                        await asyncio.sleep(wait)
                        continue
                    last_err = data
        except Exception as e:
            last_err = str(e)
        await asyncio.sleep(min(2.0 * attempt, 10.0))
    raise RuntimeError(f"guest token grant failed: {last_err}")


# ═══════════════════════════════════════════════════════════════════════════
#  CLAN JOIN
# ═══════════════════════════════════════════════════════════════════════════
async def join_clan_for_account(account, clan_id):
    uid = str(account.get("uid") or "").strip()
    password = account.get("pass") or account.get("password")
    if not uid or not password:
        return False, "Missing uid or password"

    account_region = (account.get("region") or "IND").upper()

    try:
        open_id, access_token, platform = await get_guest_token(uid, password)
    except Exception as e:
        return False, f"Token grant failed: {e}"
    if not open_id or not access_token:
        return False, "Failed to get token"

    platform = int(platform or 4)
    cfg_local = build_region_cfg(account_region)

    try:
        login = await asyncio.to_thread(
            major_login, "[clan]", open_id, access_token,
            cfg_local, platform, account_region
        )
    except Exception as e:
        return False, f"MajorLogin failed: {e}"

    jwt = login.get("jwt")
    base_url = login.get("game_url") or cfg_local["server_url"]
    payload = decode_jwt_payload(jwt) if jwt else {}
    region_from_jwt = (payload.get("lock_region") or account_region).upper()

    body = bytearray()
    body.extend(enc_varint((1 << 3) | 0))
    body.extend(enc_varint(int(clan_id)))
    payload_bytes = AES.new(KEY, AES.MODE_CBC, IV).encrypt(pad(bytes(body), 16))

    headers = {
        "User-Agent": USER_AGENT_UNITY,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-Ga-Sv": str(int(time.time())),
        "Authorization": f"Bearer {jwt}",
        "X-Ga": "v1 1",
        "ReleaseVersion": _OB_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Connection": "Keep-Alive",
        "Expect": "100-continue",
        "X-Region": region_from_jwt,
    }

    url = f"{base_url.rstrip('/')}/RequestJoinClan"
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=payload_bytes,
                                    headers=headers, ssl=ssl_context) as r:
                status = r.status
                resp_body = await r.text()
    except Exception as e:
        return False, f"JoinClan failed: {e}"

    if status == 200:
        track_account_clan(uid, clan_id, account.get("name", ""),
                           account.get("ingame_id", ""))
        return True, "Successfully sent join request"

    return False, f"HTTP {status} - {resp_body[:200]}"


async def join_clan_interactive():
    print(f"\n  Enter Guild Uid => ", end="")
    try:
        clan_id = input().strip()
    except (EOFError, KeyboardInterrupt):
        return
    if not clan_id or not clan_id.isdigit():
        print(f"  X Guild Uid must be numeric")
        return

    accounts = load_accounts()
    if not accounts:
        accounts = load_squad_accounts()
    if not accounts:
        print(f"  X No accounts found.")
        return

    tracker = load_clan_tracker()
    accounts_in_clans = tracker.get("accounts", {})
    available = [a for a in accounts if a.get("uid") not in accounts_in_clans]

    if not available:
        print(f"  ! All accounts already in clans.")
        return

    print(f"\n  Joining {len(available)} account(s) to clan {clan_id}...\n")
    ok_count = 0
    for acc in available:
        ok_flag, msg = await join_clan_for_account(acc, clan_id)
        if ok_flag:
            print(f"  Joined => {acc.get('name', '?')}")
            ok_count += 1
        else:
            print(f"  X {acc.get('name', '?')} => {msg}")
        await asyncio.sleep(1.0)

    print(f"\n  [+] done: {ok_count}/{len(available)} joined")


# ═══════════════════════════════════════════════════════════════════════════
#  MATCH ENGINE — UDP crypto + packets
# ═══════════════════════════════════════════════════════════════════════════

# ── LIVE STATE (for web panel) ─────────────────────────────────────────────
MATCH_STATE = {
    "active": False,
    "match_id": None,
    "started_at": None,
    "region": "IND",
    "players": {},          # tag -> {name, ingame_id, alive, pos, joined, last_seen}
    "zone": None,           # {center, radius}
    "phase": None,
    "server_tick": None,
    "tick_rate": 30.0,
    "last_packet_at": None,
    "log": [],              # recent log lines
}
MATCH_LOCK = threading.Lock()


def _live_log(line):
    _log(line)
    with MATCH_LOCK:
        MATCH_STATE["log"].append(line)
        if len(MATCH_STATE["log"]) > 200:
            MATCH_STATE["log"] = MATCH_STATE["log"][-200:]


def _live_set_player(tag, info):
    with MATCH_LOCK:
        MATCH_STATE["players"][tag] = info


def _live_update_player(tag, **kwargs):
    with MATCH_LOCK:
        if tag in MATCH_STATE["players"]:
            MATCH_STATE["players"][tag].update(kwargs)


def _live_reset():
    with MATCH_LOCK:
        MATCH_STATE["active"] = False
        MATCH_STATE["match_id"] = None
        MATCH_STATE["started_at"] = None
        MATCH_STATE["players"] = {}
        MATCH_STATE["zone"] = None
        MATCH_STATE["phase"] = None
        MATCH_STATE["server_tick"] = None
        MATCH_STATE["last_packet_at"] = None
        MATCH_STATE["log"] = []


AUTH_AES_KEY = bytes([0x19, 0x47, 0xB9, 0x74, 0xD9, 0x73, 0xF3, 0x7F,
                      0x42, 0x06, 0x01, 0x38, 0x42, 0x00, 0x10, 0x30])
AUTH_AES_IV = bytes([0x28, 0x7F, 0xCA, 0x7A, 0xF9, 0x67, 0xF3, 0x7A,
                     0x65, 0x02, 0x01, 0x10, 0x40, 0x40, 0x00, 0x30])
AUTH_CMD = 0x65


def build_auth_datagram(token, account_id, region="IND"):
    payload = token.encode("utf-8") if isinstance(token, str) else token
    p = 16 - (len(payload) % 16)
    data = AES.new(AUTH_AES_KEY, AES.MODE_CBC, AUTH_AES_IV).encrypt(
        payload + bytes([p]) * p)
    out = bytearray()
    out.append(AUTH_CMD & 0xFF)
    out.append(region_byte(region) & 0xFF)
    out += struct.pack(">Q", int(account_id) & 0xFFFFFFFFFFFFFFFF)
    out += struct.pack(">I", int(time.time()) & 0xFFFFFFFF)
    out += struct.pack(">i", len(data))
    out += data
    return bytes(out)


async def build_auth_packet(account_id, token, server_time, key, iv,
                            region="IND", typ="OnLine"):
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token.encode(), 16)).hex()
    enc_len = f"{len(enc) // 2:08x}"
    pre_on = region_prefix(region, "online")
    pre_chat = region_prefix(region, "chat")
    if typ == "OnLine":
        return bytes.fromhex(pre_on + uid_hex + ts_hex + "00000000" + enc_len + enc)
    return bytes.fromhex(pre_chat + uid_hex + ts_hex + enc_len + enc)


async def send_keep_alive(region="IND"):
    return bytes([0x02, region_byte(region) & 0xFF])


# ── CRC7 table ─────────────────────────────────────────────────────────────
CRC7_TABLE = bytes([
    0, 9, 18, 27, 36, 45, 54, 63, 72, 65, 90, 83, 108, 101, 126, 119, 25, 16, 11, 2, 61, 52, 47, 38,
    81, 88, 67, 74, 117, 124, 103, 110, 50, 59, 32, 41, 22, 31, 4, 13, 122, 115, 104, 97, 94, 87,
    76, 69, 43, 34, 57, 48, 15, 6, 29, 20, 99, 106, 113, 120, 71, 78, 85, 92, 100, 109, 118, 127,
    64, 73, 82, 91, 44, 37, 62, 55, 8, 1, 26, 19, 125, 116, 111, 102, 89, 80, 75, 66, 53, 60, 39,
    46, 17, 24, 3, 10, 86, 95, 68, 77, 114, 123, 96, 105, 30, 23, 12, 5, 58, 51, 40, 33, 79, 70,
    93, 84, 107, 98, 121, 112, 7, 14, 21, 28, 35, 42, 49, 56, 65, 72, 83, 90, 101, 108, 119, 126,
    9, 0, 27, 18, 45, 36, 63, 54, 88, 81, 74, 67, 124, 117, 110, 103, 16, 25, 2, 11, 52, 61, 38,
    47, 115, 122, 97, 104, 87, 94, 69, 76, 59, 50, 41, 32, 31, 22, 13, 4, 106, 99, 120, 113, 78,
    71, 92, 85, 34, 43, 48, 57, 6, 15, 20, 29, 37, 44, 55, 62, 1, 8, 19, 26, 109, 100, 127, 118, 73,
    64, 91, 82, 60, 53, 46, 39, 24, 17, 10, 3, 116, 125, 102, 111, 80, 89, 66, 75, 23, 30, 5, 12,
    51, 58, 33, 40, 95, 86, 77, 68, 123, 114, 105, 96, 14, 7, 28, 21, 42, 35, 56, 49, 70, 79, 84,
    93, 98, 107, 112, 121,
])
_DELTA = 0x9E3779B9
_ROUNDS = 16
_FIELD_SIZES = {0: 1, 1: 2, 2: 2, 3: 1, 4: 2}
_FIELD_NAMES = {0: "sendOption", 1: "cmd", 2: "orderId", 3: "flags", 4: "length"}
HDR_RELIABLE = 10
UDP_HEAD_AND_ENCRY_SIZE = 40
MTU_LIMIT = 1300
_SALT_LEN, _ZERO_LEN = 2, 7


def optimize_udp_socket(sock):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
    except Exception:
        pass


async def crc7_buff(crc, buf):
    c = crc & 0x7F
    for b in buf:
        c = CRC7_TABLE[((2 * (c & 0xFF)) ^ (b & 0xFF)) & 0xFF] & 0x7F
    return c & 0x7F


async def tea_enc(v0, v1, k0, k1, k2, k3):
    s = 0
    for _ in range(_ROUNDS):
        s = (s + _DELTA) & 0xFFFFFFFF
        v0 = (v0 + ((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF
                    ^ ((v1 + s) & 0xFFFFFFFF)
                    ^ (((v1 >> 5) + k1) & 0xFFFFFFFF))) & 0xFFFFFFFF
        v1 = (v1 + ((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF
                    ^ ((v0 + s) & 0xFFFFFFFF)
                    ^ (((v0 >> 5) + k3) & 0xFFFFFFFF))) & 0xFFFFFFFF
    return v0, v1


async def tea_dec(v0, v1, k0, k1, k2, k3):
    s = (_DELTA * _ROUNDS) & 0xFFFFFFFF
    for _ in range(_ROUNDS):
        v1 = (v1 - ((((v0 << 4) & 0xFFFFFFFF) + k2) & 0xFFFFFFFF
                    ^ ((v0 + s) & 0xFFFFFFFF)
                    ^ (((v0 >> 5) + k3) & 0xFFFFFFFF))) & 0xFFFFFFFF
        v0 = (v0 - ((((v1 << 4) & 0xFFFFFFFF) + k0) & 0xFFFFFFFF
                    ^ ((v1 + s) & 0xFFFFFFFF)
                    ^ (((v1 >> 5) + k1) & 0xFFFFFFFF))) & 0xFFFFFFFF
        s = (s - _DELTA) & 0xFFFFFFFF
    return v0, v1


async def tea_cbc_encrypt(padded, key_bytes):
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(padded))
    prev_cipher = bytearray(8)
    prev_intermediate = bytearray(8)
    for i in range(0, len(padded), 8):
        xored = bytearray(8)
        for j in range(8):
            xored[j] = padded[i + j] ^ prev_cipher[j]
        e0, e1 = await tea_enc(struct.unpack_from("<I", xored, 0)[0],
                               struct.unpack_from("<I", xored, 4)[0],
                               k0, k1, k2, k3)
        enc = bytearray(8)
        struct.pack_into("<I", enc, 0, e0)
        struct.pack_into("<I", enc, 4, e1)
        for j in range(8):
            out[i + j] = enc[j] ^ prev_intermediate[j]
        prev_cipher[:] = out[i:i + 8]
        prev_intermediate[:] = xored
        if i % 64 == 0:
            await asyncio.sleep(0)
    return bytes(out)


async def tea_cbc_decrypt(body, key_bytes):
    k0, k1, k2, k3 = (struct.unpack_from("<I", key_bytes, o)[0] for o in (0, 4, 8, 12))
    out = bytearray(len(body))
    prev_intermediate = bytearray(8)
    prev_cipher = bytearray(8)
    xored = bytearray(8)
    dec = bytearray(8)
    for i in range(0, len(body), 8):
        for j in range(8):
            xored[j] = body[i + j] ^ prev_intermediate[j]
        d0, d1 = await tea_dec(struct.unpack_from("<I", xored, 0)[0],
                               struct.unpack_from("<I", xored, 4)[0],
                               k0, k1, k2, k3)
        struct.pack_into("<I", dec, 0, d0)
        struct.pack_into("<I", dec, 4, d1)
        for j in range(8):
            out[i + j] = dec[j] ^ prev_cipher[j]
        prev_cipher[:] = body[i:i + 8]
        prev_intermediate[:] = dec
        if i % 64 == 0:
            await asyncio.sleep(0)
    return bytes(out)


async def build_padded(content):
    pad_len = (8 - (len(content) + 10) % 8) % 8
    return bytes([pad_len, 0, 0]) + b"\x00" * pad_len + content + b"\x00" * 7


async def oicq_unpad(padded):
    if not padded or len(padded) < 8:
        return None
    if not all(padded[-1 - i] == 0 for i in range(7)):
        return None
    pad_len = padded[0] & 0x07
    s = 3 + pad_len
    e = len(padded) - 7
    return padded[s:e] if s < e else b""


async def encode_header(layout, so, cmd, oid, flags, length, k, v80):
    out = bytearray()
    for code in layout:
        value = {0: so, 1: cmd, 2: oid, 3: flags, 4: length}[code]
        if _FIELD_SIZES[code] == 1:
            out.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            out.append(v & 0xFF)
            out.append((v >> 8) & 0xFF)
    return bytes(out)


async def layouts_from_mask(mask):
    s = str(mask).strip()
    try:
        ru = [int(c) for c in s]
    except ValueError:
        ru = [0, 1, 2, 3, 4]
    if sorted(ru) != [0, 1, 2, 3, 4]:
        ru = [0, 1, 2, 3, 4]
    return ru, [c for c in ru if c != 2]


async def build_packet(msg_key, layout, so, cmd, oid, flags, content, key, encrypted=True):
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    body = await tea_cbc_encrypt(await build_padded(content), key) if encrypted else content
    hdr = bytearray([msg_key, 0])
    for code in layout:
        value = {0: so, 1: cmd, 2: oid, 3: flags, 4: len(body)}[code]
        if _FIELD_SIZES[code] == 1:
            hdr.append((value & 0xFF) ^ k)
        else:
            v = ((value & 0xFFFF) ^ v80) & 0xFFFF
            hdr.append(v & 0xFF)
            hdr.append((v >> 8) & 0xFF)
    packet = bytearray(hdr + body)
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet)


async def build_hello_packet(text, key, layout):
    data = text.encode("utf-8")[:25]
    content = len(data).to_bytes(4, "little") + data + b"\x00" * 9
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    layout = [int(c) for c in str(layout).strip()]
    enc_body = await tea_cbc_encrypt(await build_padded(content), key)
    header_bytes = await encode_header(layout, 1, 1, 0, 1, len(enc_body), k, v80)
    packet = bytearray([0x63, 0x00]) + header_bytes + enc_body
    packet[1] = await crc7_buff(0, bytes(packet[2:])) & 0x7F
    return bytes(packet).hex()


# ── varint primitives ──────────────────────────────────────────────────────
def _put_varint(out, v):
    v = int(v)
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    out.append(v & 0x7F)


def _put_zigvarint(out, v):
    z = (int(v) << 1) ^ (int(v) >> 63)
    _put_varint(out, z & 0xFFFFFFFFFFFFFFFF)


def _put_float_bits(out, f):
    bits = struct.unpack("<I", struct.pack("<f", float(f)))[0]
    _put_varint(out, bits)


def _put_string(out, s):
    raw = s.encode("utf-8") if isinstance(s, str) else s
    _put_zigvarint(out, len(raw))
    out += raw


def _rd_varint(b, p):
    v = i = 0
    while True:
        c = b[p + i]
        v |= (c & 0x7F) << (7 * i)
        i += 1
        if not c & 0x80:
            return v, p + i


def _zag(v):
    return (v >> 1) ^ -(v & 1)


# ── join / split token ────────────────────────────────────────────────────
def _tea_encrypt_len(n):
    t = 1 + _SALT_LEN + n + _ZERO_LEN
    r = t % 8
    return t + (8 - r if r else 0)


def _dg_size(token_len, reliable=True):
    zv = bytearray()
    _put_zigvarint(zv, token_len)
    body = len(zv) + token_len
    return (HDR_RELIABLE if reliable else 8) + _tea_encrypt_len(body)


def split_token_bytes(token_bytes):
    n = len(token_bytes)
    raw = int(n * 0.85)
    p1 = raw - (raw % 40)
    while UDP_HEAD_AND_ENCRY_SIZE + _dg_size(p1) > MTU_LIMIT and p1 > 40:
        p1 -= 40
    return token_bytes[:p1], token_bytes[p1:]


def build_join_info_head(account_id, game_mode=15, match_mode=1, map_id=1,
                         country="IND", client_version="1.132.13",
                         client_version_code="2019121229",
                         client_url=("csoversea.stronghold.freefiremobile.com;"
                                     "0.0.0.0;34.126.76.45;34.87.177.14;"
                                     "34.87.170.230;35.185.183.57"),
                         room_id=0, match_id=0,
                         drift_bottle_owner_id=0, drift_bottle_owner_name="",
                         enable_antihack_tick=1, friend_count=0,
                         client_ip="", client_fingerprint="",
                         session_tag=0, is_emulator=1):
    room = int(match_id or room_id)
    b = bytearray()
    _put_varint(b, int(account_id))
    _put_varint(b, room)
    b.append(1)
    b.append(int(game_mode) & 0xFF)
    _put_varint(b, room)
    b.append(int(map_id) & 0xFF)
    b.append(0); _put_varint(b, 0); _put_varint(b, 0); b.append(0)
    b.append(int(is_emulator) & 0xFF)
    b.append(0); b.append(1); b.append(2); b.append(3)
    b.append(int(enable_antihack_tick) & 0xFF)
    b.append(1)
    _put_string(b, country)
    _put_varint(b, 0)
    b.append(1); b.append(2); b.append(0); b.append(1); b.append(0); b.append(0); b.append(4)
    _put_string(b, client_version)
    _put_string(b, client_version_code)
    _put_string(b, client_url)
    b.append(0); b.append(0)
    _put_varint(b, int(friend_count))
    b.append(0)
    _put_varint(b, int(drift_bottle_owner_id))
    _put_string(b, drift_bottle_owner_name or "")
    b.append(1)
    _put_string(b, ""); _put_string(b, "")
    b.append(0)
    _put_varint(b, 0); _put_varint(b, 0)
    b.append(0); b.append(0); b.append(0)
    _put_varint(b, 0)
    _put_string(b, "")
    _put_varint(b, 0)
    b.append(0); b.append(1); b.append(0); b.append(0)
    _put_varint(b, 0); _put_varint(b, 0)
    b.append(0); b.append(1)
    _put_string(b, "")
    _put_varint(b, 0)
    b.append(0); b.append(0); b.append(0)
    b.append(int(match_mode) & 0xFF)
    b.append(0)
    _put_varint(b, int(session_tag))
    b.append(2); b.append(0)
    _put_string(b, client_ip or "")
    _put_string(b, client_fingerprint or "")
    return bytes(b)


def build_join_post_body(account_id, token_part2, **kw):
    body = bytearray()
    body += build_join_info_head(account_id, **kw)
    _put_string(body, token_part2)
    return bytes(body)


async def build_join_match_startup(join_token, udp_key, match_code, account_id, block_val,
                                   server_ip="", region="IND",
                                   client_version="1.132.13",
                                   client_version_code="2019121229",
                                   access_token="", match_id=0, country="IND",
                                   map_id=1, game_mode=15, match_mode=1):
    join_token = join_token.strip()
    udp_key_b = bytes.fromhex(udp_key)
    match_code = [int(c) for c in str(match_code).strip()]
    enc_token = join_token.encode("utf-8") if isinstance(join_token, str) else join_token
    part1, part2 = split_token_bytes(enc_token)
    prepare_body = bytearray()
    _put_string(prepare_body, part1)
    prepare_pkt = (await build_packet(0x5E, match_code, 2, 447, 0, 1,
                                      bytes(prepare_body), udp_key_b)).hex()
    post_body = build_join_post_body(
        account_id, part2,
        game_mode=game_mode, match_mode=match_mode, map_id=map_id,
        country=country, client_version=client_version,
        client_version_code=client_version_code,
        match_id=int(match_id or block_val),
        client_ip=server_ip.split(":")[0] if server_ip else "",
    )
    post_pkt = await build_packet(0x5A, match_code, 2, 448, 1, 1, post_body, udp_key_b)
    return [prepare_pkt], post_pkt.hex()


async def decode_packet(packet, key, mask=None):
    data = bytes(packet) if isinstance(packet, bytes) else bytes.fromhex(packet)
    if len(data) < 8:
        return None
    k = key[0]
    v80 = ((k << 8) | k) & 0xFFFF
    crc_ok = (data[1] & 0x7F) == await crc7_buff(0, data[2:])
    if mask:
        ru, nr = await layouts_from_mask(mask)
        layouts = [("RUDP", ru), ("nonRUDP", nr)]
    else:
        layouts = [("RUDP", list(p)) for p in itertools.permutations([0, 1, 2, 3, 4])]
        layouts += [("nonRUDP", list(p)) for p in itertools.permutations([0, 1, 3, 4])]
    cands = []
    for kind, layout in layouts:
        off = 2
        f = {}
        ok = True
        for code in layout:
            size = _FIELD_SIZES[code]
            if off + size > len(data):
                ok = False
                break
            f[_FIELD_NAMES[code]] = (data[off] ^ k) if size == 1 else \
                ((data[off] | (data[off + 1] << 8)) ^ v80) & 0xFFFF
            off += size
        if not ok:
            continue
        if f["flags"] > 7 or f["sendOption"] > 7:
            continue
        if f["length"] != len(data) - off:
            continue
        body = data[off:off + f["length"]]
        content = None
        if f["flags"] & 1:
            if len(body) < 8 or len(body) % 8 != 0:
                continue
            content = await oicq_unpad(await tea_cbc_decrypt(body, key))
            if content is None:
                continue
        else:
            content = body
        score = (1 if crc_ok else 0) + (1 if content is not None else 0)
        cands.append({"kind": kind, "layout": layout, "headerLen": off,
                      "msgKey": data[0], "cmd": f["cmd"], "flags": f["flags"],
                      "sendOrder": f["sendOption"], "orderId": f.get("orderId"),
                      "length": f["length"], "content": content,
                      "crcOk": crc_ok, "score": score})
    if not cands:
        return None
    cands.sort(key=lambda c: c["score"], reverse=True)
    return cands[0]


# ── state builders ─────────────────────────────────────────────────────────
def build_player_state_upload(player_id, pos, rot, tdir, vel, aim_float,
                              server_time, physx_state=0, physx_pose=0,
                              platform=0, low_grav=0, ping=0,
                              jump=0, slide=0, custom=0):
    o = bytearray()
    _put_varint(o, int(player_id))
    _put_zigvarint(o, pos[0]); _put_zigvarint(o, pos[1]); _put_zigvarint(o, pos[2])
    _put_zigvarint(o, rot[0]); _put_zigvarint(o, rot[1]); _put_zigvarint(o, rot[2])
    _put_zigvarint(o, tdir[0]); _put_zigvarint(o, tdir[1])
    _put_zigvarint(o, vel[0]); _put_zigvarint(o, vel[1]); _put_zigvarint(o, vel[2])
    o.append(physx_state & 0xFF)
    o.append(physx_pose & 0xFF)
    _put_float_bits(o, aim_float[0])
    _put_float_bits(o, aim_float[1])
    _put_float_bits(o, aim_float[2])
    _put_varint(o, platform)
    o.append(1 if low_grav else 0)
    _put_varint(o, ping)
    o.append(jump & 0xFF)
    _put_varint(o, slide)
    o.append(custom & 0xFF)
    _put_varint(o, server_time & 0xFFFFFFFF)
    return bytes(o)


# ── decoders ───────────────────────────────────────────────────────────────
def parse_player_join(body):
    if body is None or len(body) < 4:
        return None
    try:
        p = 0
        user_id, p = _rd_varint(body, p)
        _samo, p = _rd_varint(body, p)
        player_id, p = _rd_varint(body, p)
        raw_len, p = _rd_varint(body, p)
        n = _zag(raw_len)
        name = body[p:p + n].decode("utf-8", "replace")
    except (IndexError, ValueError):
        return None
    return user_id, player_id, name


def decode_my_state(body):
    if body is None or len(body) < 6:
        return None
    try:
        p = 0
        _mt, p = _rd_varint(body, p)
        _cnt, p = _rd_varint(body, p)
        p += 1
        x, p = _rd_varint(body, p)
        y, p = _rd_varint(body, p)
        z, p = _rd_varint(body, p)
    except (IndexError, ValueError):
        return None
    return (_zag(x), _zag(y), _zag(z))


def decode_players_v2(body):
    players = {}
    if body is None or len(body) < 4:
        return players
    p = 2
    while p < len(body) - 1:
        try:
            short_id = body[p]; p += 1
            x, p = _rd_varint(body, p); y, p = _rd_varint(body, p); z, p = _rd_varint(body, p)
            vx, p = _rd_varint(body, p); vy, p = _rd_varint(body, p); vz, p = _rd_varint(body, p)
            yrot = body[p]; p += 1
            aim_y = body[p]; p += 1
            aim_xz = body[p]; p += 1
            pstate = body[p]; p += 1
            ppose = body[p]; p += 1
            _plat, p = _rd_varint(body, p)
            _cust = body[p]; p += 1
        except (IndexError, ValueError):
            break
        pos = (_zag(x), _zag(y), _zag(z))
        if not (1 <= short_id <= 64):
            break
        if any(abs(v) > 4000000 for v in pos):
            break
        players[short_id] = {
            "pos": pos, "vel": (_zag(vx), _zag(vy), _zag(vz)),
            "yrot": yrot, "aim_y": aim_y, "aim_xz": aim_xz,
            "physx_state": pstate, "physx_pose": ppose,
        }
    return players


def decode_server_time(body):
    if not body:
        return None
    try:
        tick, p = _rd_varint(body, 0)
        phase = body[p] if p < len(body) else 0
    except (IndexError, ValueError):
        return None
    return tick, phase


def _read_vec2pos(b, p):
    x, p = _rd_varint(b, p); z, p = _rd_varint(b, p)
    return (_zag(x), _zag(z)), p


def decode_safezone(body):
    if not body:
        return None
    try:
        p = 0
        stage = body[p]; p += 1
        outer_center, p = _read_vec2pos(body, p)
        outer_radius, p = _rd_varint(body, p)
        inner_center, p = _read_vec2pos(body, p)
        inner_radius, p = _rd_varint(body, p)
        _tst = body[p] if p < len(body) else 0; p += 1
        start_time, p = _rd_varint(body, p)
        end_time, p = _rd_varint(body, p)
    except (IndexError, ValueError):
        return None
    return {"stage": stage, "outer_center": outer_center, "outer_radius": outer_radius,
            "inner_center": inner_center, "inner_radius": inner_radius,
            "start": start_time, "end": end_time}


def parse_gri_block(body):
    if body is None or len(body) < 2:
        return {}
    try:
        block_len = struct.unpack_from("<H", body, 0)[0]
    except struct.error:
        return {}
    p = 2
    end = min(2 + block_len, len(body))
    fields = {}
    while p < end:
        fid = body[p]; p += 1
        if p >= end:
            break
        try:
            v, p = _rd_varint(body, p)
        except (IndexError, ValueError):
            break
        fields[fid] = v
    return fields


def get_match_phase(body):
    fields = parse_gri_block(body)
    if 3 not in fields:
        return None
    value = fields[3]
    if value < 0x10000:
        return None
    phase = (value >> 16) & 0xFFFF
    start = (value >> 32) & 0xFFFFFFFF
    end = value & 0xFFFF
    return phase, fields.get(2), start, end


def decode_quick_chat(body):
    if body is None or len(body) < 3:
        return None
    try:
        p = 0
        chat_id, p = _rd_varint(body, p)
        _item, p = _rd_varint(body, p)
        sender, p = _rd_varint(body, p)
    except (IndexError, ValueError):
        return None
    return chat_id, sender & 0xFF, sender


# ── movement ───────────────────────────────────────────────────────────────
class MovementState:
    def __init__(self, account_id):
        self.account_id = int(account_id)
        self.my_id = None
        self.my_short = None
        self.my_pos = None
        self.server_pos = None
        self.target_short = None
        self.target_pos = None
        self.target_seen = None
        self.target_vel = (0.0, 0.0)
        self.target_pose = 0
        self.target_state = 0
        self.target_yrot = 0
        self.target_aim_y = 0
        self.target_aim_xz = 0
        self.zone_center = None
        self.zone_radius = 0.0
        self.phase = None
        self.round_no = None
        self.server_tick = None
        self.tick_local = None
        self.tick_rate = 30.0
        self.alive = True
        self.downed = {}
        self.roster = {}
        self.joined_at = None
        self.blocked = 0
        self.yaw = 0.0
        self.orbit_angle = 0.0

    def teammates(self):
        if self.my_id is None:
            return set()
        team = (self.my_id >> 24) & 0xFF
        return {s for s, (fid, _) in self.roster.items()
                if (fid >> 24) & 0xFF == team and s != self.my_short}

    def set_identity(self, full_id):
        self.my_id = int(full_id)
        self.my_short = self.my_id & 0xFF
        if self.joined_at is None:
            self.joined_at = time.time()

    def add_player(self, full_id, name):
        self.roster[int(full_id) & 0xFF] = (int(full_id), name)

    def name_of(self, short):
        entry = self.roster.get(short)
        return entry[1] if entry else "?"

    def seed_my_pos(self, pos):
        self.server_pos = pos
        if self.my_pos is None:
            self.my_pos = pos
            self.blocked = 0
            return
        dx = pos[0] - self.my_pos[0]
        dz = pos[2] - self.my_pos[2]
        gap = math.sqrt(dx * dx + dz * dz)
        if gap > 120000.0:
            self.my_pos = pos
            self.blocked = 0
        elif gap > 1500.0:
            self.blocked += 1
            if self.blocked >= 5:
                self.my_pos = pos
                self.blocked = 0
        else:
            self.blocked = 0

    def set_target(self, short):
        if self.my_short is not None and short == self.my_short:
            return False
        if short != self.target_short:
            self.target_pos = None
        self.target_vel = (0.0, 0.0)
        self.target_seen = None
        self.target_short = short
        return True

    def update_target(self, info, now):
        prev_pos, prev_seen = self.target_pos, self.target_seen
        self.target_pos = info["pos"]
        self.target_seen = now
        if prev_pos is not None and prev_seen is not None:
            dt = now - prev_seen
            if 0.01 < dt < 2.0:
                vx = (info["pos"][0] - prev_pos[0]) / dt
                vz = (info["pos"][2] - prev_pos[2]) / dt
                if abs(vx) < 30000 and abs(vz) < 30000:
                    self.target_vel = (vx, vz)
        self.target_yrot = info.get("yrot", self.target_yrot)
        self.target_aim_y = info.get("aim_y", self.target_aim_y)
        self.target_aim_xz = info.get("aim_xz", self.target_aim_xz)
        self.target_state = info.get("physx_state", self.target_state)
        self.target_pose = info.get("physx_pose", self.target_pose)

    def sync_clock(self, tick, now):
        if self.server_tick is not None and self.tick_local is not None:
            dt = now - self.tick_local
            dtick = tick - self.server_tick
            if dt > 0.5 and 0 < dtick < 10000:
                self.tick_rate = self.tick_rate * 0.7 + (dtick / dt) * 0.3
        self.server_tick = tick
        self.tick_local = now

    def server_time(self, now):
        if self.server_tick is None:
            if self.joined_at is None:
                return 0
            return int((now - self.joined_at) * 1000.0) & 0xFFFFFFFF
        elapsed = now - self.tick_local
        ticks = self.server_tick + elapsed * self.tick_rate
        return int(ticks * 1000.0 / self.tick_rate) & 0xFFFFFFFF


class MovementPlanner:
    def __init__(self, step=STEP_PER_TICK, orbit_fraction=0.55, orbit_speed=6.0,
                 auto_zone=True, move_in_prepare=True, stick_dist=150.0,
                 max_step=None, coast_limit=3.0):
        self.step = float(step)
        self.max_step = float(max_step or step * 1.25)
        self.orbit_fraction = float(orbit_fraction)
        self.orbit_speed = float(orbit_speed)
        self.auto_zone = bool(auto_zone)
        self.move_in_prepare = bool(move_in_prepare)
        self.stick_dist = float(stick_dist)
        self.coast_limit = float(coast_limit)
        self._last_yaw = 0.0

    def next_yaw(self):
        return self._last_yaw

    def aim_point(self, st, now):
        rescue = self._rescue_point(st)
        if rescue is not None:
            return rescue
        target = self._target_point(st, now)
        zone = self._zone_point(st)
        if target is None:
            return zone
        if zone is not None and self._outside_zone(st, target):
            return zone
        return target

    def _target_point(self, st, now):
        if st.target_pos is None:
            return None
        if st.target_seen is not None:
            gap = now - st.target_seen
            if 0.05 < gap < self.coast_limit:
                vx, vz = st.target_vel
                return (st.target_pos[0] + vx * gap,
                        st.target_pos[1],
                        st.target_pos[2] + vz * gap)
        return st.target_pos

    def _rescue_point(self, st):
        if not st.downed or st.my_pos is None:
            return None
        best, best_d = None, None
        for pos in st.downed.values():
            if pos is None:
                continue
            dx = pos[0] - st.my_pos[0]
            dz = pos[2] - st.my_pos[2]
            d = math.sqrt(dx * dx + dz * dz)
            if best_d is None or d < best_d:
                best, best_d = pos, d
        return best

    def _zone_point(self, st):
        if not self.auto_zone or st.zone_center is None or st.zone_radius <= 0:
            return None
        cx, cz = st.zone_center[0], st.zone_center[-1]
        y = st.my_pos[1] if st.my_pos else 0
        ring = st.zone_radius * self.orbit_fraction
        if st.my_pos is not None:
            dx = st.my_pos[0] - cx
            dz = st.my_pos[2] - cz
            here = math.sqrt(dx * dx + dz * dz)
            if here <= ring * 1.15:
                if here > 1:
                    st.orbit_angle = math.degrees(math.atan2(dz, dx))
                stride = float(self.step)
                max_deg = math.degrees(stride / max(ring, 1)) * 0.85
                st.orbit_angle = (st.orbit_angle + min(self.orbit_speed, max_deg)) % 360.0
                rad = math.radians(st.orbit_angle)
                return (cx + ring * math.cos(rad), y, cz + ring * math.sin(rad))
        return (cx, y, cz)

    def _outside_zone(self, st, point):
        if st.zone_center is None or st.zone_radius <= 0:
            return False
        cx, cz = st.zone_center[0], st.zone_center[-1]
        dx = point[0] - cx
        dz = point[2] - cz
        return math.sqrt(dx * dx + dz * dz) > st.zone_radius * 0.75

    def plan(self, st, now):
        if st.my_pos is None or st.my_id is None:
            return None
        my = st.my_pos
        if st.phase is None:
            return my, 0.0, False
        phases = (PHASE_FIGHT,)
        if self.move_in_prepare:
            phases = (PHASE_FIGHT, PHASE_PREPARE, 2, 9)
        if st.phase not in phases:
            return my, 0.0, False
        aim = self.aim_point(st, now)
        if aim is None:
            return my, 0.0, False
        dx = aim[0] - my[0]
        dz = aim[2] - my[2]
        dist = math.sqrt(dx * dx + dz * dz)
        ty = aim[1] if len(aim) > 2 else my[1]
        new_y = int(my[1] + (ty - my[1]) * 0.35)
        if dist <= self.stick_dist or dist < 1e-6:
            return (my[0], new_y, my[2]), dist, False
        step = float(self.step)
        if dist > 8000.0:
            step = self.max_step
        move = step if dist > step else dist
        nx = my[0] + dx / dist * move
        nz = my[2] + dz / dist * move
        return (int(nx), new_y, int(nz)), dist, True


def _build_position_body(player_id, old_pos, new_pos, aim_yaw, server_time, moving):
    if moving and old_pos is not None:
        dx = new_pos[0] - old_pos[0]
        dz = new_pos[2] - old_pos[2]
        dist = math.sqrt(dx * dx + dz * dz)
        if dist >= 1:
            ux, uz = dx / dist, dz / dist
            vel = (int(ux * 500), 0, int(uz * 500))
            rot = (int(ux * 100), 0, int(uz * 100))
            tdir = (int(ux * 100), int(uz * 100))
            aim = (ux, 0.0, uz)
            pose = POSE_DASHING
        else:
            vel = (0, 0, 0)
            rot = (0, 0, 0)
            tdir = (0, 0)
            aim = (0.0, 0.0, 0.0)
            pose = POSE_STANDING
    else:
        vel = (0, 0, 0)
        rad = math.radians(aim_yaw)
        fx, fz = math.sin(rad), math.cos(rad)
        rot = (int(fx * 100), 0, int(fz * 100))
        tdir = (int(fx * 100), int(fz * 100))
        aim = (fx, 0.0, fz)
        pose = POSE_STANDING
    return build_player_state_upload(
        player_id, new_pos, rot, tdir, vel, aim, server_time,
        physx_state=0, physx_pose=pose, ping=90)


# ── dispatch ───────────────────────────────────────────────────────────────
def dispatch_incoming(cmd, body, st, tag, verbose=False):
    if body is None:
        return
    if cmd == CMD_PLAYER_JOIN:
        info = parse_player_join(body)
        if info is None:
            return
        uid, full_id, name = info
        st.add_player(full_id, name)
        if uid == st.account_id:
            st.set_identity(full_id)
    elif cmd == CMD_MY_STATE:
        pos = decode_my_state(body)
        if pos is not None:
            st.seed_my_pos(pos)
            _live_update_player(tag, pos=list(pos), last_seen=time.time())
    elif cmd == CMD_OTHER_STATES:
        players = decode_players_v2(body)
        mates = st.teammates()
        for short, info in players.items():
            if short not in mates:
                continue
            if info.get("physx_pose") == 8:
                st.downed[short] = info["pos"]
            elif short in st.downed:
                st.downed.pop(short, None)
        if st.target_short is not None:
            info = players.get(st.target_short)
            if info is not None:
                st.update_target(info, time.time())
    elif cmd == CMD_SERVER_TIME:
        parsed = decode_server_time(body)
        if parsed is not None:
            st.sync_clock(parsed[0], time.time())
            with MATCH_LOCK:
                MATCH_STATE["server_tick"] = parsed[0]
                MATCH_STATE["tick_rate"] = st.tick_rate
    elif cmd == CMD_GRI_SYNC:
        parsed = get_match_phase(body)
        if parsed is not None:
            phase, round_no, _s, _e = parsed
            st.phase = phase
            if round_no is not None:
                st.round_no = round_no
            with MATCH_LOCK:
                MATCH_STATE["phase"] = phase
    elif cmd == CMD_SAFE_ZONE:
        zone = decode_safezone(body)
        if zone is None:
            return
        center = zone.get("inner_center") or zone.get("outer_center")
        radius = zone.get("inner_radius") or zone.get("outer_radius") or 0
        if center and radius > 0:
            st.zone_center = (center[0], 0, center[1])
            st.zone_radius = radius * ZONE_RADIUS_SCALE
            with MATCH_LOCK:
                MATCH_STATE["zone"] = {
                    "center": [center[0], center[1]],
                    "radius": st.zone_radius,
                }
    elif cmd == CMD_QUICK_CHAT:
        parsed = decode_quick_chat(body)
        if parsed is None:
            return
        chat_id, short, _raw = parsed
        if chat_id in (QUICK_CHAT_FOLLOW, QUICK_CHAT_HELP):
            st.set_target(short)
    elif cmd == CMD_DEAD:
        try:
            pid, _ = _rd_varint(body, 0)
        except (IndexError, ValueError):
            return
        if st.my_id is not None and pid == st.my_id:
            st.alive = False
            _live_update_player(tag, alive=False)


# ── movement loop ─────────────────────────────────────────────────────────
async def movement_loop(sock, remote_addr, udp_key_b, match_code, state, stop_event, tag):
    planner = MovementPlanner()
    nr = (await layouts_from_mask(match_code))[1]
    loop = asyncio.get_event_loop()
    next_tick = time.time()
    while not stop_event.is_set():
        now = time.time()
        if now < next_tick:
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=next_tick - now)
                break
            except asyncio.TimeoutError:
                pass
            continue
        next_tick += MOVE_INTERVAL
        if next_tick < now:
            next_tick = now + MOVE_INTERVAL
        if not state.alive or state.my_id is None:
            continue
        planned = planner.plan(state, now)
        if planned is None:
            continue
        new_pos, dist, moving = planned
        old_pos = state.my_pos
        state.my_pos = new_pos
        yaw = planner.next_yaw()
        srv_time = state.server_time(now)
        body = _build_position_body(state.my_id, old_pos, new_pos, yaw, srv_time, moving)
        pkt = await build_packet(0x6B, nr, 0, CMD_MY_STATE, None, 1,
                                 body, udp_key_b, encrypted=True)
        try:
            await loop.sock_sendto(sock, pkt, remote_addr)
        except Exception:
            pass


# ── main UDP loop ─────────────────────────────────────────────────────────
async def play_game(server_ip_port, prepare_packets, post_packet, udp_key, match_code,
                    account_id, player_region, client_version, tag="[?]",
                    account_jwt="", sleep_ms=0, squad_done=None, player_name="?"):
    match_start = time.time()
    ping_task = afk_task = hello_task = sock = None
    ping_stop = asyncio.Event()
    afk_stop = asyncio.Event()
    state = MovementState(account_id)
    reason = "ended"

    _live_set_player(tag, {
        "name": player_name,
        "ingame_id": account_id,
        "alive": True,
        "joined": False,
        "pos": None,
        "last_seen": time.time(),
    })

    try:
        ip, port = server_ip_port.split(":")
        port = int(port)
        resolved_ip = socket.gethostbyname(ip)
        loop = asyncio.get_event_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        optimize_udp_socket(sock)
        sock.setblocking(False)
        udp_key_b = bytes.fromhex(udp_key)
        remote = (resolved_ip, port)
        gap = sleep_ms / 1000.0 if sleep_ms else 0.02

        if account_jwt:
            auth_pkt = build_auth_datagram(account_jwt, account_id, player_region)
            await loop.sock_sendto(sock, auth_pkt, remote)

        hello_hex = await build_hello_packet(f"{account_id}_2585", udp_key_b, match_code)
        hello_bytes = bytes.fromhex(hello_hex)
        await loop.sock_sendto(sock, hello_bytes, remote)
        _live_log(f"{tag} UDP connected remote={resolved_ip}:{port}")

        ack_state = "waiting_for_hello_reply"
        startup_sent = False
        local_closed = False
        send_lock = asyncio.Lock()
        nr = (await layouts_from_mask(match_code))[1]

        async def ka_loop():
            pklist = [0x66, 0x6D, 0x69, 0x6C, 0x6B, 0x6E, 0x6F, 0x70]
            i = 0
            while not ping_stop.is_set():
                if ack_state != "waiting_for_hello_reply":
                    break
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=0.1)
                except asyncio.TimeoutError:
                    pass
            while not ping_stop.is_set():
                pk = pklist[i % len(pklist)]
                cnt = int(time.time() * 1000) & 0xFFFFFFFF
                pkt = await build_packet(pk, nr, 0, 3, None, 0,
                                         cnt.to_bytes(4, "little") + b"\x00\x00\x00",
                                         udp_key_b, encrypted=False)
                try:
                    await loop.sock_sendto(sock, pkt, remote)
                except Exception:
                    pass
                i += 1
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=3.0)
                except asyncio.TimeoutError:
                    pass

        async def hello_retry_loop():
            for _ in range(8):
                if ping_stop.is_set() or ack_state != "waiting_for_hello_reply":
                    return
                try:
                    await asyncio.wait_for(ping_stop.wait(), timeout=0.8)
                except asyncio.TimeoutError:
                    pass
                if ping_stop.is_set() or ack_state != "waiting_for_hello_reply":
                    return
                try:
                    await loop.sock_sendto(sock, hello_bytes, remote)
                except Exception:
                    pass

        ping_task = asyncio.create_task(ka_loop())
        hello_task = asyncio.create_task(hello_retry_loop())
        afk_task = asyncio.create_task(
            movement_loop(sock, remote, udp_key_b, match_code, state, afk_stop, tag))
        last_activity = time.time()

        async def send_join_match():
            nonlocal ack_state, startup_sent
            if startup_sent:
                return
            async with send_lock:
                if startup_sent:
                    return
                for p in prepare_packets:
                    await loop.sock_sendto(sock, bytes.fromhex(p), remote)
                    await asyncio.sleep(gap)
                await asyncio.sleep(gap)
                await loop.sock_sendto(sock, bytes.fromhex(post_packet), remote)
                startup_sent = True
                ack_state = "startup_sent"
                _live_log(f"{tag} -> PREPARE+POST sent")

        while not local_closed:
            if time.time() - match_start > MATCH_MAX_LIFETIME:
                reason = "ended"
                break
            try:
                resp, sa = await asyncio.wait_for(
                    loop.sock_recvfrom(sock, 65535), timeout=1.5)
                if resp:
                    last_activity = time.time()
                    with MATCH_LOCK:
                        MATCH_STATE["last_packet_at"] = last_activity
                    frame = await decode_packet(resp, udp_key_b, match_code)
                    if frame:
                        cmd = frame.get('cmd')
                        oid = frame.get('orderId')
                        msg_key = frame.get('msgKey', 0)
                        content = frame.get('content')

                        if msg_key < 100 and oid is not None:
                            da = await build_packet(
                                0x68, nr, 0, 2, None, 1,
                                ((oid + 1) & 0xFFFF).to_bytes(2, "little"),
                                udp_key_b)
                            await loop.sock_sendto(sock, da, sa)

                        if cmd == 1:
                            if ack_state == "waiting_for_hello_reply":
                                ack_state = "ready_to_send_startup"
                        elif cmd == 3:
                            c = content or b""
                            cnt = c[:4] if len(c) >= 4 else c
                            rp = await build_packet(0x6D, nr, 0, 3, None, 0,
                                                    cnt + b"\x00\x00\x00",
                                                    udp_key_b, encrypted=False)
                            await loop.sock_sendto(sock, rp, sa)
                        elif cmd == 130:
                            _live_log(f"{tag}   [OK] JOIN_MATCH_FINISHED - in game")
                            _live_update_player(tag, joined=True, last_seen=time.time())
                        elif cmd == 103:
                            _live_log(f"{tag}   [END] MATCH_END received")
                            local_closed = True
                            reason = "ended"
                        dispatch_incoming(cmd, content, state, tag)
            except asyncio.TimeoutError:
                pass
            except Exception as e:
                _live_log(f"{tag} UDP err: {e}")
                await asyncio.sleep(0.5)
            if ack_state == "ready_to_send_startup" and not startup_sent:
                await send_join_match()
            elif ack_state == "startup_sent" and (time.time() - last_activity) > 30:
                reason = "ended"
                break
    except Exception as e:
        _live_log(f"{tag} UDP err: {e}")
        reason = "error"
    finally:
        ping_stop.set()
        afk_stop.set()
        for t in (ping_task, hello_task, afk_task):
            if t:
                t.cancel()
        if sock:
            try:
                sock.close()
            except Exception:
                pass
        _live_log(f"{tag} UDP closed reason={reason}")
        _live_update_player(tag, alive=False, last_seen=time.time())
        if squad_done is not None:
            squad_done["count"] = squad_done.get("count", 0) + 1
            if squad_done["count"] >= squad_done["total"]:
                squad_done["event"].set()
    return reason


# ═══════════════════════════════════════════════════════════════════════════
#  SQUAD PROTOBUF HELPERS
# ═══════════════════════════════════════════════════════════════════════════
_C_S1 = "0200044B122D3B02010000000000000000000000000000E3172CED00"
_C_14_1 = b"\x32" + bytes([len(_C_S1)]) + _C_S1.encode() + b"\x30\x30" * 3
_C_14_3 = bytes.fromhex(
    "7e585c521207074f5d030c5c545104570455070f0a555a085201095701025b560601545606010f07100802487d5c4043481e07"
    "1f081a1709034c0757787500566b45627e7a6548407565577a700e7708627a047e7e041005447b5d655070547e437c607f7656"
    "5675704e5877525b5a5b515662410a105f5c5a4c1e637f1c7147430b4f6c557778605b67416b50635850500056575e005a7606"
    "057005067e0c15060045455e56447a665a6672694b5046524b057b79427c715560577b575f0a120e4b470e631b536262186b0f"
    "73406359475343795c481d7918564b47790c13054d1d714b5d75451740515f7e586d414e40595a03000e654e0741507a091b08"
    "4c6668777b1c4c676517505d6e7a4c4e7d7c791f5269057f42440207041005004d7e5c5977037d4a631f560255026b7a647e6b"
    "0007015503746353500e1a0048701a0153626506774f18065e0558610457421856007313771b60010b140745554d7f50477d68"
    "770662600646696876026242541c4a49037f74750a1204074f487402135059457f517b415266604a434506064e79004c5a7b4f"
    "700d14044a58454a5a7c5e5f5b764354425e1267735041537d6041180a6d694305"
)
_C_14_7 = bytes.fromhex("1d02474b420204030506171d677c716374687d5f557051565753")
_C_14_11 = b"\x03" + (
    "bbSQ69i8H3F5AdV2KyoVlWj2cgPtsEL3Pi8QcWkc/NJiGxtxXsmeZDDwFPKPbvd56sULGeaD3qha9S6hKIkIb3oXVAAFErlI76uU2p2AqNdJyaucxz1ba5ecHPCBohQR6E5Y1UzpsgpxutURpI8pbqY0tCpeL1bOT+F5UaysgFmTeoIalHxxEYPQx7OVJHElCV5el0vpIs98JSA3nB8FWin6ckz5Fd0sG4n2g0B7OUOvcreqilCT737xI24wPxLdidSr1AJ2MK0/m3ugV1iqzPXhttKyvfmMNVY8DoXBBUcYt3vpK7mgbnietrOqJIbJC3O4ygX6IWl/hkp+ngsjfeOZSornpzFnxM/kkqZgZjVOweXe61FRU6JsGSeTeY63kqA/mbCPfdwodSYJE2hXfVJofxRG1644gFPYRkCPUjJazd2l9WAh9kd86kYbjphbxwz55ciWvZ3sDJR11W96ezyxJPhJPD8FQoQVmno6BP4e7QI1xe+h35bkS1epZq6K6xUP5YtHFvqbhARMNQKUYYzXQWRFMNL1JgAeMJNO0+eCPL57+RXzRKtlgM/rVsIWhNw8Oo9SdP+7wsGrMK+HIOJaF1apAXNRQ9mCqxI="
).encode()


def _vi(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _one(field, v):
    if isinstance(v, dict):
        body = _pb(v)
        return _vi((field << 3) | 2) + _vi(len(body)) + body
    if isinstance(v, int):
        return _vi(field << 3) + _vi(v)
    if isinstance(v, (str, bytes)):
        b = v.encode() if isinstance(v, str) else v
        return _vi((field << 3) | 2) + _vi(len(b)) + b
    raise TypeError(type(v))


def _pb(fields):
    out = bytearray()
    for f, v in fields.items():
        if isinstance(v, list):
            for it in v:
                out += _one(f, it)
        else:
            out += _one(f, v)
    return bytes(out)


def _br_frame(ptype, region, proto, key, iv):
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(proto, 16))
    return bytes([ptype, region_byte(region)]) + len(enc).to_bytes(4, "big") + enc


def _br_idc(reg, pings=(75, 123)):
    return [{1: "IDC1", 2: pings[0], 3: reg},
            {1: "IDC2", 2: pings[1], 3: reg}]


def br_create_squad_pkt(region, client_version, key, iv):
    reg = str(region or "IND").upper()
    f = {
        1: 1,
        2: {
            2: b"\x01", 3: 1, 4: SQUAD_PLAYERS - 1, 5: "en",
            8: _br_idc(reg), 9: 2,
            10: bytes.fromhex("01090a0b12191a202729"),
            11: 1, 13: 1,
            14: {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
                 8: client_version or "1.132.13", 9: 6, 10: 2, 11: _C_14_11},
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
                 {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
            30: "https://dl-ind-production.freefiremobile.com/2832022628717E276054_7104117490_107_1767713981_0",
        },
    }
    return _br_frame(0x05, reg, _pb(f), key, iv)


def br_join_team_pkt(code, region, client_version, key, iv):
    reg = str(region or "IND").upper()
    field9 = {1: _C_14_1, 2: 40, 3: _C_14_3, 4: "w\\Z]", 6: 12, 7: _C_14_7,
              8: client_version or "1.132.13", 9: 6, 10: 2, 11: _C_14_11}
    f = {1: 4, 2: {
        4: bytes.fromhex("01090a0b121619201d2729"),
        5: str(code), 6: 6, 8: 1,
        9: field9,
        11: _br_idc(reg, (99, 136)),
        13: "en", 16: bytes.fromhex("374f521955"),
        20: [{1: 3, 2: 360}, {1: 4, 2: 391}, {1: 5, 2: 156},
             {1: 29, 2: 204}, {1: 22, 2: 118}, {1: 14, 2: 139}, {1: 21}],
        27: {1: 2, 2: 4}}}
    return _br_frame(0x05, reg, _pb(f), key, iv)


def br_start_squad_pkt(uid, region, key, iv):
    reg = str(region or "IND").upper()
    return _br_frame(0x05, reg,
                     _pb({1: 9, 2: {1: int(uid), 7: _br_idc(reg)}}),
                     key, iv)


async def send_op31(group_id, region, key, iv):
    fields = {1: 31, 2: {1: int(group_id)}}
    pkt = f"05{region_byte(region):02x}"
    proto = _pb(fields)
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(proto, 16)).hex()
    enc_bytes = bytes.fromhex(enc)
    return bytes.fromhex(pkt) + len(enc_bytes).to_bytes(4, "big") + enc_bytes


def _decode_frame_payload(payload):
    if not HAS_PARSER:
        return None
    try:
        parsed = Parser().parse(payload.hex())
        decoded = {}
        for r in parsed:
            wt = r.wire_type
            if wt == "length_delimited":
                try:
                    sub = r.data.results
                    nested = {}
                    for sr in sub:
                        if sr.wire_type == "length_delimited":
                            try:
                                inner = sr.data.results
                                nested_inner = {}
                                for ir in inner:
                                    if ir.wire_type == "length_delimited":
                                        nested_inner[str(ir.field)] = {"data": "nested"}
                                    else:
                                        nested_inner[str(ir.field)] = {"data": ir.data}
                                nested[str(sr.field)] = nested_inner
                            except Exception:
                                nested[str(sr.field)] = {"data": str(sr.data)}
                        else:
                            nested[str(sr.field)] = {"data": sr.data}
                    decoded[str(r.field)] = nested
                except Exception:
                    decoded[str(r.field)] = {"data": str(r.data)}
            else:
                decoded[str(r.field)] = {"data": r.data}
        return decoded
    except Exception:
        return None


def _extract_team_code(decoded, master_id):
    if not isinstance(decoded, dict):
        return None
    candidates = []
    r5 = decoded.get("5")
    if isinstance(r5, dict):
        for k in ("1", "2", "3", "4", "5", "6", "11"):
            v = r5.get(k)
            if isinstance(v, dict):
                v = v.get("data")
            if isinstance(v, (str, int)):
                candidates.append(str(v))
    for k in ("1", "2", "3"):
        v = decoded.get(k)
        if isinstance(v, dict):
            v = v.get("data")
        if isinstance(v, (str, int)):
            candidates.append(str(v))
    for c in candidates:
        if not c or c == str(master_id):
            continue
        if c.isdigit() and len(c) >= 12 and c != str(master_id):
            continue
        return c
    for c in candidates:
        if c and c != str(master_id):
            return c
    return None


def _match_info_from_frame(ptype, cmd, decoded, payload=None):
    is_matchmaking = (ptype == 0x03 and cmd == 5)
    is_reconnect = (ptype == 0x11 and cmd == 3)
    if not (is_matchmaking or is_reconnect):
        return None

    def _extract(d):
        if not isinstance(d, dict):
            return None
        r5 = d.get("5") or d.get(5) or {}
        if not isinstance(r5, dict):
            return None
        ip_port = r5.get("2") or r5.get(2)
        udp_key = r5.get("3") or r5.get(3)
        token = r5.get("4") or r5.get(4)
        mcode = r5.get("42") or r5.get(42)
        if isinstance(ip_port, dict):
            ip_port = ip_port.get("data")
        if isinstance(udp_key, dict):
            udp_key = udp_key.get("data")
        if isinstance(token, dict):
            token = token.get("data")
        if isinstance(mcode, dict):
            mcode = mcode.get("data")
        if (isinstance(ip_port, str) and ":" in ip_port
                and isinstance(udp_key, str)
                and isinstance(token, str) and mcode is not None):
            r5_clean = dict(r5)
            r5_clean["2"] = ip_port
            r5_clean["3"] = udp_key
            r5_clean["4"] = token
            r5_clean["42"] = str(mcode)
            return r5_clean
        return None

    result = _extract(decoded)
    if result:
        return result

    if payload is not None:
        try:
            alt = parse_proto(payload)
            alt_norm = {}
            for k, vals in alt.items():
                for kind, v in vals:
                    if kind == "bytes":
                        try:
                            nested = parse_proto(bytes.fromhex(v))
                            alt_norm[str(k)] = {
                                str(nk): [{"data": nv} for _, nv in nv_list]
                                for nk, nv_list in nested.items()
                            }
                            break
                        except Exception:
                            pass
                    else:
                        alt_norm.setdefault(str(k), []).append({"data": v})
            return _extract(alt_norm)
        except Exception:
            pass
    return None


def _collect_all_ints(obj, out):
    if isinstance(obj, dict):
        if "data" in obj and isinstance(obj["data"], int):
            out.add(obj["data"])
        for v in obj.values():
            _collect_all_ints(v, out)
    elif isinstance(obj, list):
        for x in obj:
            _collect_all_ints(x, out)
    elif isinstance(obj, int):
        out.add(obj)


# ═══════════════════════════════════════════════════════════════════════════
#  SLAVE / MASTER LOOPS
# ═══════════════════════════════════════════════════════════════════════════
async def slave_loop(acct, holder, match_infos, stop_evt):
    tag = acct["tag"]
    region = acct.get("region", "IND")
    ip, port = acct["game_server"].split(":")
    key, iv = acct["key"], acct["iv"]
    jwt = acct["jwt"]
    ingame_id = int(acct["ingame_id"])
    ts = acct["ts"]
    auth_online = await build_auth_packet(ingame_id, jwt, ts, key, iv, region, "OnLine")
    ka_bytes = await send_keep_alive(region)
    remote_version = acct["cfg"].get("remote_version", _PLAY_VERSION)

    while not stop_evt.is_set():
        try:
            reader, writer = await asyncio.open_connection(ip, int(port))
            writer.write(auth_online)
            await writer.drain()
            writer.write(ka_bytes)
            await writer.drain()
            _live_log(f"Tcp Connected => {acct.get('name', tag)}")

            ka_stop = asyncio.Event()

            async def ka_loop():
                while not ka_stop.is_set():
                    try:
                        await asyncio.sleep(15)
                        writer.write(ka_bytes)
                        await writer.drain()
                    except Exception:
                        return

            ka_task = asyncio.create_task(ka_loop())

            try:
                await asyncio.wait_for(holder["team_code_ready"].wait(), 30)
            except asyncio.TimeoutError:
                ka_stop.set()
                ka_task.cancel()
                writer.close()
                continue

            team_code = holder["team_code"]
            j = br_join_team_pkt(team_code, region, remote_version, key, iv)
            writer.write(j)
            await writer.drain()

            joined = False
            join_sent_at = time.time()
            buf = bytearray()

            while not stop_evt.is_set():
                try:
                    chunk = await asyncio.wait_for(reader.read(65536), timeout=1.0)
                except asyncio.TimeoutError:
                    if not joined and time.time() - join_sent_at > 3:
                        joined = True
                        holder["slave_joined"].add(ingame_id)
                        print(f"  Bot Joined The Team => {acct.get('name', tag)}")
                    continue
                except Exception:
                    break
                if not chunk:
                    break
                buf.extend(chunk)
                while len(buf) >= 5:
                    ptype = buf[0]
                    plen = int.from_bytes(buf[1:5], "big")
                    if plen > 100_000 or len(buf) < 5 + plen:
                        break
                    payload = bytes(buf[5:5 + plen])
                    del buf[:5 + plen]
                    decoded = _decode_frame_payload(payload)
                    cmd = None
                    if isinstance(decoded, dict):
                        v = decoded.get("4")
                        if isinstance(v, dict):
                            v = v.get("data")
                        if isinstance(v, int):
                            cmd = v
                    if ptype == 0x05 and plen >= 200 and not joined:
                        joined = True
                        holder["slave_joined"].add(ingame_id)
                        print(f"  Bot Joined The Team => {acct.get('name', tag)}")
                    minfo = _match_info_from_frame(ptype, cmd, decoded, payload)
                    if minfo is not None and tag not in match_infos:
                        match_infos[tag] = minfo

            ka_stop.set()
            ka_task.cancel()
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            if stop_evt.is_set():
                break
        except Exception:
            await asyncio.sleep(2.0)


async def master_loop(acct, slave_ids, holder, match_infos):
    tag = acct["tag"]
    region = acct.get("region", "IND")
    ip, port = acct["game_server"].split(":")
    key, iv = acct["key"], acct["iv"]
    jwt = acct["jwt"]
    ingame_id = int(acct["ingame_id"])
    ts = acct["ts"]
    slave_set = {int(x) for x in slave_ids}
    remote_version = acct["cfg"].get("remote_version", _PLAY_VERSION)

    auth_online = await build_auth_packet(ingame_id, jwt, ts, key, iv, region, "OnLine")
    ka_bytes = await send_keep_alive(region)

    reader, writer = await asyncio.open_connection(ip, int(port))
    writer.write(auth_online)
    await writer.drain()
    writer.write(ka_bytes)
    await writer.drain()
    _live_log(f"Tcp Connected => {acct.get('name', tag)}")

    ka_stop = asyncio.Event()

    async def ka_loop():
        while not ka_stop.is_set():
            try:
                await asyncio.sleep(15)
                writer.write(ka_bytes)
                await writer.drain()
            except Exception:
                return

    ka_task = asyncio.create_task(ka_loop())
    await asyncio.sleep(1.0)

    c = br_create_squad_pkt(region, remote_version, key, iv)
    writer.write(c)
    await writer.drain()
    print(f"  Team Created")

    created = False
    op31_sent = False
    buf = bytearray()

    async def start_watcher():
        try:
            await asyncio.wait_for(holder["team_code_ready"].wait(), 25)
        except asyncio.TimeoutError:
            return
        t0 = time.time()
        while time.time() - t0 < 25:
            if holder["slave_joined"] >= slave_set:
                break
            await asyncio.sleep(0.4)
        await asyncio.sleep(SETTLE_AFTER_ALL_JOIN)
        print(f"  Starting Match...")
        s = br_start_squad_pkt(ingame_id, region, key, iv)
        try:
            writer.write(s)
            await writer.drain()
        except Exception:
            return

    start_task = asyncio.create_task(start_watcher())

    try:
        while True:
            try:
                chunk = await asyncio.wait_for(reader.read(65536), timeout=30)
            except asyncio.TimeoutError:
                continue
            except Exception:
                break
            if not chunk:
                break
            buf.extend(chunk)
            while len(buf) >= 5:
                ptype = buf[0]
                plen = int.from_bytes(buf[1:5], "big")
                if plen > 100_000 or len(buf) < 5 + plen:
                    break
                payload = bytes(buf[5:5 + plen])
                del buf[:5 + plen]
                decoded = _decode_frame_payload(payload)
                cmd = None
                if isinstance(decoded, dict):
                    v = decoded.get("4")
                    if isinstance(v, dict):
                        v = v.get("data")
                    if isinstance(v, int):
                        cmd = v

                if ptype == 0x05 and isinstance(decoded, dict):
                    data = decoded.get("5", {})

                    if cmd == 1 and not created and plen >= 100:
                        gid = None
                        if isinstance(data, dict):
                            g = data.get("1")
                            if isinstance(g, dict):
                                g = g.get("data")
                            if isinstance(g, int):
                                gid = g
                        if gid is None:
                            gid = ingame_id
                        created = True
                        holder["group_id"] = gid

                    elif cmd == 32 and not holder["team_code"]:
                        tc_val = _extract_team_code(decoded, ingame_id)
                        if tc_val:
                            holder["team_code"] = tc_val
                            holder["team_code_ready"].set()
                            print(f"  Teamcode => {tc_val}")

                    if created and not op31_sent and holder["group_id"]:
                        op31_sent = True
                        try:
                            p31 = await send_op31(holder["group_id"], region, key, iv)
                            writer.write(p31)
                            await writer.drain()
                        except Exception:
                            pass

                    if cmd == 6:
                        found = set()
                        _collect_all_ints(decoded, found)
                        newj = found & slave_set
                        if newj:
                            holder["slave_joined"] |= newj

                    if cmd == 10:
                        print(f"  Match Started")

                minfo = _match_info_from_frame(ptype, cmd, decoded, payload)
                if minfo is not None and tag not in match_infos:
                    match_infos[tag] = minfo

    finally:
        start_task.cancel()
        try:
            await start_task
        except asyncio.CancelledError:
            pass
        ka_stop.set()
        ka_task.cancel()
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════════
#  LOGIN HELPERS
# ═══════════════════════════════════════════════════════════════════════════
async def _try_login_with_region(rec, account_region, tag):
    uid = rec.get("uid")
    password = rec.get("pass") or rec.get("password")
    open_id = rec.get("open_id")
    access_token = rec.get("access_token")
    platform = rec.get("platform")

    if not open_id or not access_token:
        open_id, access_token, platform = await get_guest_token(uid, password)
        rec["open_id"] = open_id
        rec["access_token"] = access_token
        rec["platform"] = platform
    platform = int(platform or 4)

    cfg_local = build_region_cfg(account_region)

    login = None
    last_err = None
    for attempt in range(1, 5):
        try:
            login = await asyncio.to_thread(
                major_login, tag, open_id, access_token, cfg_local,
                platform, account_region)
            break
        except Exception as e:
            last_err = e
            if "parse failed" in str(e) or "HTTP" in str(e):
                print(f"  [!] Token expired for {tag}, refreshing...")
                try:
                    open_id, access_token, platform = await get_guest_token(uid, password)
                    rec["open_id"] = open_id
                    rec["access_token"] = access_token
                    rec["platform"] = platform
                    platform = int(platform or 4)
                    login = await asyncio.to_thread(
                        major_login, tag, open_id, access_token, cfg_local,
                        platform, account_region)
                    break
                except Exception as e2:
                    last_err = e2
            await asyncio.sleep(min(2.0 * attempt, 10.0))

    if login is None:
        raise RuntimeError(f"{tag} major_login gave up: {last_err}")

    payload = decode_jwt_payload(login["jwt"]) if login.get("jwt") else {}
    lock_reg = (payload.get("lock_region") or "").upper()

    if lock_reg and lock_reg != account_region:
        account_region = lock_reg
        cfg_local = build_region_cfg(lock_reg)
        login = await asyncio.to_thread(
            major_login, tag, open_id, access_token, cfg_local,
            platform, lock_reg)

    ld = await asyncio.to_thread(
        get_login_data, tag, open_id, access_token, cfg_local,
        platform, login["jwt"])

    return {
        "tag": tag, "uid": uid, "ingame_id": login["account_id"],
        "open_id": open_id, "access_token": access_token, "jwt": login["jwt"],
        "key": _to_bytes(login.get("aes_key") or b""),
        "iv": _to_bytes(login.get("aes_iv") or b""),
        "ts": login.get("server_time", 0),
        "game_server": ld["game_server"], "chat_server": ld["chat_server"],
        "server_url": login.get("game_url"), "name": rec.get("name", "?"),
        "cfg": cfg_local,
        "region": account_region,
    }


async def login_account(rec, cfg, tag):
    account_region = (rec.get("region") or "IND").upper()
    attempts = [account_region]
    for fallback in ("IND", "BD", "ME", "SG", "ID", "TH", "VN", "PK", "US", "BR"):
        if fallback not in attempts:
            attempts.append(fallback)
    last_err = None
    for reg in attempts:
        try:
            acct = await _try_login_with_region(rec, reg, tag)
            if reg != account_region:
                rec["region"] = reg
            return acct
        except Exception as e:
            last_err = e
            if "implausible result" in str(e) or "HTTP" in str(e):
                rec["open_id"] = None
                rec["access_token"] = None
                rec["platform"] = None
                continue
            raise
    raise RuntimeError(f"{tag} login failed for all regions: {last_err}")


# ═══════════════════════════════════════════════════════════════════════════
#  SQUAD ORCHESTRATION (COMPLETED)
# ═══════════════════════════════════════════════════════════════════════════
async def run_one_squad(batch, region_hint=None):
    if not batch:
        return False
    if region_hint:
        cfg = build_region_cfg(region_hint)
    else:
        cfg = build_region_cfg(batch[0].get("region", "IND"))

    logged_in = []
    for i, rec in enumerate(batch):
        tag = "[M]" if i == 0 else f"[S{i}]"
        try:
            acct = await login_account(rec, cfg, tag)
            acct["tag"] = tag
            logged_in.append(acct)
            _live_log(f"{tag} login OK: {acct.get('name','?')} (id={acct['ingame_id']})")
        except Exception as e:
            _live_log(f"X {tag} login failed: {e}")
        await asyncio.sleep(1.5)

    if len(logged_in) < 2:
        _live_log("! Not enough accounts logged in (need >= 2)")
        return False

    master = logged_in[0]
    slaves = logged_in[1:]
    slave_ids = [int(s["ingame_id"]) for s in slaves]
    _live_log(f"Team Leader => {master.get('name', '?')} (id={master['ingame_id']})")

    with MATCH_LOCK:
        MATCH_STATE["match_id"] = master["ingame_id"]

    holder = {
        "group_id": None,
        "team_code": None,
        "team_code_ready": asyncio.Event(),
        "slave_joined": set(),
        "master_id": None,
    }
    match_infos = {}
    slave_stop = asyncio.Event()
    slave_tasks = [asyncio.create_task(
        slave_loop(s, holder, match_infos, slave_stop)) for s in slaves]
    await asyncio.sleep(2.0)
    master_task = asyncio.create_task(
        master_loop(master, slave_ids, holder, match_infos))

    expected_tags = [a["tag"] for a in logged_in]
    deadline = time.time() + 180
    while time.time() < deadline:
        if all(t in match_infos for t in expected_tags):
            break
        await asyncio.sleep(0.5)

    missing = [t for t in expected_tags if t not in match_infos]
    if missing:
        _live_log(f"! Missing match info for: {missing}")
        slave_stop.set()
        for t in slave_tasks + [master_task]:
            t.cancel()
        await asyncio.gather(*(slave_tasks + [master_task]), return_exceptions=True)
        return False

    _live_log(f"All {len(match_infos)} match infos received, launching UDP clients...")

    squad_done = {
        "event": asyncio.Event(),
        "count": 0,
        "total": 0,
        "started_at": time.time(),
    }
    udp_tasks = []
    for a in logged_in:
        r5 = match_infos[a["tag"]]
        try:
            ip_port = str(r5.get("2") or "")
            udp_key = str(r5.get("3") or "")
            token = str(r5.get("4") or "")
            mcode = str(r5.get("42") or "")
            if ":" not in ip_port or not udp_key or not token or not mcode:
                _live_log(f"! Bad match info for {a['tag']}: ip={ip_port} key={'yes' if udp_key else 'no'}")
                continue

            prep, post = await build_join_match_startup(
                join_token=token,
                udp_key=udp_key,
                match_code=mcode,
                account_id=int(a["ingame_id"]),
                block_val=0,
                server_ip=ip_port,
                region=a["region"],
                client_version=a["cfg"].get("remote_version", _PLAY_VERSION),
                access_token=a["access_token"],
                match_id=0,
                country=a["region"],
            )
            squad_done["total"] += 1
            task = asyncio.create_task(play_game(
                server_ip_port=ip_port,
                prepare_packets=prep,
                post_packet=post,
                udp_key=udp_key,
                match_code=mcode,
                account_id=int(a["ingame_id"]),
                player_region=a["region"],
                client_version=a["cfg"].get("remote_version", _PLAY_VERSION),
                tag=a["tag"],
                account_jwt=a["jwt"],
                squad_done=squad_done,
                player_name=a.get("name", "?"),
            ))
            udp_tasks.append(task)
            _live_log(f"{a['tag']} UDP launched → {ip_port}")
            await asyncio.sleep(0.5)
        except Exception as e:
            _live_log(f"X {a['tag']} startup failed: {e}")

    if not udp_tasks:
        slave_stop.set()
        for t in slave_tasks + [master_task]:
            t.cancel()
        await asyncio.gather(*(slave_tasks + [master_task]), return_exceptions=True)
        return False

    try:
        await asyncio.wait_for(squad_done["event"].wait(), timeout=SQUAD_TIMEOUT)
    except asyncio.TimeoutError:
        _live_log("! Squad timeout, stopping")
    for t in udp_tasks:
        t.cancel()
    await asyncio.gather(*udp_tasks, return_exceptions=True)

    slave_stop.set()
    for t in slave_tasks + [master_task]:
        t.cancel()
    await asyncio.gather(*(slave_tasks + [master_task]), return_exceptions=True)
    _live_log("Squad ended")
    with MATCH_LOCK:
        MATCH_STATE["active"] = False
    return True


# ═══════════════════════════════════════════════════════════════════════════
#  WEB PANEL STATE
# ═══════════════════════════════════════════════════════════════════════════
GEN_STATE = {
    "running": False, "total": 0, "done": 0,
    "success": 0, "failed": 0,
    "region": "IND", "started_at": None,
    "last_error": None, "accounts": [],
}
GEN_LOCK = threading.Lock()
MATCH_TASK = {"running": False, "task": None}


# ═══════════════════════════════════════════════════════════════════════════
#  WEB HANDLERS
# ═══════════════════════════════════════════════════════════════════════════
INDEX_HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FF Bot Panel — IND</title>
<style>
* { box-sizing: border-box; }
body {
  margin: 0; font-family: -apple-system, system-ui, sans-serif;
  background: #0f1115; color: #e1e4e8; padding: 20px;
}
h1 { font-size: 22px; margin: 0 0 16px; }
h2 { font-size: 15px; margin: 0 0 12px; color: #79c0ff; }
.card {
  background: #161b22; border: 1px solid #30363d; border-radius: 8px;
  padding: 16px; margin-bottom: 16px;
}
.row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 10px; }
input, button, select {
  background: #0d1117; color: #e1e4e8; border: 1px solid #30363d;
  padding: 8px 12px; border-radius: 6px; font-size: 14px; font-family: inherit;
}
input[type="number"] { width: 80px; }
button {
  cursor: pointer; background: #238636; border-color: #2ea043; font-weight: 600;
}
button:hover { background: #2ea043; }
button:disabled { background: #21262d; border-color: #30363d; color: #6e7681; cursor: not-allowed; }
button.secondary { background: #21262d; border-color: #30363d; }
button.secondary:hover { background: #30363d; }
.pill {
  display: inline-block; padding: 3px 8px; border-radius: 4px;
  font-size: 12px; font-weight: 600;
}
.pill.green { background: #1a7f37; color: #fff; }
.pill.red { background: #da3633; color: #fff; }
.pill.gray { background: #30363d; color: #c9d1d9; }
.pill.yellow { background: #9e6a03; color: #fff; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 8px; text-align: left; border-bottom: 1px solid #21262d; }
th { color: #8b949e; font-weight: 500; }
pre#logs {
  background: #0d1117; border: 1px solid #30363d; border-radius: 6px;
  padding: 10px; max-height: 280px; overflow-y: auto;
  font-size: 12px; line-height: 1.5; color: #c9d1d9;
  white-space: pre-wrap; word-break: break-all; margin: 0;
}
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 900px) { .grid { grid-template-columns: 1fr; } }
.stat { display: inline-block; margin-right: 20px; font-size: 13px; }
.stat b { color: #79c0ff; }
.region-badge {
  display: inline-block; padding: 2px 8px; background: #1f6feb;
  border-radius: 4px; font-size: 11px; font-weight: 700; letter-spacing: 1px;
}
</style>
</head>
<body>
<h1>⚡ FF Bot Panel <span class="region-badge">IND ONLY</span></h1>

<div class="grid">
  <div class="card">
    <h2>🎯 Generate Accounts</h2>
    <div class="row">
      <label>Count:</label>
      <input type="number" id="gen-count" value="4" min="1" max="50">
      <label>Name prefix:</label>
      <input type="text" id="gen-name" value="vai">
      <button id="btn-gen" onclick="doGen()">Generate</button>
    </div>
    <div>
      <span class="stat">Status: <b id="gen-status">idle</b></span>
      <span class="stat">Progress: <b id="gen-progress">0/0</b></span>
      <span class="stat">OK: <b id="gen-ok">0</b></span>
      <span class="stat">Fail: <b id="gen-fail">0</b></span>
    </div>
    <div id="gen-error" style="font-size:12px;color:#f85149;margin-top:6px;"></div>
  </div>

  <div class="card">
    <h2>🏰 Join Guild (Clan)</h2>
    <div class="row">
      <label>Guild ID:</label>
      <input type="text" id="clan-id" placeholder="numeric guild id">
      <button onclick="doJoinClan()">Join All</button>
    </div>
    <div id="clan-result" style="font-size:13px;color:#8b949e;margin-top:6px;"></div>
  </div>
</div>

<div class="card">
  <h2>🚀 Start Match <span style="font-size:12px;color:#8b949e;font-weight:400;">(Squad — live view below)</span></h2>
  <div class="row">
    <label>Players:</label>
    <input type="number" id="match-count" value="4" min="2" max="4">
    <button id="btn-match" onclick="doStartMatch()">Start Match</button>
    <span id="match-status" class="pill gray">idle</span>
    <span class="stat" style="margin-left:auto;">Accounts ready: <b id="acc-count">-</b></span>
  </div>
</div>

<div class="card">
  <h2>📡 Live Match</h2>
  <div style="margin-bottom:12px;">
    <span class="stat">Phase: <b id="live-phase">-</b></span>
    <span class="stat">Zone radius: <b id="live-zone">-</b></span>
    <span class="stat">Server tick: <b id="live-tick">-</b></span>
    <span class="stat">Last packet: <b id="live-pkt">-</b></span>
  </div>
  <table>
    <thead><tr>
      <th>Tag</th><th>Name</th><th>Ingame ID</th><th>Alive</th><th>Joined</th>
      <th>Position (x, y, z)</th><th>Last seen</th>
    </tr></thead>
    <tbody id="live-players">
      <tr><td colspan="7" style="text-align:center;color:#8b949e;">No active match</td></tr>
    </tbody>
  </table>
</div>

<div class="card">
  <h2>📜 Live Logs</h2>
  <pre id="logs"></pre>
</div>

<script>
async function api(path, opts) {
  const r = await fetch(path, opts);
  return await r.json();
}

async function doGen() {
  const count = parseInt(document.getElementById('gen-count').value) || 4;
  const name = document.getElementById('gen-name').value || 'vai';
  document.getElementById('btn-gen').disabled = true;
  document.getElementById('gen-error').textContent = '';
  const res = await api('/api/generate', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({count, name})
  });
  if (!res.ok) {
    alert(res.error || 'failed');
    document.getElementById('btn-gen').disabled = false;
  }
}

async function doJoinClan() {
  const clan_id = document.getElementById('clan-id').value.trim();
  if (!clan_id || !/^\\d+$/.test(clan_id)) {
    alert('Enter numeric guild id');
    return;
  }
  document.getElementById('clan-result').textContent = 'Joining, please wait...';
  const res = await api('/api/join_clan', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({clan_id})
  });
  document.getElementById('clan-result').textContent =
    res.ok ? `Done: ${res.joined}/${res.total} joined` : ('Error: ' + (res.error || 'failed'));
}

async function doStartMatch() {
  const count = parseInt(document.getElementById('match-count').value) || 4;
  const res = await api('/api/start_match', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({count})
  });
  if (!res.ok) alert(res.error || 'failed');
}

async function tick() {
  try {
    const g = await api('/api/generate_status');
    document.getElementById('gen-status').textContent = g.running ? 'running' : 'idle';
    document.getElementById('gen-progress').textContent = `${g.done}/${g.total}`;
    document.getElementById('gen-ok').textContent = g.success;
    document.getElementById('gen-fail').textContent = g.failed;
    document.getElementById('gen-error').textContent = g.last_error || '';
    document.getElementById('btn-gen').disabled = !!g.running;
  } catch(e) {}

  try {
    const m = await api('/api/match_status');
    const st = document.getElementById('match-status');
    st.textContent = m.running ? 'running' : 'idle';
    st.className = 'pill ' + (m.running ? 'yellow' : 'gray');
    document.getElementById('btn-match').disabled = !!m.running;
    document.getElementById('acc-count').textContent = m.accounts;
  } catch(e) {}

  try {
    const l = await api('/api/live');
    document.getElementById('live-phase').textContent = l.phase != null ? l.phase : '-';
    document.getElementById('live-zone').textContent =
      l.zone && l.zone.radius ? Math.round(l.zone.radius) : '-';
    document.getElementById('live-tick').textContent = l.server_tick != null ? l.server_tick : '-';
    document.getElementById('live-pkt').textContent = l.last_packet_at ?
      Math.round(Date.now()/1000 - l.last_packet_at) + 's ago' : '-';

    const ps = l.players || {};
    const tbody = document.getElementById('live-players');
    const rows = [];
    for (const [tag, p] of Object.entries(ps)) {
      const pos = p.pos ? `(${p.pos[0]}, ${p.pos[1]}, ${p.pos[2]})` : '-';
      const seen = p.last_seen ? Math.round(Date.now()/1000 - p.last_seen) + 's' : '-';
      rows.push(`<tr>
        <td><b>${tag}</b></td>
        <td>${p.name || '?'}</td>
        <td>${p.ingame_id || '-'}</td>
        <td><span class="pill ${p.alive ? 'green' : 'red'}">${p.alive ? 'alive' : 'dead'}</span></td>
        <td>${p.joined ? '<span class="pill green">yes</span>' : '<span class="pill gray">no</span>'}</td>
        <td>${pos}</td>
        <td>${seen}</td>
      </tr>`);
    }
    tbody.innerHTML = rows.join('') ||
      '<tr><td colspan="7" style="text-align:center;color:#8b949e;">No active match</td></tr>';

    const logs = document.getElementById('logs');
    logs.textContent = (l.log || []).join('\\n');
    logs.scrollTop = logs.scrollHeight;
  } catch(e) {}
}

setInterval(tick, 1500);
tick();
</script>
</body>
</html>
"""


async def index_handler(request):
    return web.Response(text=INDEX_HTML, content_type="text/html")


async def api_generate(request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    count = int(data.get("count", 4))
    name = (data.get("name") or "vai").strip() or "vai"
    if count <= 0 or count > 50:
        return web.json_response({"ok": False, "error": "Count must be 1-50"})

    if GEN_STATE["running"]:
        return web.json_response({"ok": False, "error": "Generation already running"})

    with GEN_LOCK:
        GEN_STATE.update({
            "running": True, "total": count, "done": 0,
            "success": 0, "failed": 0, "region": "IND",
            "started_at": time.time(), "last_error": None,
            "accounts": [],
        })
    asyncio.create_task(_run_generate_bg(count, name))
    return web.json_response({"ok": True})


async def _run_generate_bg(count, name):
    try:
        _live_log(f"Gen start: count={count} name={name} region=IND")
        cfg = await asyncio.to_thread(get_cfg_for_region, "IND")
        _live_log(f"Gen config OK: version={cfg.get('remote_version','?')}")
        for i in range(1, count + 1):
            try:
                acc = await asyncio.to_thread(
                    create_one_account, i, count, cfg, name)
                with GEN_LOCK:
                    GEN_STATE["done"] = i
                    if acc:
                        GEN_STATE["success"] += 1
                        GEN_STATE["accounts"].append({
                            "uid": acc["uid"],
                            "name": acc["name"],
                            "ingame_id": acc["ingame_id"],
                            "region": acc["region"],
                        })
                        append_account(acc)
                        _live_log(f"Gen [{i}/{count}] OK: {acc['name']} ({acc['ingame_id']})")
                    else:
                        GEN_STATE["failed"] += 1
                        GEN_STATE["last_error"] = f"account {i} failed after retries"
                        _live_log(f"Gen [{i}/{count}] failed")
            except Exception as e:
                with GEN_LOCK:
                    GEN_STATE["done"] = i
                    GEN_STATE["failed"] += 1
                    GEN_STATE["last_error"] = str(e)
                _live_log(f"Gen [{i}/{count}] error: {e}")
            await asyncio.sleep(0.3)
        _live_log(f"Gen complete: {GEN_STATE['success']}/{count}")
    except Exception as e:
        _live_log(f"Gen fatal error: {e}")
        with GEN_LOCK:
            GEN_STATE["last_error"] = str(e)
    finally:
        with GEN_LOCK:
            GEN_STATE["running"] = False


async def api_generate_status(request):
    with GEN_LOCK:
        return web.json_response(dict(GEN_STATE))


async def api_join_clan(request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    clan_id = str(data.get("clan_id", "")).strip()
    if not clan_id or not clan_id.isdigit():
        return web.json_response({"ok": False, "error": "Guild ID must be numeric"})

    accounts = load_accounts()
    if not accounts:
        return web.json_response({"ok": False, "error": "No accounts found — generate first"})

    tracker = load_clan_tracker()
    in_clans = tracker.get("accounts", {})
    available = [a for a in accounts if a.get("uid") not in in_clans]
    if not available:
        return web.json_response({"ok": False, "error": "All accounts already in clans"})

    _live_log(f"Joining {len(available)} account(s) to guild {clan_id}")
    ok_count = 0
    for acc in available:
        try:
            ok, msg = await join_clan_for_account(acc, clan_id)
            if ok:
                ok_count += 1
                _live_log(f"  Joined: {acc.get('name', '?')}")
            else:
                _live_log(f"  X {acc.get('name', '?')}: {msg}")
        except Exception as e:
            _live_log(f"  X {acc.get('name', '?')}: {e}")
        await asyncio.sleep(1.0)

    return web.json_response({
        "ok": True, "joined": ok_count, "total": len(available)
    })


async def api_start_match(request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    count = int(data.get("count", 4))
    if count < 2 or count > 4:
        return web.json_response({"ok": False, "error": "Players must be 2-4"})

    if MATCH_TASK["running"]:
        return web.json_response({"ok": False, "error": "Match already running"})

    accounts = load_accounts()
    if len(accounts) < count:
        return web.json_response({
            "ok": False,
            "error": f"Only {len(accounts)} accounts available, need {count}",
        })

    _live_reset()
    with MATCH_LOCK:
        MATCH_STATE["active"] = True
        MATCH_STATE["started_at"] = time.time()

    MATCH_TASK["running"] = True
    MATCH_TASK["task"] = asyncio.create_task(_run_match_bg(accounts[:count], count))
    return web.json_response({"ok": True})


async def _run_match_bg(batch, count):
    try:
        _live_log(f"Starting match with {count} players (region=IND)")
        ok = await run_one_squad(batch, region_hint="IND")
        _live_log(f"Match finished: {'OK' if ok else 'FAILED'}")
    except Exception as e:
        _live_log(f"Match error: {e}")
        traceback.print_exc()
    finally:
        MATCH_TASK["running"] = False
        with MATCH_LOCK:
            MATCH_STATE["active"] = False


async def api_match_status(request):
    return web.json_response({
        "running": MATCH_TASK["running"],
        "accounts": len(load_accounts()),
    })


async def api_live(request):
    with MATCH_LOCK:
        state = dict(MATCH_STATE)
        state["players"] = {k: dict(v) for k, v in MATCH_STATE["players"].items()}
        state["log"] = list(MATCH_STATE["log"])
        if MATCH_STATE["zone"]:
            state["zone"] = dict(MATCH_STATE["zone"])
    return web.json_response(state)


async def api_accounts(request):
    return web.json_response(load_accounts())


async def api_clans(request):
    return web.json_response(load_clan_tracker())


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════
async def _main_web():
    app = web.Application()
    app.router.add_get("/", index_handler)
    app.router.add_post("/api/generate", api_generate)
    app.router.add_get("/api/generate_status", api_generate_status)
    app.router.add_post("/api/join_clan", api_join_clan)
    app.router.add_post("/api/start_match", api_start_match)
    app.router.add_get("/api/match_status", api_match_status)
    app.router.add_get("/api/live", api_live)
    app.router.add_get("/api/accounts", api_accounts)
    app.router.add_get("/api/clans", api_clans)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 8080)))
    await site.start()

    port = int(os.environ.get("PORT", 8080))
    print("=" * 60)
    print("  ⚡ FF Bot Panel — IND region only")
    print(f"  🌐 Web UI : http://localhost:{port}")
    print("  📡 Live   : /api/live")
    print("  Press Ctrl+C to stop")
    print("=" * 60)

    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        await runner.cleanup()


def main():
    try:
        asyncio.run(_main_web())
    except KeyboardInterrupt:
        print("\n[!] Shutting down...")
        sys.exit(0)


if __name__ == "__main__":
    main()