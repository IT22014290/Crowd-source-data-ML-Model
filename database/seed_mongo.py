"""
Seed MongoDB Atlas with stores, products, and an admin user.

Usage:
    python database/seed_mongo.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.database import get_db, next_id, ensure_indexes
from backend.models import new_store, new_product, new_user

db = get_db()
ensure_indexes(db)

# ── Stores ────────────────────────────────────────────────────────────────────
stores = [
    ("FreshMart Downtown",  "12 Main St",    "New York", "US",  40.7128, -74.0060),
    ("QuickShop Uptown",    "88 Park Ave",   "New York", "US",  40.7831, -73.9712),
    ("GreenGrocer Midtown", "5th & 42nd St", "New York", "US",  40.7549, -73.9840),
    ("SuperValue East",     "200 East Blvd", "New York", "US",  40.7282, -73.9442),
    ("CityMart West",       "300 West Side", "New York", "US",  40.7549, -74.0023),
]
for name, address, city, country, lat, lon in stores:
    if not db.stores.find_one({"name": name}):
        sid = next_id(db, "stores")
        db.stores.insert_one(
            new_store(sid, name, address, city, country, lat, lon)
        )
        print(f"  store  [{sid}] {name}")

# ── Products ──────────────────────────────────────────────────────────────────
products = [
    ("Whole Milk 1L",           "5000169105072", "Dairy"),
    ("Free Range Eggs 12pk",    "5051369015588", "Dairy"),
    ("Sourdough Bread 800g",    "5010251002130", "Bakery"),
    ("Cheddar Cheese 400g",     "5000168204725", "Dairy"),
    ("Chicken Breast 500g",     "5051401034697", "Meat"),
    ("Atlantic Salmon 300g",    "5010251000815", "Fish"),
    ("Basmati Rice 2kg",        "5000169105089", "Grains"),
    ("Spaghetti 500g",          "5010374205014", "Pasta"),
    ("Tomato Sauce 680g",       "5010374213002", "Canned"),
    ("Olive Oil Extra Virgin",  "5010374213019", "Oils"),
    ("Greek Yogurt 500g",       "5051410010001", "Dairy"),
    ("Orange Juice 1L",         "5000169211001", "Beverages"),
    ("Sparkling Water 6pk",     "5051410011002", "Beverages"),
    ("Bananas (bunch)",         "5000168100001", "Produce"),
    ("Broccoli (head)",         "5000168100002", "Produce"),
    ("Cherry Tomatoes 400g",    "5000168100003", "Produce"),
    ("Baby Spinach 200g",       "5000168100004", "Produce"),
    ("Avocado x2",              "5000168100005", "Produce"),
    ("Dark Chocolate 100g",     "5010374100001", "Snacks"),
    ("Peanut Butter 340g",      "5010374100002", "Spreads"),
]
for name, barcode, category in products:
    if not db.products.find_one({"barcode": barcode}):
        pid = next_id(db, "products")
        db.products.insert_one(new_product(pid, name, barcode, category))
        print(f"  product[{pid}] {name}")

# ── Admin user ────────────────────────────────────────────────────────────────
if not db.users.find_one({"device_id": "super-secret-admin-token"}):
    uid = next_id(db, "users")
    db.users.insert_one(new_user(uid, "super-secret-admin-token", role="admin"))
    print(f"  admin  [{uid}] super-secret-admin-token")

print("\nDone. Collections in MongoDB Atlas:")
for col in ["stores", "products", "users"]:
    print(f"  {col}: {db[col].count_documents({})} documents")
