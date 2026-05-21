#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import cloudscraper
import requests
from bs4 import BeautifulSoup
import textwrap
import os
import random
import time
import socket
import subprocess
import threading
import json

# === CONFIG DASAR ===
KASKUS_BASE = "https://m.kaskus.co.id"
REDDIT_BASE = "https://www.reddit.com"
HN_BASE = "https://hacker-news.firebaseio.com/v0"
PAGE_SIZE = 20
DELAY = 2.0
MAX_RETRY = 3

# Scraper anti-cloudflare
scraper = cloudscraper.create_scraper(
    browser={'browser': 'chrome', 'platform': 'android', 'mobile': True}
)

# === SELECTOR CSS UNTUK PARSING HTML ===
SELECTORS = {
    "kaskus_thread_list": "div.list-thread,div.thread-list > div,div.thread-item",
    "kaskus_thread_title": "a.thread-link,a.thread-title,h3 a",
    "kaskus_thread_meta": "div.thread-info,div.meta,span.meta",
    "kaskus_post_content": "div.post-content,div.post-body,article.post",
    "kaskus_post_author": "a.post-author,a.username,span.author",
    "kaskus_title": "h1.thread-title,h1.title",
    "reddit_post_list": "div.Post,div.thing",
    "reddit_post_title": "h3 a,a.title",
    "reddit_post_meta": "div._1oQyIsiPHYt6nx7VOmd1sz,div.tagline",
    "reddit_comment": "div.Comment,div.comment",
    "reddit_comment_author": "a.author,span.author",
    "reddit_comment_body": "div._1ChtLbqw4LFeZ4Iyv1hYp3,div.md"
}

CUSTOM_FORUMS = {}
CONFIG_FILE = "forum_config.json"
FAV_UA_FILE = "fav_useragents.json"

# === STATE GLOBAL ===
tor_process = None
USE_TOR = False
JADUL_MODE = False
MANUAL_UA = None
FAV_UA = []

# === USER AGENT SETUP ===
UA_FILE = "useragents.txt"
UA_URL = "https://raw.githubusercontent.com/fate0/fake-useragent/master/fake_useragent/data/browsers.json"
USER_AGENTS = []

USER_AGENTS_MODERN = [
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
]
USER_AGENTS_JADUL = [
    "Mozilla/5.0 (Linux; Android 6.0.1; SM-J510FN) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/55.0.2883.91 Mobile Safari/537.36",
]

PROXIES = {"http": "socks5://127.0.0.1:9050", "https": "socks5://127.0.0.1:9050"}

# === UTILS: COPYRIGHT ===
def show_copyright():
    print("""

© Unlimited48 2016 - 2026
Hak cipta dilindungi rantai besi & petir merah.
Nyontek? Siap-siap di-kick se-Fandom 48.
*Unlimited48 nggak main kalo soal karya.*

""")

def get_copyright_text():
    return """

© Unlimited48 2016 - 2026
Hak cipta dilindungi rantai besi & petir merah.
Nyontek? Siap-siap di-kick se-Fandom 48.
*Unlimited48 nggak main kalo soal karya.*

"""
# === UTILS: UA FAVORIT ===
def load_fav_ua():
    global FAV_UA
    if os.path.exists(FAV_UA_FILE):
        try:
            with open(FAV_UA_FILE, "r") as f:
                FAV_UA = json.load(f)
                print(f"[OK] Loaded {len(FAV_UA)} Favorite UA")
        except:
            FAV_UA = []

def save_fav_ua():
    with open(FAV_UA_FILE, "w") as f:
        json.dump(FAV_UA, f, indent=2)

def add_fav_ua(ua):
    if ua not in FAV_UA:
        FAV_UA.append(ua)
        save_fav_ua()
        print("[OK] UA ditambah ke Favorit")
    else:
        print("UA sudah ada di Favorit")

def remove_fav_ua(ua):
    global FAV_UA
    if ua in FAV_UA:
        FAV_UA.remove(ua)
        save_fav_ua()
        print("[OK] UA dihapus dari Favorit")

# === UTILS: USER AGENT DOWNLOAD & LOAD ===
def load_user_agents():
    global USER_AGENTS
    if os.path.exists(UA_FILE):
        try:
            with open(UA_FILE, "r") as f:
                USER_AGENTS = [line.strip() for line in f if line.strip()]
                print(f"[OK] Loaded {len(USER_AGENTS)} User Agents")
                return
        except:
            pass
    USER_AGENTS = USER_AGENTS_MODERN + USER_AGENTS_JADUL
    threading.Thread(target=download_user_agents, daemon=True).start()

def download_user_agents():
    global USER_AGENTS
    try:
        print("[UA] Downloading user agents...")
        r = scraper.get(UA_URL, timeout=15)
        if r.status_code == 200:
            data = r.json()
            ua_list = []
            for browser in data.get('browsers', []):
                ua_list.extend(browser.get('useragents', []))
            if ua_list:
                with open(UA_FILE, "w") as f:
                    f.write("\n".join(ua_list))
                USER_AGENTS = ua_list
                print(f"[OK] Downloaded {len(ua_list)} User Agents")
    except Exception as e:
        print(f"[UA] Download failed: {e}")

def force_redownload_ua():
    global USER_AGENTS
    if os.path.exists(UA_FILE):
        os.remove(UA_FILE)
    print("[UA] File lama dihapus, download ulang...")
    download_user_agents()

def select_manual_ua():
    global MANUAL_UA
    print("\n=== PILIH USER AGENT MANUAL ===")
    if FAV_UA:
        print("[0] Gunakan UA Favorit")
    print("[1] Random dari daftar")
    if USER_AGENTS_JADUL:
        print("[2] Mode Jadul")
    pilih = input("Pilih: ").strip()

    if pilih == "0" and FAV_UA:
        for i, ua in enumerate(FAV_UA, 1):
            print(f"[{i}] {ua}")
        idx = input("Pilih nomor UA: ").strip()
        if idx.isdigit() and 1 <= int(idx) <= len(FAV_UA):
            MANUAL_UA = FAV_UA[int(idx)-1]
            print("[OK] UA manual diset")
    elif pilih == "1":
        MANUAL_UA = get_user_agent()
        print(f"[OK] UA random diset: {MANUAL_UA[:50]}...")
    elif pilih == "2" and USER_AGENTS_JADUL:
        MANUAL_UA = random.choice(USER_AGENTS_JADUL)
        print(f"[OK] UA Jadul diset: {MANUAL_UA[:50]}...")
    else:
        MANUAL_UA = None
        print("[OK] Kembali ke UA otomatis")

def get_user_agent():
    if MANUAL_UA:
        return MANUAL_UA
    if not USER_AGENTS:
        return random.choice(USER_AGENTS_MODERN)
    if JADUL_MODE:
        return random.choice(USER_AGENTS_JADUL + USER_AGENTS[:50])
    return random.choice(USER_AGENTS)

def get_session():
    s = requests.Session()
    s.headers.update({"User-Agent": get_user_agent()})
    s.headers.update({"Accept-Language": "en-US,en;q=0.9,id;q=0.8"})
    if USE_TOR:
        s.proxies.update(PROXIES)
    return s

def safe_get(url, timeout=20):
    for attempt in range(1, MAX_RETRY + 1):
        wait = DELAY + random.uniform(0, 2) * attempt
        time.sleep(wait)
        if USE_TOR and attempt > 1:
            new_tor_identity()
        try:
            r = scraper.get(url, timeout=timeout)
            if r.status_code == 200:
                return r
            elif r.status_code in [403, 429, 503]:
                print(f"[RETRY {attempt}/{MAX_RETRY}] Block {r.status_code}")
                continue
            else:
                print(f"[ERROR] HTTP {r.status_code}")
                return None
        except Exception as e:
            print(f"[RETRY {attempt}/{MAX_RETRY}] {e}")
    return None

def clean_text(text):
    if not text:
        return ""
    text = BeautifulSoup(text, "html.parser").get_text(separator="\n")
    return "\n".join(textwrap.fill(line, 75) for line in text.splitlines() if line.strip())

def save_to_file(filename, content):
    os.makedirs("forum_saves", exist_ok=True)
    filepath = os.path.join("forum_saves", filename)
    full_content = content + "\n" + get_copyright_text()
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(full_content)
    print(f"\n[SAVED] {filepath}")

# === CONFIG SAVE/LOAD ===
def save_config():
    config = {
        "KASKUS_BASE": KASKUS_BASE,
        "REDDIT_BASE": REDDIT_BASE,
        "HN_BASE": HN_BASE,
        "MAX_RETRY": MAX_RETRY,
        "DELAY": DELAY,
        "SELECTORS": SELECTORS,
        "CUSTOM_FORUMS": CUSTOM_FORUMS,
        "JADUL_MODE": JADUL_MODE,
        "USE_TOR": USE_TOR
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    print("[OK] Config disimpan")

def load_config():
    global KASKUS_BASE, REDDIT_BASE, HN_BASE, MAX_RETRY, DELAY
    global SELECTORS, CUSTOM_FORUMS, JADUL_MODE, USE_TOR
    if not os.path.exists(CONFIG_FILE):
        return
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = json.load(f)
            KASKUS_BASE = config.get("KASKUS_BASE", KASKUS_BASE)
            REDDIT_BASE = config.get("REDDIT_BASE", REDDIT_BASE)
            HN_BASE = config.get("HN_BASE", HN_BASE)
            MAX_RETRY = config.get("MAX_RETRY", MAX_RETRY)
            DELAY = config.get("DELAY", DELAY)
            SELECTORS.update(config.get("SELECTORS", {}))
            CUSTOM_FORUMS.update(config.get("CUSTOM_FORUMS", {}))
            JADUL_MODE = config.get("JADUL_MODE", JADUL_MODE)
            USE_TOR = config.get("USE_TOR", USE_TOR)
        print(f"[OK] Config loaded dari {CONFIG_FILE}")
    except Exception as e:
        print(f"[ERROR] Gagal load config: {e}")

# === TOR CONTROL ===
def check_tor():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        s.connect(("127.0.0.1", 9050))
        s.close()
        test = requests.get("https://check.torproject.org/api/ip", proxies=PROXIES, timeout=5)
        return test.status_code == 200 and test.json().get("IsTor")
    except:
        return False

def start_tor():
    global tor_process
    if check_tor():
        print("Tor udah jalan.")
        return True
    print("Nyalain Tor... tunggu 5 detik")
    try:
        tor_process = subprocess.Popen(["tor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(5):
            time.sleep(1)
            if check_tor():
                print("[OK] Tor berhasil nyala.")
                return True
        stop_tor()
        return False
    except Exception as e:
        print(f"Error start Tor: {e}")
        return False

def stop_tor():
    global tor_process
    if tor_process:
        tor_process.terminate()
        tor_process = None
        print("Tor dimatikan.")

def new_tor_identity():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect(("127.0.0.1", 9051))
        s.send(b"AUTHENTICATE\nSIGNAL NEWNYM\n")
        s.close()
        time.sleep(5)
        print("[TOR] Ganti IP baru")
        return True
    except Exception as e:
        print(f"[TOR] Gagal ganti IP: {e}")
        return False

def auto_setup_tor():
    if check_tor():
        return True
    if subprocess.call(["which", "tor"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        return start_tor()
    print("Tor belum ke-install. Mau auto install? [y/N]")
    if input().lower()!= 'y':
        return False
    subprocess.call(["pkg", "update", "-y"])
    subprocess.call(["pkg", "install", "tor", "-y"])
    time.sleep(2)
    return start_tor()
# === KASKUS HANDLER ===
def kaskus_get(page, query=None):
    base = KASKUS_BASE
    if "m.kaskus.co.id" not in base:
        base = base.replace("www.", "m.").replace("://kaskus.co.id", "://m.kaskus.co.id")

    if query:
        url = f"{base}/search?q={query.replace(' ', '+')}&page={page}"
    else:
        url = f"{base}/f?page={page}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
        "Referer": "https://m.kaskus.co.id/"
    }

    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code!= 200:
            print(f"Error Kaskus: HTTP {r.status_code}")
            return []
        if not r.text.strip().startswith('<'):
            print("Error Kaskus: Response aneh, kemungkinan ke-block")
            return []

        soup = BeautifulSoup(r.text, "html.parser")
        threads = soup.select(SELECTORS["kaskus_thread_list"])
        return threads

    except Exception as e:
        print(f"Error Kaskus: {e}")
        return []

def kaskus_browse(get_func, *args):
    page = 1
    while True:
        threads = get_func(page, *args)
        if not threads:
            print("Gak ada hasil. Coba ganti UA di menu atau pakai Mode Jadul.")
            return None

        print(f"\n--- Page {page} ---")
        for i, t in enumerate(threads[:20], 1):
            title = t.select_one(SELECTORS["kaskus_thread_title"])
            meta = t.select_one(SELECTORS["kaskus_thread_meta"])
            if title:
                print(f"[{i}] {title.get_text(strip=True)}\n {meta.get_text(strip=True) if meta else ''}\n")

        pilih = input("\nPilih nomor | [N]ext | [P]rev | [Enter] kembali: ").lower()
        if pilih == 'n':
            page += 1
        elif pilih == 'p' and page > 1:
            page -= 1
        elif pilih.isdigit() and 1 <= int(pilih) <= len(threads):
            link = threads[int(pilih)-1].select_one(SELECTORS["kaskus_thread_title"])
            if not link:
                continue
            href = link.get("href", "")
            if href.startswith("/"):
                href = KASKUS_BASE + href
            elif href.startswith("http"):
                pass
            else:
                continue
            return href
        else:
            return None

def kaskus_read_thread(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9,id;q=0.8",
        "Referer": "https://m.kaskus.co.id/"
    }
    try:
        r = requests.get(url, headers=headers, timeout=20)
        if not r or r.status_code!= 200:
            print(f"Gagal buka thread. HTTP {r.status_code if r else 'None'}")
            return
    except Exception as e:
        print(f"Error buka thread: {e}")
        return

    soup = BeautifulSoup(r.text, "html.parser")

    title = soup.select_one(SELECTORS["kaskus_title"])
    posts = soup.select(SELECTORS["kaskus_post_content"])
    authors = soup.select(SELECTORS["kaskus_post_author"])

    if not title:
        print("Gagal baca judul. Coba ganti UA atau aktifin Mode Jadul.")
        return

    print(f"\n=== {title.get_text(strip=True)} ===\n")
    output = f"=== {title.get_text(strip=True)} ===\nURL: {url}\n\n"

    for i, p in enumerate(posts[:20], 1):
        author = authors[i-1].get_text(strip=True) if i-1 < len(authors) else "Unknown"
        text = clean_text(p.get_text())
        if not text.strip():
            continue
        print(f"[Post {i}] by {author}\n{text}\n{'-'*40}\n")
        output += f"[Post {i}] by {author}\n{text}\n{'-'*40}\n"

    pilih = input("\n[Enter] kembali | [S] save | [U] ganti UA: ").lower()
    if pilih == 's':
        safe_title = "".join(c for c in title.get_text(strip=True) if c.isalnum() or c in " _-")[:50]
        save_to_file(f"kaskus_{safe_title}.txt", output)
    elif pilih == 'u':
        select_manual_ua()
        kaskus_read_thread(url)
# === REDDIT HANDLER ===
def reddit_get_posts(subreddit="all", sort="hot", after=None):
    url = f"{REDDIT_BASE}/r/{subreddit}/{sort}.json?limit=20"
    if after: url += f"&after={after}"
    r = safe_get(url)
    if not r or not r.text.strip().startswith('{'):
        print("Error Reddit: Bukan JSON, mungkin ke-block")
        return [], None
    try:
        data = r.json()["data"]
        return data["children"], data["after"]
    except:
        return [], None

def reddit_browse(subreddit="all"):
    after, page = None, 1
    while True:
        posts, after = reddit_get_posts(subreddit, "hot", after)
        if not posts:
            print("Gak ada hasil.")
            return None
        print(f"\n--- Page {page} ---")
        for i, p in enumerate(posts, 1):
            post = p["data"]
            print(f"[{i}] {post['title']}\n r/{post['subreddit']} | {post['score']} upvotes\n")

        pilih = input("\nPilih nomor | [N]ext | [Enter] kembali: ").lower()
        if pilih == 'n' and after:
            page += 1
        elif pilih.isdigit() and 1 <= int(pilih) <= len(posts):
            return posts[int(pilih)-1]["data"]["permalink"]
        else:
            return None

def reddit_read_post(permalink):
    r = safe_get(f"{REDDIT_BASE}{permalink}.json")
    if not r or not r.text.strip().startswith('{'):
        print("Error Reddit: Gagal load JSON")
        return
    try:
        data = r.json()
        post = data[0]["data"]["children"][0]["data"]
        comments = data[1]["data"]["children"]
        output = f"=== r/{post['subreddit']} ===\n{post['title']}\n"
        output += f"u/{post['author']} | {post['score']} upvotes\n{clean_text(post.get('selftext', ''))}\n\n"
        print(f"\n{output}")
        for i, c in enumerate(comments[:15], 1):
            if c["kind"] == "t1" and c["data"].get("body") not in [None, "[deleted]"]:
                text = clean_text(c["data"]["body"])
                print(f"[{i}] u/{c['data']['author']}\n{text}\n{'-'*40}\n")
                output += f"[{i}] u/{c['data']['author']}\n{text}\n{'-'*40}\n"

        pilih = input("\n[Enter] kembali | [S] save | [U] ganti UA: ").lower()
        if pilih == 's':
            save_to_file(f"reddit_{post['title'][:50]}.txt", output)
        elif pilih == 'u':
            select_manual_ua()
            reddit_read_post(permalink)
    except Exception as e:
        print(f"Error parse Reddit: {e}")

# === HACKER NEWS HANDLER ===
def hn_get_stories(page=1):
    r = safe_get(f"{HN_BASE}/topstories.json")
    if not r or not r.text.strip().startswith('['):
        print("Error HN: Bukan JSON")
        return []
    ids = r.json()[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    stories = []
    for sid in ids:
        story = safe_get(f"{HN_BASE}/item/{sid}.json")
        if story and story.json().get("type") == "story":
            stories.append(story.json())
    return stories

def hn_browse(get_func):
    page = 1
    while True:
        stories = get_func(page)
        if not stories:
            print("Gak ada hasil.")
            return None
        print(f"\n--- Page {page} ---")
        for i, s in enumerate(stories, 1):
            print(f"[{i}] {s.get('title')}\n {s.get('score',0)} points | {s.get('descendants',0)} comments\n")
        pilih = input("\nPilih nomor | [N]ext | [Enter] kembali: ").lower()
        if pilih == 'n':
            page += 1
        elif pilih.isdigit() and 1 <= int(pilih) <= len(stories):
            return stories[int(pilih)-1]
        else:
            return None

def hn_read_story(story):
    output = f"=== Hacker News ===\n{story['title']}\n{story.get('score',0)} points by {story.get('by','unknown')}\n"
    print(f"\n{output}")
    if story.get("text"):
        text = clean_text(story["text"])
        print(text)
        output += text + "\n"

    pilih = input("\n[Enter] kembali | [S] save | [U] ganti UA: ").lower()
    if pilih == 's':
        safe_title = "".join(c for c in story['title'] if c.isalnum() or c in " _-")[:50]
        save_to_file(f"hn_{safe_title}.txt", output)
    elif pilih == 'u':
        select_manual_ua()
        hn_read_story(story)
# === SETTINGS MENU ===
def selector_menu():
    while True:
        print("\n=== EDIT SELECTOR ===")
        cats = {"KASKUS": [k for k in SELECTORS if k.startswith("kaskus")],
                "REDDIT": [k for k in SELECTORS if k.startswith("reddit")]}
        for cat, keys in cats.items():
            print(f"\n--- {cat} ---")
            for i, key in enumerate(keys, 1):
                print(f"[{i}] {key}: {SELECTORS[key]}")
        pilih = input("\nPilih format: kaskus1, reddit2, atau 0 kembali: ").strip().lower()
        if pilih == "0":
            break
        try:
            cat, idx = pilih.split()
            key = cats[cat.upper()][int(idx)-1]
            new_sel = input(f"Selector baru untuk {key}: ").strip()
            if new_sel:
                SELECTORS[key] = new_sel
                print(f"[OK] {key} diupdate")
        except:
            print("Format salah")

def settings_menu():
    global KASKUS_BASE, REDDIT_BASE, HN_BASE, MAX_RETRY, DELAY
    while True:
        print("\n=== SETTINGS ===")
        print(f"[1] Kaskus URL: {KASKUS_BASE}")
        print(f"[2] Reddit URL: {REDDIT_BASE}")
        print(f"[3] HN URL: {HN_BASE}")
        print(f"[4] Max Retry: {MAX_RETRY}")
        print(f"[5] Delay: {DELAY}s")
        print("[6] Edit CSS Selector")
        print("[7] Reset Default")
        print("[8] Save & Keluar")
        print("[9] Force Re-download User Agents")
        print("[0] Keluar tanpa Save")

        pilih = input("Pilih: ").strip()
        if pilih == "1":
            url = input("URL Kaskus baru: ").strip()
            if url.startswith("http"): KASKUS_BASE = url.rstrip("/")
        elif pilih == "2":
            url = input("URL Reddit baru: ").strip()
            if url.startswith("http"): REDDIT_BASE = url.rstrip("/")
        elif pilih == "3":
            url = input("URL HN baru: ").strip()
            if url.startswith("http"): HN_BASE = url.rstrip("/")
        elif pilih == "4":
            try:
                v = int(input("Max retry [1-10]: "))
                if 1 <= v <= 10: MAX_RETRY = v
            except: pass
        elif pilih == "5":
            try:
                v = float(input("Delay [1.0-10.0]: "))
                if 1.0 <= v <= 10.0: DELAY = v
            except: pass
        elif pilih == "6":
            selector_menu()
        elif pilih == "7":
            KASKUS_BASE = "https://m.kaskus.co.id"
            REDDIT_BASE = "https://www.reddit.com"
            HN_BASE = "https://hacker-news.firebaseio.com/v0"
            MAX_RETRY, DELAY = 3, 2.0
            print("Reset default")
        elif pilih == "8":
            save_config()
            break
        elif pilih == "9":
            force_redownload_ua()
        elif pilih == "0":
            break

def show_help():
    print("""
=== HELP ===
1-2 : Kaskus Hot / Cari
3-4 : Reddit Hot / Cari Subreddit
5 : Hacker News Hot
6 : Custom Forums
9 : Toggle Tor
10 : Buka URL Langsung
11 : Toggle Mode Jadul
12 : Settings
0 : Keluar
""")
    show_copyright()

def main_menu():
    print("\n=== Forum Reader Termux ===")
    ua_status = "Manual" if MANUAL_UA else "Auto"
    print(f"[Tor: {'ON' if USE_TOR else 'OFF'}] [Mode: {'JADUL' if JADUL_MODE else 'MODERN'}] [UA: {ua_status}] [Retry: {MAX_RETRY}]")
    print("[1] Kaskus Hot Threads")
    print("[2] Kaskus Cari Thread")
    print("[3] Reddit Hot Posts")
    print("[4] Reddit Cari Subreddit")
    print("[5] Hacker News Hot")
    print("[6] Custom Forums")
    print("[9] Toggle Tor Proxy")
    print("[10] Buka URL Langsung")
    print("[11] Toggle Mode Jadul")
    print("[12] Settings")
    print("[h] Help")
    print("[0] Keluar")

    show_copyright()

    return input("Pilih: ").strip().lower()

# === MAIN LOOP ===
if __name__ == "__main__":
    load_config()
    load_user_agents()
    load_fav_ua()
    try:
        while True:
            choice = main_menu()
            if choice == "1":
                link = kaskus_browse(lambda p, q=None: kaskus_get(p, q))
                if link: kaskus_read_thread(link)
            elif choice == "2":
                keyword = input("Keyword Kaskus: ")
                if keyword:
                    link = kaskus_browse(kaskus_get, keyword)
                    if link: kaskus_read_thread(link)
            elif choice == "3":
                sub = input("Subreddit [all]: ") or "all"
                link = reddit_browse(sub)
                if link: reddit_read_post(link)
            elif choice == "4":
                sub = input("Masukkan nama subreddit: ").strip()
                if sub:
                    link = reddit_browse(sub)
                    if link: reddit_read_post(link)
            elif choice == "5":
                story = hn_browse(hn_get_stories)
                if story: hn_read_story(story)
            elif choice == "6":
                print("Custom Forums belum diimplementasi")
            elif choice == "9":
                if USE_TOR:
                    USE_TOR = False
                    stop_tor()
                else:
                    USE_TOR = auto_setup_tor()
            elif choice == "10":
                url = input("Paste URL: ")
                if "kaskus.co.id" in url: kaskus_read_thread(url)
                elif "reddit.com" in url: reddit_read_post(url.split("reddit.com")[1].split("?")[0])
            elif choice == "11":
                JADUL_MODE = not JADUL_MODE
                print(f"Mode: {'JADUL' if JADUL_MODE else 'MODERN'}")
            elif choice == "12":
                settings_menu()
            elif choice == "h":
                show_help()
            elif choice == "0":
                stop_tor()
                print("Keluar.")
                break
    except KeyboardInterrupt:
        stop_tor()
        print("\nKeluar.")
