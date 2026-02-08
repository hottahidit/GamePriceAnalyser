from flask import Flask, render_template, request, jsonify
from scrapers.ps import PSStoreScraper
from scrapers.steam import SteamScraper
from datetime import datetime
import json, os, threading, time

app = Flask(__name__)
WISHLIST_FILE = "wishlist.json"


def load_wishlist():
    """Load wishlist from JSON file"""
    if os.path.exists(WISHLIST_FILE):
        with open(WISHLIST_FILE, "r") as f:
            return json.load(f)
    return []


def save_wishlist(wishlist):
    """Save wishlist to JSON file"""
    with open(WISHLIST_FILE, "w") as f:
        json.dump(wishlist, f, indent=2)


def check_for_deals():
    """Background task to check wishlist for deals"""
    while True:
        time.sleep(300)  # Check every 5 minutes
        wishlist = load_wishlist()

        for item in wishlist:
            game_title = item["title"]
            previous_prices = item.get("last_prices", {})
            # Fetch current prices
            prices = get_all_prices(game_title)
            # Check for new deals
            for store, data in prices.items():
                if data["status"] == "On Sale":
                    prev_price = previous_prices.get(store, {}).get("price")
                    curr_price = data.get("price")

                    # If this is a new sale or price dropped
                    if prev_price is None or (curr_price and curr_price < prev_price):
                        print(
                            f"🔔 DEAL ALERT: {game_title} on {store} - {data['display']}"
                        )

            # Update stored prices
            item["last_prices"] = {
                store: {"price": data.get("price"), "status": data["status"]}
                for store, data in prices.items()
            }
            item["last_checked"] = datetime.now().isoformat()

        save_wishlist(wishlist)


def get_all_prices(game_title):
    """Fetch prices from all stores"""
    ps_store = PSStoreScraper()
    steam = SteamScraper()

    return {
        "PS Store (PS4)": ps_store.get_price(game_title),
        "Steam (PC)": steam.get_price(game_title),
    }


@app.route("/")
def index():
    """Main page"""
    return render_template("index.html")


@app.route("/search", methods=["POST"])
def search():
    """Search for game prices"""
    game_title = request.json.get("game_title", "").strip()
    if not game_title:
        return jsonify({"error": "Please enter a game title"}), 400
    prices = get_all_prices(game_title)

    return jsonify(
        {
            "game_title": game_title,
            "prices": prices,
            "timestamp": datetime.now().isoformat(),
        }
    )


@app.route("/wishlist", methods=["GET"])
def get_wishlist():
    """Get current wishlist"""
    return jsonify(load_wishlist())


@app.route("/wishlist/add", methods=["POST"])
def add_to_wishlist():
    """Add game to wishlist"""
    game_title = request.json.get("game_title", "").strip()
    if not game_title:
        return jsonify({"error": "Please enter a game title"}), 400

    wishlist = load_wishlist()

    # Check if the game is already in wishlist
    if any(item["title"].lower() == game_title.lower() for item in wishlist):
        return jsonify({"error": "Game already in wishlist"}), 400

    # Get initial prices
    prices = get_all_prices(game_title)
    wishlist.append(
        {
            "title": game_title,
            "added": datetime.now().isoformat(),
            "last_checked": datetime.now().isoformat(),
            "last_prices": {
                store: {"price": data.get("price"), "status": data["status"]}
                for store, data in prices.items()
            },
        }
    )

    save_wishlist(wishlist)
    return jsonify({"success": True, "message": f"{game_title} added to wishlist"})


@app.route("/wishlist/remove", methods=["POST"])
def remove_from_wishlist():
    """Remove game from wishlist"""
    game_title = request.json.get("game_title", "").strip()

    wishlist = load_wishlist()
    wishlist = [
        item for item in wishlist if item["title"].lower() != game_title.lower()
    ]
    save_wishlist(wishlist)

    return jsonify({"success": True, "message": f"{game_title} removed from wishlist"})


if __name__ == "__main__":
    deal_checker = threading.Thread(target=check_for_deals, daemon=True)
    deal_checker.start()

    app.run(debug=True, host="0.0.0.0", port=5000)
