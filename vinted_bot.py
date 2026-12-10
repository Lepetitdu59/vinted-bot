"""
Bot Vinted (version GitHub Actions) : un seul passage par exécution.
Envoie une notification ntfy pour chaque nouvelle annonce sous ton prix max.
"""
import json
import os

import requests

# ================== CONFIG ==================
NTFY_TOPIC = os.getenv("NTFY_TOPIC", "COLLE_TON_CANAL_ICI")
DOMAIN = "www.vinted.fr"

# Tes recherches : mots-clés et prix max (en euros)
RECHERCHES = [
    {"nom": "Nike Air Max", "recherche": "nike air max", "prix_max": 40},
    {"nom": "Veste Levi's", "recherche": "veste levis", "prix_max": 25},
]

SEEN_FILE = "vinted_seen.json"
# ============================================

session = requests.Session()
session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fr-FR,fr;q=0.9",
})


def init_session():
    session.cookies.clear()
    session.get(f"https://{DOMAIN}", timeout=20)


def charger_vus():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()


def sauver_vus(vus):
    with open(SEEN_FILE, "w") as f:
        json.dump(sorted(vus)[-5000:], f)


def prix_en_float(item):
    p = item.get("price")
    if isinstance(p, dict):
        p = p.get("amount")
    try:
        return float(p)
    except (TypeError, ValueError):
        return None


def chercher(cfg):
    params = {
        "search_text": cfg["recherche"],
        "order": "newest_first",
        "per_page": 30,
        "price_to": cfg["prix_max"],
    }
    url = f"https://{DOMAIN}/api/v2/catalog/items"
    r = session.get(url, params=params, timeout=20)
    if r.status_code in (401, 403):
        init_session()
        r = session.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json().get("items", [])


def notifier(cfg, item):
    texte = (
        f"🔥 {cfg['nom']}\n"
        f"{item.get('title', '')}\n"
        f"💶 {prix_en_float(item)} €\n"
        f"🏷️ {item.get('brand_title', '-')} | 📏 {item.get('size_title', '-')}"
    )
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=texte.encode("utf-8"),
        headers={"Click": item.get("url", "")},
        timeout=20,
    )


def main():
    premier_passage = not os.path.exists(SEEN_FILE)
    vus = charger_vus()
    init_session()

    for cfg in RECHERCHES:
        try:
            for item in chercher(cfg):
                iid = str(item["id"])
                if iid in vus:
                    continue
                vus.add(iid)
                prix = prix_en_float(item)
                if not premier_passage and prix is not None and prix <= cfg["prix_max"]:
                    notifier(cfg, item)
                    print(f"Alerte : {item.get('title')} ({prix} €)")
        except Exception as e:
            print(f"Erreur sur '{cfg['nom']}' : {e}")

    sauver_vus(vus)
    print("Terminé.")


if __name__ == "__main__":
    main()
