import json
import time
import threading
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# === CONFIG ===
TERM = "202601"  # Spring 2026
SESSION_ID = "rcr1p1760570384894"  # replace if changed
PAGE_MAX = 100
DELAY = .2

# === Selenium Setup ===
chrome_options = Options()
chrome_options.add_argument("--start-maximized")
driver = webdriver.Chrome(options=chrome_options)

print("👉 Log in and perform your search manually in Chrome.")
driver.get("https://regssb.sis.clemson.edu/StudentRegistrationSsb/ssb/term/termSelection?mode=search")
input("Press ENTER here once results are visible...")

# === Build URL Pattern ===
BASE_URL = (
    "https://regssb.sis.clemson.edu/StudentRegistrationSsb/ssb/searchResults/searchResults"
    f"?txt_term={TERM}&startDatepicker=&endDatepicker=&uniqueSessionId={SESSION_ID}"
    f"&pageOffset={{offset}}&pageMaxSize={PAGE_MAX}&sortColumn=subjectDescription&sortDirection=asc"
)

# === Globals ===
all_classes = []
offset = 0
stop_flag = False

# === Stop Listener (press 'q' + ENTER to quit) ===
def stop_listener():
    global stop_flag
    print("\n💡 Press 'q' then ENTER at any time to stop and save.")
    while True:
        cmd = input()
        if cmd.lower() == "q":
            stop_flag = True
            print("🛑 Stopping after current page...")
            break

threading.Thread(target=stop_listener, daemon=True).start()

# === Main Scraper Loop ===
while not stop_flag:
    url = BASE_URL.format(offset=offset)
    print(f"📄 Fetching offset {offset} ...")
    driver.get(url)
    time.sleep(DELAY)

    page_source = driver.page_source

    # Extract raw JSON inside <pre> ... </pre>
    match = re.search(r"<pre.*?>([\s\S]*?)</pre>", page_source)
    if not match:
        print("⚠️ No JSON found on this page. Stopping.")
        break

    json_text = match.group(1).strip()

    try:
        data = json.loads(json_text)
    except json.JSONDecodeError:
        print("❌ JSON parse error — stopping.")
        break

    # Stop when there’s no data
    if not data.get("data"):
        print("✅ No more data — stopping.")
        break

    all_classes.extend(data["data"])
    print(f"✅ Added {len(data['data'])} classes (Total so far: {len(all_classes)})")

    # Autosave every 5 pages
    if offset % (PAGE_MAX * 5) == 0 and offset != 0:
        with open("clemson_classes_partial.json", "w", encoding="utf-8") as f:
            json.dump(all_classes, f, indent=2, ensure_ascii=False)
        print("💾 Autosaved progress.")

    offset += PAGE_MAX
    time.sleep(DELAY)

# === Final Save ===
with open("clemson_classes.json", "w", encoding="utf-8") as f:
    json.dump(all_classes, f, indent=2, ensure_ascii=False)

print(f"\n💾 Saved {len(all_classes)} total classes to clemson_classes.json")
driver.quit()
