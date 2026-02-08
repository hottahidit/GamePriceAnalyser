"""
Steam Scraper - Fetches PC game prices from Steam Store
"""

import requests
from bs4 import BeautifulSoup
import re


class SteamScraper:
    def __init__(self):
        self.base_url = "https://store.steampowered.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Cookie": "birthtime=0; mature_content=1",  # To bypass the age gate, so be careful
        }

    def get_price(self, game_title):
        """
        Fetch price for PC version from Steam

        Returns:
            dict: {
                'price': float or None,
                'status': str ('Available', 'On Sale', 'Not found'),
                'display': str (formatted display string),
                'url': str or None
            }
        """
        try:
            # Search Steam store
            search_url = f"{self.base_url}/search/"
            params = {"term": game_title}

            response = requests.get(
                search_url, params=params, headers=self.headers, timeout=10
            )
            if response.status_code != 200:
                return self._no_result()
            soup = BeautifulSoup(response.content, "html.parser")

            # Find first search result
            search_results = soup.find_all("a", class_="search_result_row")
            if not search_results:
                return self._no_result()
            # Get first result (usually most relevant)
            first_result = search_results[0]

            # Extract game URL
            game_url = first_result.get("href", "")
            # Extract game title to verify match
            title_elem = first_result.find("span", class_="title")
            if title_elem:
                result_title = title_elem.text.strip()
                # Basic relevance check
                if game_title.lower() not in result_title.lower():
                    # Still proceed but note this might not be exact match
                    pass

            # Extract price
            price_elem = first_result.find("div", class_="discount_final_price")
            if not price_elem:
                # Try alternative price element
                price_elem = first_result.find("div", class_="search_price")

            if price_elem:
                price_text = price_elem.text.strip()
                # Check if free to play
                if "free" in price_text.lower():
                    return {
                        "price": 0.0,
                        "status": "Free to Play",
                        "display": "Free to Play",
                        "url": game_url,
                    }

                # Parse price
                price = self._parse_price(price_text)
                if price is not None:
                    # Check for sale
                    discount_elem = first_result.find("div", class_="discount_pct")
                    is_on_sale = discount_elem is not None

                    status = "On Sale" if is_on_sale else "Available"
                    discount_text = discount_elem.text.strip() if discount_elem else ""

                    display = f"£{price:.2f} — {status}"
                    if is_on_sale and discount_text:
                        display = f"£{price:.2f} — On Sale ({discount_text})"

                    return {
                        "price": price,
                        "status": status,
                        "display": display,
                        "url": game_url,
                    }
            return self._no_result()

        except Exception as e:
            print(f"Steam scraper error: {e}")
            return self._error()

    def _parse_price(self, price_text):
        """
        Extract numeric price from text like '£34.99' or '$39.99'
        Converts to GBP equivalent (simplified)
        """
        # Remove any whitespace
        price_text = price_text.strip()

        # Look for GBP price
        gbp_match = re.search(r"£(\d+\.?\d*)", price_text)
        if gbp_match:
            return float(gbp_match.group(1))

        # Look for USD price (and roughly convert it to GBP)
        usd_match = re.search(r"\$(\d+\.?\d*)", price_text)
        if usd_match:
            usd_price = float(usd_match.group(1))
            return round(usd_price * 0.79, 2)

        # Look for EUR price
        eur_match = re.search(r"€(\d+\.?\d*)", price_text)
        if eur_match:
            eur_price = float(eur_match.group(1))
            return round(eur_price * 0.86, 2)

        # If it cannot be foun, use any number
        num_match = re.search(r"(\d+\.?\d*)", price_text)
        if num_match:
            return float(num_match.group(1))

        return None

    def _no_result(self):
        """Return structure for no results found"""
        return {
            "price": None,
            "status": "Not found",
            "display": "Not found",
            "url": None,
        }

    def _error(self):
        """Return structure for errors"""
        return {
            "price": None,
            "status": "Error fetching price",
            "display": "Error fetching price",
            "url": None,
        }
