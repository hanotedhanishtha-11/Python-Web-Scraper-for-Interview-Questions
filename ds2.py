import pandas as pd
from bs4 import BeautifulSoup
import time, re, requests, os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# ---------------- CONFIGURATION ----------------
INPUT_FILENAME = r"D:\python_vs\domain_list.csv"
OUTPUT_FILENAME_JSON = os.path.join(os.environ.get('TEMP', 'C:\\Temp'), "scraped_interview_questions.json")
# ------------------------------------------------

def search_job_role_urls(job_role):
    query = f"{job_role} interview questions site:geeksforgeeks.org"
    url = f"https://www.bing.com/search?q={query}"

    options = Options()
    options.add_argument("--headless=new")  # run in background
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125 Safari/537.36")

    links = []
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        print(f"  Searching interview question pages for: {job_role}")
        driver.get(url)
        time.sleep(4)

        soup = BeautifulSoup(driver.page_source, "lxml")
        for result in soup.find_all('li', class_='b_algo'):
            anchor = result.find('a', href=True)
            if anchor and "geeksforgeeks.org" in anchor['href']:
                links.append(anchor['href'])
        return list(set(links))[:3]
    except Exception as e:
        print(f"  [ERROR] Could not fetch URLs for '{job_role}': {e}")
        return []
    finally:
        try:
            driver.quit()
        except:
            pass

def extract_questions(url):
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "lxml")
        questions = []
        for tag in soup.find_all(["li", "p"]):
            text = tag.get_text(" ", strip=True)
            if text.endswith("?") and 10 < len(text) < 200:
                clean_text = re.sub(r"\s+", " ", text).strip()
                questions.append(clean_text)
        return questions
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
    all_scraped_data = []

    print(f"Starting pipeline for {len(domains)} job roles...")

    for i, job_role in enumerate(domains, start=1):
        print(f"\n[{i}/{len(domains)}] Processing: {job_role}")
        urls = search_job_role_urls(job_role)
        if not urls:
            all_scraped_data.append({'Job Role': job_role, 'Question': 'N/A', 'Source URL': 'No URL Found'})
            continue

        unique_questions = set()
        for url in urls:
            questions = extract_questions(url)
            unique_questions.update(questions)

        if unique_questions:
            for q in unique_questions:
                all_scraped_data.append({'Job Role': job_role, 'Question': q, 'Source URL': url})
            print(f"  -> SUCCESS: Extracted {len(unique_questions)} question(s).")
        else:
            print(f"  -> FAILURE: No questions extracted for {job_role}.")
            all_scraped_data.append({'Job Role': job_role, 'Question': 'N/A', 'Source URL': ', '.join(urls)})

    if all_scraped_data:
        result_df = pd.DataFrame(all_scraped_data)
        os.makedirs(os.path.dirname(OUTPUT_FILENAME_JSON), exist_ok=True)
        result_df.to_json(OUTPUT_FILENAME_JSON, orient='records', indent=4)
        print(f"\n Scraping complete. Saved to: {OUTPUT_FILENAME_JSON}")
        print(result_df.head(10).to_markdown(index=False))
    else:
        print("No data scraped.")

if __name__ == "__main__":
    run_scraper_pipeline()

