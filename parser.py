"""SkillBox parser - reads raw API JSON from pagesaves/ and
emits normalized event objects matching the canonical event schema.

Expected files in pagesaves/:
  events_page_N_response.json      - listing pages
  detail_<slug>_response.json      - per-event detail API
  artist_<slug>_response.json      - per-event artist API  (optional)
  tickets_<slug>_response.json     - per-event tickets API  (optional)

Never crashes on NoneType responses - returns partial events for bad data.
"""

from __future__ import annotations

import json
import html
import os
import re
from datetime import datetime, timezone
from typing import Any
from bs4 import BeautifulSoup


PAGESAVES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pagesaves")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parsed")
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Safe extraction helpers
# ---------------------------------------------------------------------------

def _s(data: Any, key: str, default: Any = None) -> Any:
    """Get key from possibly-None/non-dict safely."""
    if not isinstance(data, dict):
        return default
    val = data.get(key, default)
    if val is None:
        return default
    if isinstance(default, list) and not isinstance(val, list):
        return default
    if isinstance(default, dict) and not isinstance(val, dict):
        return default
    return val


def _s_list(data: Any, key: str) -> list:
    """Safely get a list field, always returns list."""
    val = _s(data, key, [])
    return val if isinstance(val, list) else []


def _s_dict(data: Any, key: str) -> dict:
    """Safely get a dict field, always returns dict."""
    val = _s(data, key, {})
    return val if isinstance(val, dict) else {}


def _s_str(data: Any, key: str, default: str = "") -> str:
    """Safely get a string field."""
    val = _s(data, key, default)
    return val if isinstance(val, str) else default


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    """Always return UTC ISO timestamp"""
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
def _strip_html(text: str) -> str:
    decoded = html.unescape(text)
    text = BeautifulSoup(decoded, "html.parser").get_text(strip=True)

    return text

def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return round(float(val), 6)
    except (TypeError, ValueError):
        return None


def _to_iso_skillbox(value: str) -> str | None:
    """Convert 'YYYY-MM-DD HH:MM:SS' to ISO-8601."""
    if not value or value == "0000-00-00 00:00:00":
        return None
    val = value.strip()
    try:
        return datetime.strptime(val, "%Y-%m-%d %H:%M:%S").isoformat()
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Canonical event skeleton
# ---------------------------------------------------------------------------

def _base_event() -> dict:
    return {
        "url": None,
        "scrapedAt": _now_iso(),
        "platform": "Skillbox",
        "type": "events",
        # Core
        "title": None,
        "description": None,
        "image": None,
        # Date / time
        "date": None,
        "startDate": None,
        "endDate": None,
        "time": None,
        "duration": None,
        # Venue / location
        "venue": None,
        "location": None,
        "city": None,
        "geocodingString": None,
        "longLat": None,
        "mapLink": None,
        # Classification / metadata
        "platformCategories": None,
        "ageLimit": None,
        "language": None,
        "eventLayout": None,
        "seatingArrangement": None,
        "seatingType": None,
        "isKidsFriendly": None,
        "isPetFriendly": None,
        # Rich content
        "artistsDetails": [],
        "qnaList": None,
        "amenitiesList": None,
        "reasonToBuy": None,
        # Ticketing
        "price": None,
        "ticketTypes": [],
        # Raw-capture fallback
        "rawPageData": None,
    }

# Improved image helpers - replace the existing ones
def _normalize_image_url(url: str) -> str | None:
    """Normalize image URL: prefer full URLs, strip resize params for dedup, filter invalids."""
    if not url or not isinstance(url, str):
        return None
    url = url.strip()
    if not url:
        return None
    
    # Skip obvious relative/invalid paths (no domain, just filename)
    if not url.startswith("http") and ("/" not in url or url.count(".") < 2):
        return None  # e.g. "1774046429TyoqIU3QNknTGKuC.jpg"
    
    # Strip CDN resize parameters for deduplication (e.g. /resize/1200x630/)
    # Keep original for the final list
    normalized = re.sub(r'/resize/\d+x\d+/', '/', url)
    normalized = re.sub(r'/\d+x\d+/', '/', normalized)  # other variants
    return normalized



def _set_images_helper(img_paths: list[str]) -> list[str]:
    """Deduplicate and prioritize images. Prefers full HTTPS URLs."""
    if not img_paths:
        return []
    
    seen_norm = set()
    unique_imgs: list[str] = []
    
    for p in img_paths:
        norm = _normalize_image_url(p)
        if not norm or norm in seen_norm:
            continue
        seen_norm.add(norm)
        
        # Prefer full HTTPS URLs
        if p.startswith("https://"):
            unique_imgs.append(p)
        else:
            # Insert non-full URLs at the end
            unique_imgs.append(p)
    
    if not unique_imgs:
        return []
    return unique_imgs
    

def _set_images(event: dict, img_paths: list[str]) -> None:
    """Deduplicate and prioritize images. Prefers full HTTPS URLs."""
    if not img_paths:
        return
    
    seen_norm = set()
    unique_imgs: list[str] = []
    
    for p in img_paths:
        norm = _normalize_image_url(p)
        if not norm or norm in seen_norm:
            continue
        seen_norm.add(norm)
        
        # Prefer full HTTPS URLs
        if p.startswith("https://"):
            unique_imgs.append(p)
        else:
            # Insert non-full URLs at the end
            unique_imgs.append(p)
    
    if not unique_imgs:
        return
    
    # Primary image = first full HTTPS one, or first available
    event["image"] = unique_imgs[0] if len(unique_imgs) == 1 else unique_imgs

def _compute_duration(start: str | None, end: str | None) -> str | None:
    if not start or not end:
        return None
    fmt = "%Y-%m-%dT%H:%M:%S"
    try:
        s = datetime.strptime(start, fmt)
        e = datetime.strptime(end, fmt)
        delta = e - s
        hours, rem = divmod(int(delta.total_seconds()), 3600)
        minutes = rem // 60
        parts: list[str] = []
        if hours:
            parts.append(f"{hours}h")
        if minutes:
            parts.append(f"{minutes}m")
        return " ".join(parts) or None
    except (ValueError, TypeError):
        return None
from typing import Any

def _build_map_link(lat: Any, lng: Any) -> str | None:
    """Build Google Maps URL. Return None if coordinates are missing/invalid."""
    if lat in (None, "", "null", 0, "0") or lng in (None, "", "null", 0, "0"):
        return None
    try:
        lat_f = float(lat)
        lng_f = float(lng)
        if lat_f == 0.0 or lng_f == 0.0:
            return None
        return f"https://maps.google.com/?daddr={lat_f},{lng_f}"
    except (ValueError, TypeError):
        return None
    
def _geocoding_string(event: dict) -> str | None:
    parts = [p for p in [event.get("location"), event.get("city")] if p]
    return None


# ---------------------------------------------------------------------------
# Ticket mapping
# ---------------------------------------------------------------------------

def _map_ticket_item(item: dict) -> dict:
    if not isinstance(item, dict):
        return {}
    raw_price = item.get("price")
    cpd = _s_dict(item, "converted_price_data")
    conv_amount = cpd.get("converted_amount") if isinstance(cpd, dict) else None

    if conv_amount is not None:
        price_str = f"{conv_amount}"
    elif raw_price is not None:
        price_str = f"{raw_price}"
    else:
        price_str = None

    return {
        "name": item.get("ticket_name") or None,
        "price": price_str,
        "validFrom": None
        # "validTo": _to_iso_skillbox(_s_str(item, "end_date")),
        # "quantityLeft": item.get("quantity_left"),
        # "quantityTotal": item.get("quantity"),
        # "isBookingOpen": item.get("bookingStatus") or False,
        # "ticketId": item.get("ticket_id"),
        # "isFreeTicket": item.get("is_free_ticket") or False,
    }


def _load_tickets_for_slug(slug: str) -> list[dict]:
    """Load per-slug tickets file."""
    path = os.path.join(PAGESAVES, f"tickets_{slug}_response.json")
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        items = _s_list(raw, "data")
        tickets = [_map_ticket_item(i) for i in items if _s(i, "ticket_name")]
        return [t for t in tickets if t.get("name")]
    except (json.JSONDecodeError, OSError):
        return []


def load_tickets(slug: str | None = None) -> list[dict]:
    """Load tickets for a specific slug, or the legacy aggregated file."""
    if slug:
        return _load_tickets_for_slug(slug)
    path = os.path.join(PAGESAVES, "tickets_response.json")
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        items = _s_list(raw, "data")
        tickets = [_map_ticket_item(i) for i in items if _s(i, "ticket_name")]
        return [t for t in tickets if t.get("name")]
    except (json.JSONDecodeError, OSError):
        return []


# ---------------------------------------------------------------------------
# Artist mapping
# ---------------------------------------------------------------------------

def _map_artist_item(item: dict) -> dict:
    """Map artist with explicit null for missing description."""
    if not isinstance(item, dict):
        return {}

    img_urls: list[str] = []
    for entry in _s_list(item, "image"):
        if isinstance(entry, dict):
            path = (entry.get("image_path") or "").strip()
            if path:
                img_urls.append(path)

    pn = item.get("profileName")
    profile_link = f"https://www.skillboxes.com/profile/{pn}" if pn else None

    description = item.get("bio")
    if isinstance(description, str):
        description = description.strip()
    if not description:  # empty string, None, or whitespace only
        description = None

    return {
        "name": item.get("name") or None,
        "description": description,           # Explicitly None if missing/empty
        "subtitle": item.get("category") or item.get("profileType") or None,
        # "image": img_urls[0] if len(img_urls) == 1 else (img_urls or None),
        # "profileName": pn,
        # "profileLink": profile_link,
    }

def _load_artists_for_slug(slug: str) -> dict[str, dict]:
    """Load artist data for a specific slug -> lookup by artist name."""
    path = os.path.join(PAGESAVES, f"artist_{slug}_response.json")
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return {}
        items = _s_list(raw, "items")
        lookup: dict[str, dict] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").lower()
            if name:
                lookup[name] = item
        return lookup
    except (json.JSONDecodeError, OSError):
        return {}


def load_artists(slug: str | None = None) -> tuple[dict[str, dict], list[dict]]:
    """Load artist data. Returns (lookup dict, enrichment block)."""
    if slug:
        lookup = _load_artists_for_slug(slug)
        return lookup, [{"artistCount": len(lookup)}]

    # Aggregated fallback
    path = os.path.join(PAGESAVES, "artist_response.json")
    if not os.path.isfile(path):
        return {}, []
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return {}, []
        items = _s_list(raw, "items")
        lookup: dict[str, dict] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            name = (item.get("name") or "").lower()
            if name:
                lookup[name] = item
        enrichment = {
            "heading": _s_str(raw, "artist_heading"),
            "description": _s_str(raw, "artist_description"),
            "artistCount": len(items),
        }
        return lookup, [enrichment]
    except (json.JSONDecodeError, OSError):
        return {}, []


# ---------------------------------------------------------------------------
# Event-level parsers
# ---------------------------------------------------------------------------

def _parse_listing_item(item: dict) -> dict:
    if not isinstance(item, dict):
        return _base_event()

    ev = _base_event()
    slug = _s_str(item, "slug", "")
    ev["url"] = f"https://www.skillboxes.com/events/{slug}" if slug else None

    ev["title"] = _s_str(item, "event_display_name") or _s_str(item, "event_name") or None

    raw_imgs: list[str] = []
    for key in ("image_path", "image_path_app"):
        for entry in _s_list(item, key):
            if isinstance(entry, dict):
                url = (entry.get("name") or "").strip()
                if url:
                    raw_imgs.append(url)
    _set_images(ev, raw_imgs)

    ev["date"] = _s_str(item, "date") or None
    ev["time"] = _s_str(item, "event_time") or None
    ev["venue"] = _s_str(item, "venue_name") or None
    ev["location"] = _s_str(item, "venue_address") or None
    ev["city"] = _s_str(item, "city_name") or None

    lat = _safe_float(_s_str(item, "latitude"))
    lng = _safe_float(_s_str(item, "longitude"))
    if lat is not None or lng is not None:
        ev["longLat"] = {
            "long": lng if lng is not None else 0,
            "lat": lat if lat is not None else 0,
        }
        raw_lat = _s_str(item, "latitude", "").strip()
        raw_lng = _s_str(item, "longitude", "").strip()
        
        lat = _safe_float(raw_lat)
        lng = _safe_float(raw_lng)
    
        if lat is not None and lng is not None and lat != 0.0 and lng != 0.0:
            ev["longLat"] = {"lat": lat, "long": lng}
            ev["mapLink"] = _build_map_link(raw_lat, raw_lng)
        else:
            ev["longLat"] = None
            ev["mapLink"] = None

    cats: list[str] = []
    top = _s_str(item, "category")
    if top:
        cats.append(top)
    for sub in _s_list(item, "subcategories"):
        if isinstance(sub, dict):
            name = sub.get("name", "")
            if name and name not in cats:
                cats.append(name)
    ev["platformCategories"] = cats if cats else None

    min_p = _s(item, "min_price")
    max_p = _s(item, "max_price")
    if isinstance(min_p, (int, float)) and isinstance(max_p, (int, float)):
        if min_p == max_p:
            ev["price"] = f"{int(min_p)}"
        else:
            ev["price"] = f"{int(min_p or 0)} - {int(max_p or 0)}"
    elif min_p is not None or max_p is not None:
        ev["price"] = None
    
    ev["geocodingString"] = None
    return ev

# def parse_detail_page(
#     raw_detail: Any,
#     artist_lookup: dict[str, dict] | None = None,
#     ticket_types: list[dict] | None = None,
#     listing_lookup: dict[str, dict] | None = None,
# ) -> dict:
#     """Parse one detail API response. Never crashes on bad data."""
#     # Unwrap nested data{} if present
#     if isinstance(raw_detail, dict):
#         data = _s_dict(raw_detail, "data")
#         if not data:
#             data = raw_detail
#     else:
#         data = {}

#     ev = _base_event()

#     # ====================== URL ======================
#     slug = _s_str(data, "slug", "")
#     if not slug:
#         display = _s_str(data, "event_display_name", "")
#         if display:
#             slug = display.lower().strip().replace(" ", "-")
#             slug = re.sub(r"[^a-z0-9-]", "", slug)
#     ev["url"] = f"https://www.skillboxes.com/events/{slug}" if slug else None

#     # ====================== CORE ======================
#     ev["title"] = _s_str(data, "event_display_name") or None
#     ev["description"] = _strip_html(_s_str(data, "event_description")) or None

#     # ====================== IMAGES ======================
#     raw_imgs: list[str] = []
#     for key in ("event_cover_image", "event_cover_image_app", "medias"):
#         for entry in _s_list(data, key):
#             if isinstance(entry, dict):
#                 url = (entry.get("name") or entry.get("media_name") or "").strip()
#                 if url:
#                     raw_imgs.append(url)
#     meta_img = _s_str(data, "meta_event_cover_image", "").strip()
#     if meta_img and meta_img not in raw_imgs:
#         raw_imgs.insert(0, meta_img)
#     _set_images(ev, raw_imgs)

#     # ====================== DATE / TIME ======================
#     start_iso = _to_iso_skillbox(_s_str(data, "date_from"))
#     end_iso = _to_iso_skillbox(_s_str(data, "date_to"))
#     ld_start = _s_str(data, "starttime_ldjson") or None
#     ld_end = _s_str(data, "endtime_ldjson") or None

#     ev["startDate"] = start_iso or ld_start or None
#     ev["endDate"] = end_iso or ld_end or None
#     ev["date"] = _s_str(data, "date_label") or _s_str(data, "event_date") or None
#     ev["time"] = _s_str(data, "event_time") or None
#     ev["duration"] = None

#     # ====================== VENUE & LOCATION ======================
#     ev["venue"] = _s_str(data, "venue_name") or None
#     location_parts = [
#         _s_str(data, "venue_address"),
#         _s_str(data, "venue_name"),
#         _s_str(data, "state_ldjson"),
#         _s_str(data, "city_name"),
#     ]
#     ev["location"] = ", ".join(p for p in location_parts if p) or None
#     ev["city"] = _s_str(data, "city_name") or None

#     # ====================== LATITUDE / LONGITUDE (FIXED - No 0,0) ======================
#     raw_lat = _s_str(data, "venue_latitude") or _s_str(data, "latitude", "").strip()
#     raw_lng = _s_str(data, "venue_longitude") or _s_str(data, "longitude", "").strip()

#     lat = _safe_float(raw_lat)
#     lng = _safe_float(raw_lng)

#     # Fallback to listing if needed
#     listing_item = listing_lookup.get(slug, {}) if slug and listing_lookup else {}
#     if (lat is None or lat == 0.0) and listing_item:
#         ll_lat = _s_str(listing_item, "latitude", "").strip()
#         if ll_lat:
#             fallback_lat = _safe_float(ll_lat)
#             if fallback_lat is not None and fallback_lat != 0.0:
#                 raw_lat = ll_lat
#                 lat = fallback_lat

#     if (lng is None or lng == 0.0) and listing_item:
#         ll_lng = _s_str(listing_item, "longitude", "").strip()
#         if ll_lng:
#             fallback_lng = _safe_float(ll_lng)
#             if fallback_lng is not None and fallback_lng != 0.0:
#                 raw_lng = ll_lng
#                 lng = fallback_lng

#     if lat is not None and lng is not None and lat != 0.0 and lng != 0.0:
#         ev["longLat"] = {"lat": lat, "long": lng}
#         ev["mapLink"] = _build_map_link(raw_lat, raw_lng)
#     else:
#         ev["longLat"] = None
#         ev["mapLink"] = None

#     # ====================== CLASSIFICATION ======================
#     cats: list[str] = []
#     top_cat = _s_str(data, "category_name")
#     if top_cat:
#         cats.append(top_cat)
#     for sub in _s_list(data, "subcategories"):
#         if isinstance(sub, dict):
#             name = sub.get("name", "")
#             if name and name not in cats:
#                 cats.append(name)
#     ev["platformCategories"] = cats if cats else None

#     # ====================== SEATING ======================
#     ev["seatingArrangement"] = "Seated" if _s_str(data, "seating_enabled") == "1" else None

#     # ====================== TICKETING ======================
#     tt = ticket_types or []
#     if tt:
#         ev["ticketTypes"] = tt
#         prices = [t.get("price") for t in tt if t.get("price") is not None]
#         if prices:
#             numeric_prices = []
#             for p in prices:
#                 try:
#                     num_str = str(p).replace(",", "").strip()
#                     num = float(num_str)
#                     numeric_prices.append(num)
#                 except (ValueError, TypeError):
#                     continue
#             if numeric_prices:
#                 min_p = min(numeric_prices)
#                 max_p = max(numeric_prices)
#                 ev["price"] = f"{int(min_p)}" if min_p == max_p else f"{int(min_p)} - {int(max_p)}"
#             else:
#                 ev["price"] = str(prices[0])
#         else:
#             ev["price"] = None
#     elif _s_str(data, "is_free_ticket") or data.get("is_free_ticket") is True:
#         ev["price"] = "Free"
#         ev["ticketTypes"] = []
#     else:
#         # fallback min/max price
#         min_price = _s_dict(data, "converted_min_price_data").get("converted_amount") or data.get("min_price")
#         max_price = _s_dict(data, "converted_max_price_data").get("converted_amount") or data.get("max_price")
#         min_p = _safe_float(min_price)
#         max_p = _safe_float(max_price)

#         if min_p is not None and max_p is not None:
#             ev["price"] = f"{int(min_p)}" if min_p == max_p and min_p > 0 else f"{int(min_p)} - {int(max_p)}"
#         elif min_p is not None:
#             ev["price"] = f"{int(min_p)}"
#         elif max_p is not None:
#             ev["price"] = f"{int(max_p)}"
#         else:
#             ev["price"] = None
#         ev["ticketTypes"] = _s_list(data, "ticket_types") or []
#     # ====================== TICKETING ======================
#     tt = ticket_types or []
#     ev["ticketTypes"] = tt

#     price_found = False
#     final_price = None

#     if tt:
#         # Extract prices from ticket types
#         numeric_prices = []
#         for t in tt:
#             p = t.get("price")
#             if p is not None:
#                 try:
#                     num_str = str(p).replace(",", "").replace(" ", "").strip()
#                     num = float(num_str)
#                     if num >= 0:  # valid non-negative price
#                         numeric_prices.append(num)
#                 except (ValueError, TypeError):
#                     continue

#         if numeric_prices:
#             min_p = min(numeric_prices)
#             max_p = max(numeric_prices)
#             final_price = f"{int(min_p)}" if min_p == max_p else f"{int(min_p)} - {int(max_p)}"
#             price_found = True
#         elif any(t.get("price") == "Free" or t.get("name", "").lower().startswith("free") for t in tt):
#             final_price = "Free"
#             price_found = True

#     # Fallback: Check free ticket flag
#     if not price_found:
#         if _s_str(data, "is_free_ticket") or data.get("is_free_ticket") is True:
#             final_price = "Free"
#             price_found = True

#     # Final fallback: min/max price from detail data
#     if not price_found:
#         min_price = (_s_dict(data, "converted_min_price_data").get("converted_amount") or 
#                     data.get("min_price"))
#         max_price = (_s_dict(data, "converted_max_price_data").get("converted_amount") or 
#                     data.get("max_price"))

#         min_p = _safe_float(min_price)
#         max_p = _safe_float(max_price)

#         if min_p is not None and max_p is not None and (min_p > 0 or max_p > 0):
#             final_price = f"{int(min_p)}" if min_p == max_p else f"{int(min_p)} - {int(max_p)}"
#             price_found = True
#         elif min_p is not None and min_p > 0:
#             final_price = f"{int(min_p)}"
#             price_found = True
#         elif max_p is not None and max_p > 0:
#             final_price = f"{int(max_p)}"
#             price_found = True

#     ev["price"] = final_price  # Will be None if no price was found
#     # ====================== ARTISTS (with explicit null description) ======================
#     lookups = artist_lookup or {}
#     raw_artists: list[dict] = _s_list(data, "artists")

#     if not raw_artists:
#         desc_lower = _s_str(data, "event_description", "").lower()
#         for name, art_data in lookups.items():
#             if name in desc_lower:
#                 raw_artists.append(art_data)

#     for art in raw_artists:
#         if isinstance(art, dict):
#             ev["artistsDetails"].append(_map_artist_item(art))

#     # ====================== GEOCODING ======================
#     ev["geocodingString"] = _geocoding_string(ev)

#     # ====================== RAW PAGE DATA ======================
#     ev["rawPageData"] = {
#         "visibleText": _strip_html(_s_str(data, "event_description", "")),
#         "ldJsonBlocks": [],
#         "imageUrls": _set_images_helper(raw_imgs),
#         "mapLinks": [ev["mapLink"]] if ev["mapLink"] else [],
#     }
#     ev['type']=raw_detail.get("data", {}).get("category_name") if isinstance(raw_detail, dict) else "events"

#     return ev

def parse_detail_page(
    raw_detail: Any,
    artist_lookup: dict[str, dict] | None = None,
    ticket_types: list[dict] | None = None,
    listing_lookup: dict[str, dict] | None = None,
) -> dict:
    """Parse one detail API response. Price will be None if not found."""
    # Unwrap nested data{} if present
    if isinstance(raw_detail, dict):
        data = _s_dict(raw_detail, "data")
        if not data:
            data = raw_detail
    else:
        data = {}

    ev = _base_event()

    # ====================== URL ======================
    slug = _s_str(data, "slug", "")
    if not slug:
        display = _s_str(data, "event_display_name", "")
        if display:
            slug = display.lower().strip().replace(" ", "-")
            slug = re.sub(r"[^a-z0-9-]", "", slug)
    ev["url"] = f"https://www.skillboxes.com/events/{slug}" if slug else None

    # ====================== CORE ======================
    ev["title"] = _s_str(data, "event_display_name") or None
    ev["description"] = _strip_html(_s_str(data, "event_description")) or None

    # ====================== IMAGES ======================
    raw_imgs: list[str] = []
    for key in ("event_cover_image", "event_cover_image_app", "medias"):
        for entry in _s_list(data, key):
            if isinstance(entry, dict):
                url = (entry.get("name") or entry.get("media_name") or "").strip()
                if url:
                    raw_imgs.append(url)
    meta_img = _s_str(data, "meta_event_cover_image", "").strip()
    if meta_img and meta_img not in raw_imgs:
        raw_imgs.insert(0, meta_img)
    _set_images(ev, raw_imgs)

    # ====================== DATE / TIME ======================
    start_iso = _to_iso_skillbox(_s_str(data, "date_from"))
    end_iso = _to_iso_skillbox(_s_str(data, "date_to"))
    ld_start = _s_str(data, "starttime_ldjson") or None
    ld_end = _s_str(data, "endtime_ldjson") or None

    ev["startDate"] = start_iso or ld_start or None
    ev["endDate"] = end_iso or ld_end or None
    ev["date"] = _s_str(data, "date_label") or _s_str(data, "event_date") or None
    ev["time"] = _s_str(data, "event_time") or None
    ev["duration"] = None

    # ====================== VENUE & LOCATION ======================
    ev["venue"] = _s_str(data, "venue_name") or None
    location_parts = [
        _s_str(data, "venue_address"),
        _s_str(data, "venue_name"),
        _s_str(data, "state_ldjson"),
        _s_str(data, "city_name"),
    ]
    ev["location"] = ", ".join(p for p in location_parts if p) or None
    ev["city"] = _s_str(data, "city_name") or None

    # ====================== LATITUDE / LONGITUDE ======================
    raw_lat = _s_str(data, "venue_latitude") or _s_str(data, "latitude", "").strip()
    raw_lng = _s_str(data, "venue_longitude") or _s_str(data, "longitude", "").strip()

    lat = _safe_float(raw_lat)
    lng = _safe_float(raw_lng)

    # Fallback to listing if needed
    listing_item = listing_lookup.get(slug, {}) if slug and listing_lookup else {}
    if (lat is None or lat == 0.0) and listing_item:
        ll_lat = _s_str(listing_item, "latitude", "").strip()
        if ll_lat:
            fallback_lat = _safe_float(ll_lat)
            if fallback_lat is not None and fallback_lat != 0.0:
                raw_lat = ll_lat
                lat = fallback_lat

    if (lng is None or lng == 0.0) and listing_item:
        ll_lng = _s_str(listing_item, "longitude", "").strip()
        if ll_lng:
            fallback_lng = _safe_float(ll_lng)
            if fallback_lng is not None and fallback_lng != 0.0:
                raw_lng = ll_lng
                lng = fallback_lng

    if lat is not None and lng is not None and lat != 0.0 and lng != 0.0:
        ev["longLat"] = {"lat": lat, "long": lng}
        ev["mapLink"] = _build_map_link(raw_lat, raw_lng)
    else:
        ev["longLat"] = None
        ev["mapLink"] = None

    # ====================== CLASSIFICATION ======================
    cats: list[str] = []
    top_cat = _s_str(data, "category_name")
    if top_cat:
        cats.append(top_cat)
    for sub in _s_list(data, "subcategories"):
        if isinstance(sub, dict):
            name = sub.get("name", "")
            if name and name not in cats:
                cats.append(name)
    ev["platformCategories"] = cats if cats else None

    # ====================== SEATING ======================
    ev["seatingArrangement"] = "Seated" if _s_str(data, "seating_enabled") == "1" else None

    # ====================== TICKETING (Clean & Strict) ======================
    tt = ticket_types or []
    ev["ticketTypes"] = tt

    price_found = False
    final_price = None

    # 1. From ticket types
    if tt:
        numeric_prices = []
        for t in tt:
            p = t.get("price")
            if p is not None:
                try:
                    num_str = str(p).replace(",", "").replace(" ", "").strip()
                    num = float(num_str)
                    if num >= 0:
                        numeric_prices.append(num)
                except (ValueError, TypeError):
                    continue

        if numeric_prices:
            min_p = min(numeric_prices)
            max_p = max(numeric_prices)
            final_price = f"{int(min_p)}" if min_p == max_p else f"{int(min_p)} - {int(max_p)}"
            price_found = True
        elif any(str(t.get("price", "")).lower() == "free" or 
                 str(t.get("name", "")).lower().startswith("free") for t in tt):
            final_price = "Free"
            price_found = True

    # 2. Free ticket flag
    if not price_found:
        if _s_str(data, "is_free_ticket") or data.get("is_free_ticket") is True:
            final_price = "Free"
            price_found = True

    # 3. Fallback min/max price
    if not price_found:
        min_price = (_s_dict(data, "converted_min_price_data").get("converted_amount") or 
                    data.get("min_price"))
        max_price = (_s_dict(data, "converted_max_price_data").get("converted_amount") or 
                    data.get("max_price"))

        min_p = _safe_float(min_price)
        max_p = _safe_float(max_price)

        if min_p is not None and max_p is not None and (min_p > 0 or max_p > 0):
            final_price = f"{int(min_p)}" if min_p == max_p else f"{int(min_p)} - {int(max_p)}"
            price_found = True
        elif min_p is not None and min_p > 0:
            final_price = f"{int(min_p)}"
            price_found = True
        elif max_p is not None and max_p > 0:
            final_price = f"{int(max_p)}"
            price_found = True

    ev["price"] = final_price   # ← Will be None if no price found

    # ====================== ARTISTS ======================
    lookups = artist_lookup or {}
    raw_artists: list[dict] = _s_list(data, "artists")

    if not raw_artists:
        desc_lower = _s_str(data, "event_description", "").lower()
        for name, art_data in lookups.items():
            if name in desc_lower:
                raw_artists.append(art_data)

    for art in raw_artists:
        if isinstance(art, dict):
            ev["artistsDetails"].append(_map_artist_item(art))

    # ====================== GEOCODING & RAW DATA ======================
    ev["geocodingString"] = _geocoding_string(ev)

    ev["rawPageData"] = {
        "visibleText": _strip_html(_s_str(data, "event_description", "")),
        "ldJsonBlocks": [],
        "imageUrls": _set_images_helper(raw_imgs),
        "mapLinks": [ev["mapLink"]] if ev["mapLink"] else [],
    }
    ev['type'] = raw_detail.get("data", {}).get("category_name") 
    if not ev['type'] or not isinstance(ev['type'], str):
        ev['type'] = "events"
    print(raw_detail.get("data", {}))    
    print(ev['type'])
    # data.category_name
    return ev
# ---------------------------------------------------------------------------
# File discovery + Main
# ---------------------------------------------------------------------------

def _discover_slugs() -> list[str]:
    """Find all unique slugs from detail_<slug>_response.json files."""
    slugs: set[str] = set()
    try:
        for fname in os.listdir(PAGESAVES):
            match = re.match(r"^detail_(.+)_response\.json$", fname)
            if match:
                slugs.add(match.group(1))
    except OSError:
        pass
    return sorted(slugs)


def _discover_event_pages() -> list[str]:
    """Find all events_page_N_response.json files, sorted by page number."""
    pages: list[str] = []
    try:
        for fname in os.listdir(PAGESAVES):
            match = re.match(r"^events_page_(\d+)_response\.json$", fname)
            if match:
                pages.append((int(match.group(1)), fname))
    except OSError:
        pass
    return [f for _, f in sorted(pages)]


def _load_json_file(filename: str) -> Any:
    path = os.path.join(PAGESAVES, filename)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def parse_all() -> dict[str, Any]:
    results: dict[str, Any] = {}

    slugs = _discover_slugs()
    print(f"Discovered {len(slugs)} event(s) from detail files")

    listing_pages = _discover_event_pages()
    print(f"Discovered {len(listing_pages)} listing page(s)")

    # Build listing lookup: slug -> listing item
    listing_lookup: dict[str, dict] = {}
    all_listing_items: list[dict] = []

    for page_file in listing_pages:
        raw = _load_json_file(page_file)
        if raw is None:
            continue
        items = _s_list(raw, "items")
        for item in items:
            if isinstance(item, dict):
                all_listing_items.append(item)
                slug = _s_str(item, "slug")
                if slug:
                    listing_lookup[slug] = item

    if all_listing_items:
        parsed_listings = [_parse_listing_item(item) for item in all_listing_items]
        results["events_listing"] = parsed_listings
        _dump("events_listing_parsed.json", parsed_listings)
        print(f"  [listing]  {len(parsed_listings)} events -> events_listing_parsed.json")

    # Parse each event
    detail_events: list[dict] = []
    failed: list[str] = []

    for slug in slugs:
        raw_detail = _load_json_file(f"detail_{slug}_response.json")
        if raw_detail is None:
            failed.append(slug)
            continue

        ticket_types = load_tickets(slug)
        artist_lookup, _ = load_artists(slug)

        try:
            parsed = parse_detail_page(raw_detail, artist_lookup, ticket_types, listing_lookup)
            detail_events.append(parsed)
        except Exception as exc:
            print(f"  ERROR parsing {slug}: {exc}")
            failed.append(slug)

    results["event_detail"] = detail_events
    _dump("event_detail_parsed.json", detail_events)
    print(f"  [detail]   {len(detail_events)} events -> event_detail_parsed.json")

    if failed:
        print(f"  [failed]   {len(failed)} slug(s): {', '.join(failed)}")

    return results


def _dump(filename: str, obj: Any) -> None:
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def safe_parse_detail(raw_response: Any) -> dict:
    """Safe wrapper for external callers."""
    return parse_detail_page(raw_response)

# Add this to parser.py

def parse_tickets_from_json(raw_json: dict) -> list[dict]:
    """Parse raw ticket API JSON directly into mapped ticket objects (No disk I/O)."""
    if not isinstance(raw_json, dict):
        return []
    
    items = _s_list(raw_json, "data")

    # Map the items using the existing helper function
    tickets = [_map_ticket_item(i) for i in items if _s(i, "ticket_name")]
    return [t for t in tickets if t.get("name")]

def parse_artists_from_json(raw_json: dict) -> tuple[dict[str, dict], list[dict]]:
    """Parse raw artist API JSON directly into a lookup dict (No disk I/O)."""
    if not isinstance(raw_json, dict):
        return {}, []
    
    items = _s_list(raw_json, "items")
    lookup: dict[str, dict] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        name = (item.get("name") or "").lower()
        if name:
            lookup[name] = item
            
    enrichment = {
        "heading": _s_str(raw_json, "artist_heading"),
        "description": _s_str(raw_json, "artist_description"),
        "artistCount": len(items),
    }
    return lookup, [enrichment]
if __name__ == "__main__":
    output = parse_all()
    for key, val in output.items():
        if isinstance(val, list):
            print(f"  [{key}] -> {len(val)} item(s)")
    print(f"\nParsed files in: {OUT_DIR}")