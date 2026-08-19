import os
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com/"
OUTPUT_FILE = "quotes_dataset.csv"


def extract_books_from_html(html: str):
    """Extract quote records from an HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    books = []

    for quote in soup.select("div.quote"):
        text_tag = quote.select_one("span.text")
        author_tag = quote.select_one("small.author")
        tag_tags = quote.select("a.tag")

        if not text_tag or not author_tag:
            continue

        text = text_tag.get_text(strip=True)
        author = author_tag.get_text(strip=True)
        tags = ", ".join(tag.get_text(strip=True) for tag in tag_tags)

        books.append(
            {
                "Text": text,
                "Author": author,
                "Tags": tags,
            }
        )

    return books


def fetch_books(base_url=BASE_URL, max_pages=None):
    """Collect books from all available catalog pages."""
    books = []
    page_url = base_url
    page_number = 1

    while page_url:
        try:
            response = requests.get(page_url, timeout=15)
            response.raise_for_status()
        except requests.exceptions.HTTPError:
            break

        page_books = extract_books_from_html(response.text)
        books.extend(page_books)

        if max_pages is not None and page_number >= max_pages:
            break

        next_link = BeautifulSoup(response.text, "html.parser").select_one("li.next a")
        if not next_link:
            break

        next_url = urljoin(base_url, next_link.get("href"))
        if next_url == page_url:
            break

        page_url = next_url
        page_number += 1

    return books


def main():
    print("Fetching books from the catalog...")
    books = fetch_books()

    if not books:
        raise ValueError("No items were scraped. Check the website or selector logic.")

    df = pd.DataFrame(books)
    print(df.head())

    output_path = os.path.join(os.getcwd(), OUTPUT_FILE)
    df.to_csv(output_path, index=False)
    print(f"\nDataset saved successfully to {output_path}.")
    print(f"Total items scraped: {len(df)}")


if __name__ == "__main__":
    main()