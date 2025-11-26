import csv
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

import requests


API_KEY = "AIzaSyDF6CRLa8l1qxZt3tK3mrDl6bMQTVsf4x0"          
SEARCH_ENGINE_ID = "2009d98fd19474e66"      

CSV_PATH = "tech100_companies.csv"
OUTPUT_JSON = "company_search_results.json"


def load_companies(csv_path: str) -> List[str]:
    """Load company names from CSV file."""
    companies: List[str] = []
    csv_file = Path(csv_path)

    if not csv_file.exists():
        print(f"Error: CSV file not found at {csv_path}")
        return companies

    try:
        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if "company_name" not in reader.fieldnames:
                print("Error: 'company_name' column not found in CSV.")
                return companies

            for row in reader:
                name = (row.get("company_name") or "").strip()
                if name:
                    companies.append(name)
    except Exception as e:
        print(f"Error reading CSV file: {e}")

    return companies


def search_with_google(
    query: str,
    api_key: str,
    cx: str,
    num_results: int = 3,
) -> Optional[List[Dict[str, Any]]]:
    """
    Call Google Custom Search JSON API and return the 'items' list.
    """
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": api_key,
        "cx": cx,
        "q": query,
        "num": num_results,
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data.get("items", [])
    except Exception as e:
        print(f"   [ERROR] Google Search failed: {e}")
        return None


def looks_like_manhattan(result_item: Dict[str, Any]) -> bool:
    """
    Simple check if the result looks like it's in Manhattan.
    """
    text_parts = [
        result_item.get("title", "") or "",
        result_item.get("snippet", "") or "",
        result_item.get("link", "") or "",
    ]
    text = " ".join(text_parts).upper()

    if "MANHATTAN" in text:
        return True
    if "NEW YORK, NY" in text:
        return True
    # Many Manhattan ZIP codes start with 100
    if " NY 100" in text:
        return True

    return False


def save_results_to_json(results: List[Dict[str, Any]], output_path: str = OUTPUT_JSON) -> None:
    """Save final results to a JSON file."""
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Results saved to: {output_path}")
    except Exception as e:
        print(f"Error saving results to JSON: {e}")


def main(company_limit: int = 10) -> None:
    """
    Load companies from CSV, search with Google Custom Search,
    and collect ONLY Manhattan companies (up to company_limit).
    """
    if API_KEY == "YOUR_API_KEY_HERE" or SEARCH_ENGINE_ID == "YOUR_CX_HERE":
        print("❌ Please set API_KEY and SEARCH_ENGINE_ID at the top of main.py")
        return

    companies = load_companies(CSV_PATH)
    if not companies:
        print("No companies loaded. Exiting.")
        return

    print(f"Loaded {len(companies)} companies from {CSV_PATH}")

    manhattan_companies: List[Dict[str, Any]] = []

    for idx, company_name in enumerate(companies, start=1):
        if len(manhattan_companies) >= company_limit:
            break

        print("=" * 60)
        print(f"{idx}. Searching for: {company_name}")
        query = f"{company_name} tech company Manhattan New York office"
        print(f"   Query: {query}")

        items = search_with_google(
            query=query,
            api_key=API_KEY,
            cx=SEARCH_ENGINE_ID,
            num_results=3,
        )

        if not items:
            print("   No results returned\n")
            continue

        # 🔍 Look for a Manhattan result and SKIP non-Manhattan companies
        chosen_item = None
        for item in items:
            if looks_like_manhattan(item):
                chosen_item = item
                break

        if chosen_item is None:
            print("   ❌ Not in Manhattan — skipping\n")
            continue  # go to next company, do NOT save anything

        company_record = {
            "company_name": company_name,
            "query": query,
            "title": chosen_item.get("title"),
            "url": chosen_item.get("link"),
            "snippet": chosen_item.get("snippet"),
            "is_manhattan_match": True,
        }

        print("   ✅ Manhattan company found")
        print(f"   Title : {company_record['title']}")
        print(f"   URL   : {company_record['url']}")
        print(f"   Snip  : {company_record['snippet']}\n")

        manhattan_companies.append(company_record)

        # polite delay for API
        time.sleep(0.5)

    print("=" * 60)
    print(f"Finished. Collected {len(manhattan_companies)} Manhattan companies.")
    print("=" * 60)

    save_results_to_json(manhattan_companies)


if __name__ == "__main__":
    main(company_limit=10)
