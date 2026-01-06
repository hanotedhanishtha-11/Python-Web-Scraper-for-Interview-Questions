import pandas as pd
from bs4 import BeautifulSoup
import requests, re, os, time

# ---------------- CONFIGURATION ----------------
INPUT_FILENAME = r"D:\python_vs\domain_list.csv"
OUTPUT_FILENAME_JSON = os.path.join(os.environ.get('TEMP', 'C:\\Temp'), "scraped_interview_questions_gfg.json")
# ------------------------------------------------

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36"
}

def search_gfg_links(job_role):
    """Search GeeksforGeeks directly for the job role interview questions"""
    search_url = f"https://www.geeksforgeeks.org/search/{job_role.replace(' ', '%20')}%20interview%20questions"
    print(f"  Searching GFG for: {job_role}")
    links = []

    try:
        r = requests.get(search_url, headers=HEADERS, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")

        for a in soup.select("a"):
            href = a.get("href", "")
            if "geeksforgeeks.org" in href and "interview" in href:
                links.append(href)
        # Get unique top links
        return list(dict.fromkeys(links))[:3]
    except Exception as e:
        print(f"  [ERROR] Could not fetch GFG URLs for '{job_role}': {e}")
        return []


def extract_questions_from_gfg(url):
    """Extract possible interview questions from a GFG page"""
    questions = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")

        # Extract text blocks
        for tag in soup.find_all(["li", "p", "strong"]):
            text = tag.get_text(" ", strip=True)
            if text.endswith("?") and 10 < len(text) < 200:
                clean_text = re.sub(r"\s+", " ", text).strip()
                questions.append(clean_text)

        return list(set(questions))
    except Exception as e:
        print(f"  [ERROR] Could not extract questions from {url}: {e}")
        return []


def run_scraper_pipeline():
    if not os.path.exists(INPUT_FILENAME):
        print(f"Error: File '{INPUT_FILENAME}' not found.")
        return

    df = pd.read_csv(INPUT_FILENAME)
    if 'domains' not in df.columns:
        print("Error: CSV must contain a 'domains' column.")
        return

    domains = df['domains'].dropna().tolist()
    all_data = []

    print(f"Starting GFG scraper for {len(domains)} job roles...\n")

    for i, job_role in enumerate(domains, start=1):
        print(f"[{i}/{len(domains)}] Processing: {job_role}")
        urls = search_gfg_links(job_role)
        if not urls:
            all_data.append({'Job Role': job_role, 'Question': 'N/A', 'Source URL': 'No URL Found'})
            continue

        unique_questions = set()
        for url in urls:
            qns = extract_questions_from_gfg(url)
            unique_questions.update(qns)
            time.sleep(1)  # be gentle with server

        if unique_questions:
            for q in unique_questions:
                all_data.append({'Job Role': job_role, 'Question': q, 'Source URL': ', '.join(urls)})
            print(f"   Extracted {len(unique_questions)} question(s).")
        else:
            print(f"  No questions extracted for {job_role}.")
            all_data.append({'Job Role': job_role, 'Question': 'N/A', 'Source URL': ', '.join(urls)})

    if all_data:
        result_df = pd.DataFrame(all_data)
        os.makedirs(os.path.dirname(OUTPUT_FILENAME_JSON), exist_ok=True)
        result_df.to_json(OUTPUT_FILENAME_JSON, orient='records', indent=4)
        print(f"\n Scraping complete. Saved to: {OUTPUT_FILENAME_JSON}")
        print(result_df.head(10).to_markdown(index=False))
    else:
        print("No data scraped.")

if __name__ == "__main__":
    run_scraper_pipeline()
