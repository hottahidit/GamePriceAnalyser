"""
PlayStation Store Scraper - Fetches PS4 digital game prices
"""

import requests
import re


class PSStoreScraper:
    def __init__(self):
        self.base_url = "https://store.playstation.com"
        self.api_url = "https://web.np.playstation.com/api/graphql/v1/op"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

    def get_price(self, game_title):
        """
        Fetch price for PS4 digital version from PlayStation Store

        Returns:
            dict: {
                'price': float or None,
                'status': str ('Available', 'On Sale', 'Not found'),
                'display': str (formatted display string),
                'url': str or None
            }
        """
        try:
            # PlayStation Store search is complex, so we'll use a simplified approach. If you want to make this into an actual website, use proper authentication and APIs.
            # For demo purposes, we'll just use web scraping

            search_url = (
                f"{self.base_url}/en-gb/search/{game_title.replace(' ', '%20')}"
            )
            #                               ^ Change to your locale (en-us, etc...)
            response = requests.get(search_url, headers=self.headers, timeout=10)

            if response.status_code != 200:
                return self._no_result()

            # Note: PS Store heavily uses JavaScript, so this is a simplified approach.
            price_pattern = r"£(\d+\.?\d*)"
            matches = re.findall(price_pattern, response.text)

            if matches:
                # Get the first price found
                price = float(matches[0])

                # Check for sale indicators
                is_on_sale = (
                    "sale" in response.text.lower()
                    or "discount" in response.text.lower()
                )
                status = "On Sale" if is_on_sale else "Available"

                return {
                    "price": price,
                    "status": status,
                    "display": f"£{price:.2f} — {status}",
                    "url": search_url,
                }

        except Exception as e:
            print(f"PS Store scraper error: {e}")
            return "Cannot find this game."

    def _no_result(self):
        """Return structure for no results found"""
        return {
            "price": None,
            "status": "Not found",
            "display": "Not found",
            "url": None,
        }
