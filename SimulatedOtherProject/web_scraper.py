"""
DEMONSTRATION: Simulating another project

This represents a DIFFERENT project (e.g., a web scraper)
located at a different path than the debugging agent.
"""

import requests
from bs4 import BeautifulSoup


def scrape_website(url):
    """Scrape website content"""
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    return soup.find_all('a')


def count_links(links):
    """Count total number of links"""
    total = len(links)
    average_length = sum(len(link.get('href', '')) for link in links) / total
    return total, average_length


def main():
    print("Starting web scraper...")
    # This will fail if the page has no links
    url = "https://example.com"
    links = scrape_website(url)

    # Filter out None values - but we still might get empty list!
    links = [l for l in links if l.get('href')]

    if not links:
        # BUG: Even though we check, we still call count_links with empty list
        print("No links found!")

    count, avg = count_links(links)  # ZeroDivisionError here!
    print(f"Found {count} links with average length {avg}")


if __name__ == "__main__":
    main()
