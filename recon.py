import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import sys
import threading
import queue
import time
import os
import re
import hashlib
import atexit
from colorama import init, Fore, Style
from urllib.parse import urlparse
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
init()

# --- SYSTEM CONFIG ---
TIMEOUT = 10  # Disesuaikan karena sekarang menggunakan Retry
DEBUG_MODE = False

GREEN, RED, YELLOW, CYAN, BLUE, MAGENTA, WHITE, RESET = (
    Fore.GREEN, Fore.RED, Fore.YELLOW, Fore.CYAN,
    Fore.BLUE, Fore.MAGENTA, Fore.WHITE, Style.RESET_ALL
)

BANNER = f"""{CYAN}
    FINGERPRINT SCANNER PRO - RED TEAM EDITION
    {WHITE}Enterprise Grade | Retry Logic | Passive-First Probing{RESET}
"""

CMS_MENU = [
    ("00", "ALL DETECTORS (Default)"),
    ("01", "WORDPRESS"),
    ("02", "LARAVEL"),
    ("03", "JOOMLA"),
    ("04", "NEXTJS"),
    ("05", "REACT"),
    ("06", "MAGENTO"),
    ("07", "DRUPAL"),
    ("08", "PRESTASHOP"),
    ("09", "MOODLE"),
    ("10", "OPENCMS"),
    ("11", "NODEJS / EXPRESS / NUXT"),
    ("12", "COLDFUSION"),
    ("13", "TOMCAT"),
    ("14", "ZIMBRA"),
    ("15", "ENV FILES (.env)"),
]

ALL_CMS_KEYS = [
    "NEXTJS", "REACT", "WORDPRESS", "LARAVEL", "JOOMLA", "MOODLE", "PRESTASHOP", "SLIMS",
    "CRAFTCMS", "DRUPAL", "GETSIMPLE", "GILACMS", "IMPRESSCMS", "JENKINS", "JIRA", "JOLOKIA",
    "MAGENTO", "OPENCMS", "OPENJOURNALSYSTEMS", "PBOOTCMS", "PLONE", "ROUNDCUBE", "SEKOLAHKU",
    "SITECORE", "STRAPI", "SUBRION", "XWIKI", "ZIMBRA", "WONDERCMS", "COLDFUSION",
    "MAGNUSBILLING", "SPIP", "NODEJS", "LIVEWIRE", "TOMCAT", "FREEPBX", "F5BIGIP", "ENV"
]

FILE_MAP = {k: f"{k.lower()}.txt" for k in ALL_CMS_KEYS}

# ─────────────────────────────────────────────
# Thread-Safe I/O & Memory Optimization
# ─────────────────────────────────────────────
_seen_urls: set[tuple[str, str]] = set()  
_seen_lock = threading.Lock()
_file_locks: dict[str, threading.Lock] = {filename: threading.Lock() for filename in FILE_MAP.values()}
_write_queue: queue.Queue = queue.Queue()
print_lock = threading.Lock()

detected_cms_counts: dict[str, int] = {key: 0 for key in ALL_CMS_KEYS}
_count_lock = threading.Lock()

def get_url_hash(url: str) -> str:
    # PATCH 2: Full MD5 (128-bit) untuk mencegah collision sama sekali
    return hashlib.md5(url.encode('utf-8')).hexdigest()

def _preload_seen() -> None:
    with _seen_lock:
        for cms_key, filename in FILE_MAP.items():
            if os.path.exists(filename):
                with open(filename, "r", encoding="utf-8", errors="ignore") as fh:
                    for line in fh:
                        url = line.strip()
                        if url:
                            _seen_urls.add((cms_key, get_url_hash(url)))

def save_to_file(cms_key: str, url: str) -> bool:
    url_hash = get_url_hash(url)
    key = (cms_key, url_hash)
    
    with _seen_lock:
        if key in _seen_urls: 
            return False
        _seen_urls.add(key)
        
    filename = FILE_MAP.get(cms_key, f"{cms_key.lower()}.txt")
    _write_queue.put((filename, url))
    return True

def _disk_writer() -> None:
    while True:
        item = _write_queue.get()
        if item is None:
            _write_queue.task_done()
            break
        filename, url = item
        with _file_locks[filename]:
            with open(filename, "a", encoding="utf-8") as fh:
                fh.write(url + "\n")
        _write_queue.task_done()

def _flush_writer() -> None:
    _write_queue.put(None)
    _write_queue.join()

# ─────────────────────────────────────────────
# Hardened Regex Patterns (No False Positives)
# ─────────────────────────────────────────────
# PATCH 4 & 5: Dihilangkan vite/client, ditambahkan csrf-token HTML scan
REACT_REGEX       = re.compile(r'__REACT_DEVTOOLS_GLOBAL_HOOK__|window\.__remixContext|data-reactroot|react\.(development|production)\.js', re.I)
NEXT_HTML_HINTS   = re.compile(r'__NEXT_DATA__|/_next/static/|next-head-count|<script id="__NEXT_DATA__"', re.I)
WORDPRESS_REGEX   = re.compile(r'/wp-content/|/wp-includes/|<meta name="generator" content="WordPress', re.I)
JOOMLA_REGEX      = re.compile(r'<meta name="generator" content="Joomla!|/components/com_', re.I)
DRUPAL_REGEX      = re.compile(r'<meta name="Generator" content="Drupal|Drupal\.settings', re.I)
MOODLE_REGEX      = re.compile(r'MoodleSession|<body[^>]*id="page-moodle-', re.I)
PRESTASHOP_REGEX  = re.compile(r'var prestashop =|<meta name="generator" content="PrestaShop', re.I)
LIVEWIRE_REGEX    = re.compile(r'wire:model|wire:click|window\.Livewire', re.I)
ENV_REGEX         = re.compile(r'APP_KEY=|DB_PASSWORD=|DB_HOST=|DB_USERNAME=|SECRET_KEY=', re.I)
ENV_PATHS         = [".env", ".env.local", ".env.production", ".env.backup", ".env.bak"]

COLDFUSION_HASHES = {
    "da07693b70ddbac5bc0d8bf98d4a3539": "ColdFusion 8",
    "c0757351b00f7ecf35a035c976068d12": "ColdFusion 9",
    "a4c81b7a6289b2fc9b36848fa0cae83c": "ColdFusion 10",
    "7f024de9f480481ca03049e0d66679d6": "ColdFusion 11",
    "f1281b6866aef66e35dc36fe4f0bf990": "ColdFusion 2016",
    "a88530d7f1980412dac076de732a4e86": "ColdFusion 2021",
    "92ef6ee3c4d1700e3cca797b19d3e7ba": "ColdFusion 2018",
    "cb594e69af5ba15bca453f76aca53615": "ColdFusion MX 7",
}

def detect_coldfusion(url: str, session: requests.Session) -> str | None:
    paths = ["/CFIDE/administrator/images/mx_login.gif", "/CFIDE/administrator/images/background.jpg"]
    for path in paths:
        try:
            r = session.get(url.rstrip("/") + path, timeout=5, allow_redirects=False)
            if r.status_code == 200:
                digest = hashlib.md5(r.content).hexdigest()
                if digest in COLDFUSION_HASHES:
                    return COLDFUSION_HASHES[digest]
        except Exception:
            continue
    return None

def detect_env(base_url: str, session: requests.Session) -> str | None:
    for path in ENV_PATHS:
        try:
            url = f"{base_url.rstrip('/')}/{path}"
            r = session.get(url, timeout=TIMEOUT, allow_redirects=False)
            if r.status_code == 200 and 10 < len(r.text) < 100_000 and ENV_REGEX.search(r.text):
                return url
        except Exception:
            continue
    return None

# ─────────────────────────────────────────────
# Core Scanner Logic
# ─────────────────────────────────────────────
def scan_url(url: str, target_list: list[str], session: requests.Session) -> None:
    try:
        norm_url = url.strip()
        if not norm_url.startswith(("http://", "https://")):
            norm_url = "http://" + norm_url
        
        try:
            response = session.get(norm_url, timeout=TIMEOUT, allow_redirects=True)
            parsed = urlparse(response.url)
            clean_url = f"{parsed.scheme}://{parsed.netloc}"
        except Exception as e:
            if DEBUG_MODE:
                with print_lock: print(f"{YELLOW}[DEBUG] {norm_url} - {type(e).__name__}{RESET}")
            else:
                with print_lock: print(f"{RED}[NO/TIMEOUT] {norm_url}{RESET}")
            return

        content = response.text
        
        server_header = response.headers.get("Server", "").lower()
        xpb_header = response.headers.get("X-Powered-By", "").lower()
        jenkins_header = response.headers.get("X-Jenkins")
        nextjs_header = response.headers.get("X-Nextjs")
        craft_header = response.headers.get("X-Powered-By", "").lower() == "craft cms"
        cookie_header = response.headers.get("Set-Cookie", "").lower()
        
        def should_check(key: str) -> bool:
            return "ALL" in target_list or key in target_list

        found_stacks = []

        if should_check("DRUPAL") and DRUPAL_REGEX.search(content): found_stacks.append("DRUPAL")
        if should_check("CRAFTCMS") and (craft_header or "craft_csrf_token" in content): found_stacks.append("CRAFTCMS")
        if should_check("JENKINS") and jenkins_header: found_stacks.append("JENKINS")
        if should_check("WORDPRESS") and WORDPRESS_REGEX.search(content): found_stacks.append("WORDPRESS")
        # PATCH 5: Laravel DOM & Header validation
        if should_check("LARAVEL") and ("laravel_session" in cookie_header or "xsrf-token" in cookie_header or 'name="csrf-token"' in content.lower()): found_stacks.append("LARAVEL")
        if should_check("LIVEWIRE") and LIVEWIRE_REGEX.search(content): found_stacks.append("LIVEWIRE")
        if should_check("JOOMLA") and JOOMLA_REGEX.search(content): found_stacks.append("JOOMLA")
        if should_check("MOODLE") and MOODLE_REGEX.search(content): found_stacks.append("MOODLE")
        if should_check("PRESTASHOP") and PRESTASHOP_REGEX.search(content): found_stacks.append("PRESTASHOP")
        if should_check("NEXTJS") and (nextjs_header or NEXT_HTML_HINTS.search(content)): found_stacks.append("NEXTJS")
        if should_check("REACT") and REACT_REGEX.search(content): found_stacks.append("REACT")
        if should_check("TOMCAT") and ("apache tomcat" in content.lower() or "tomcat" in server_header): found_stacks.append("TOMCAT")
        
        if should_check("NODEJS"):
            if any(fw in xpb_header for fw in ["express", "node.js", "koa", "sails", "nuxt"]) or \
               "nodejs" in server_header or \
               "__nuxt" in content.lower():
                found_stacks.append("NODEJS")

        # PATCH 3: Passive-First Probe untuk ColdFusion
        if should_check("COLDFUSION"):
            is_cf_likely = "cfid=" in cookie_header or "cftoken=" in cookie_header or "coldfusion" in server_header
            if is_cf_likely:
                cf_version = detect_coldfusion(clean_url, session)
                if cf_version:
                    found_stacks.append("COLDFUSION")
            
        if should_check("ENV"):
            full_env_url = detect_env(clean_url, session)
            if full_env_url:
                found_stacks.append("ENV")
                # PATCH 1: Counter hanya naik jika return boolean dari save_to_file adalah True (Unik Baru)
                if save_to_file("ENV", full_env_url):
                    with _count_lock:
                        detected_cms_counts["ENV"] += 1

        # ── Output & Accounting ──
        if found_stacks:
            for stack in found_stacks:
                if stack != "ENV": 
                    if save_to_file(stack, clean_url):
                        with _count_lock:
                            detected_cms_counts[stack] += 1
            
            stacks_str = ", ".join(found_stacks)
            with print_lock:
                print(f"{GREEN}[+] [{stacks_str}] {clean_url}{RESET}")
        else:
            with print_lock:
                print(f"{RED}[NO MATCH] {clean_url}{RESET}")

    except Exception as e:
        if DEBUG_MODE:
            with print_lock: print(f"{RED}[CRITICAL ERROR] {url} - {str(e)}{RESET}")
        pass

# ─────────────────────────────────────────────
# Worker (Retry Logic & Session Mounts)
# ─────────────────────────────────────────────
def worker(url_queue: queue.Queue, target_list: list[str]) -> None:
    session = requests.Session()
    
    # PATCH 6: Robust Retry Logic untuk Network Fluctuation
    retries = Retry(
        total=3, 
        backoff_factor=0.3, 
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retries, pool_connections=1, pool_maxsize=1)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    session.verify = False
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    
    while True:
        try:
            url = url_queue.get_nowait()
            scan_url(url, target_list, session)
            url_queue.task_done()
        except queue.Empty:
            break
            
    session.close()

# ─────────────────────────────────────────────
# Menu & Main Execution
# ─────────────────────────────────────────────
def get_target_cms_from_menu() -> list[str]:
    print(f"{YELLOW}Select CMS to Scan:{RESET}")
    for id_val, name in CMS_MENU: print(f"[{id_val}] {name}")
    print("-" * 30)
    choice = input(f"{CYAN}Choose (e.g. 00 or 01,02): {RESET}").strip()
    if not choice or choice in ("00", "0"): return ["ALL"]

    menu_map = {id_val: name for id_val, name in CMS_MENU}
    selected: list[str] = []
    for c in [x.strip() for x in choice.split(",")]:
        if len(c) == 1 and c.isdigit(): c = "0" + c
        if c in menu_map:
            name = menu_map[c]
            if name == "ALL DETECTORS (Default)": return ["ALL"]
            if name == "ENV FILES (.env)": selected.append("ENV")
            elif "NODEJS" in name: selected.append("NODEJS")
            else: selected.append(name)
    return selected if selected else ["ALL"]

def main() -> None:
    print(BANNER)
    list_file = input("Give me list: ").strip()
    if not os.path.exists(list_file):
        print(f"{RED}File not found!{RESET}")
        return

    targets = get_target_cms_from_menu()
    num_threads = int(input("Give me threads: ").strip() or 50)

    _preload_seen()

    writer_thread = threading.Thread(target=_disk_writer, daemon=True)
    writer_thread.start()
    atexit.register(_flush_writer)

    with open(list_file, "r", encoding="utf-8", errors="ignore") as fh:
        urls = list(set([line.strip() for line in fh if line.strip()]))

    url_queue: queue.Queue = queue.Queue()
    for u in urls: url_queue.put(u)

    print(f"\n{CYAN}[*] Starting scan on {len(urls)} Unique URLs with {num_threads} threads...{RESET}\n")

    threads = []
    for _ in range(num_threads):
        t = threading.Thread(target=worker, args=(url_queue, targets))
        t.daemon = True
        t.start()
        threads.append(t)

    for t in threads: t.join()
    _write_queue.join()

    print(f"\n{CYAN}[*] Scan Summary (NEW TARGETS ADDED):{RESET}")
    found_any = False
    for cms, count in detected_cms_counts.items():
        if count > 0: 
            print(f"{GREEN}[+] {cms}: {count} New Target(s){RESET}")
            found_any = True
            
    if not found_any:
        print(f"{RED}No new targets added.{RESET}")

if __name__ == "__main__":
    main()
