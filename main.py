from datetime import datetime
date=datetime.now().strftime("%Y-%m-%d")
# # import json
# # import os
# # from curl_cffi import requests

# # from db import insert_links_batch

# # headers = {
# #         "accept": "application/json, text/plain, */*",
# #         "accept-language": "en-US,en;q=0.9",
# #         "cache-control": "no-cache",
# #         "content-type": "application/json",
# #         "devicetype": "Angular 1",
# #         "origin": "https://www.skillboxes.com",
# #         "pragma": "no-cache",
# #         "priority": "u=1, i",
# #         "referer": "https://www.skillboxes.com/events",
# #         "sec-ch-ua": "\"Google Chrome\";v=\"149\", \"Chromium\";v=\"149\", \"Not)A;Brand\";v=\"24\"",
# #         "sec-ch-ua-mobile": "?0",
# #         "sec-ch-ua-platform": "\"Windows\"",
# #         "sec-fetch-dest": "empty",
# #         "sec-fetch-mode": "cors",
# #         "sec-fetch-site": "same-origin",
# #         "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
# #     }

# # def save_response(response, request_name):
# #     content_type = response.headers.get("content-type", "").lower()
# #     response_folder = "pagesaves"
# #     os.makedirs(response_folder, exist_ok=True)

# #     if "application/json" in content_type:
# #         response_file = os.path.join(response_folder, f"{request_name}_response.json")
# #         with open(response_file, "w", encoding="utf-8") as f:
# #             json.dump(response.json(), f, indent=2, ensure_ascii=False)
# #     else:
# #         response_file = os.path.join(response_folder, f"{request_name}_response.html")
# #         with open(response_file, "w", encoding="utf-8") as f:
# #             f.write(response.text)

# # # def filters():
# # #     url = "https://www.skillboxes.com/servers/v3/api/event-new/event-filters"
# # #     json_data = {
# # #         "opcode": "",
# # #     }
# # #     response = requests.post(
# # #         url,
# # #         headers=headers,
# # #         json=json_data,
# # #         impersonate="chrome",
# # #         timeout=30,
# # #     )
# # #     response.raise_for_status()
# # #     save_response(response, "filters")
# # #     return response

# # def events(page_number=1):
# #     url = "https://www.skillboxes.com/servers/v3/api/event-new/get-event-new"
# #     json_data = {
# #         "default_city": 1103349,
# #         "opcode": "search",
# #         "type": "fetchAll",
# #         "eventCityEnb": False,
# #         "page": page_number,
# #     }

# #     response = requests.post(
# #         url,
# #         headers=headers,
# #         json=json_data,
# #         impersonate="chrome",
# #         timeout=30,
# #     )

# #     response.raise_for_status()
# #     response_json = response.json()

# #     save_response(response, "events"+f"_page_{page_number}")
# #     return response_json


# # def get_event_details():
# #     url = "https://www.skillboxes.com/servers/v3/api/event-new/event-details"

# #     json_data = {
# #         "slug": "universe-in-a-crayon-live-at-rule34",
# #     }

# #     response = requests.post(
# #         url,
# #         headers=headers,
# #         json=json_data,
# #         impersonate="chrome",
# #         timeout=30,
# #     )

# #     response.raise_for_status()
# #     save_response(response, "get_event_details")
# #     return response


# # def artist():
# #     url = "https://www.skillboxes.com/servers/v3/api/event-new/event-details"
# #     json_data = {
# #         "slug": "universe-in-a-crayon-live-at-rule34",
# #         "opcode": "artist",
# #     }

# #     response = requests.post(
# #         url,
# #         headers=headers,
# #         json=json_data,
# #         impersonate="chrome",
# #         timeout=30,
# #     )

# #     response.raise_for_status()
# #     save_response(response, "artist")
# #     return response

# # # headers = { ... }  # Keep your existing headers (unchanged)

# # # def save_response(response, request_name):
# # #     # Existing save_response - unchanged
# # #     ...

# # # def events(page_number=1):
# # #     # Existing - unchanged
# # #     ...

# def get_event_details(slug: str):
#     url = "https://www.skillboxes.com/servers/v3/api/event-new/event-details"
#     json_data = {"slug": slug}
#     response = requests.post(url, headers=headers, json=json_data, impersonate="chrome", timeout=30)
#     response.raise_for_status()
#     save_response(response, f"detail_{slug}")
#     return response.json()

# def get_event_tickets(slug: str):
#     url = "https://www.skillboxes.com/servers/v3/api/event-new/event-tickets"
#     json_data = {"slug": slug}
#     response = requests.post(url, headers=headers, json=json_data, impersonate="chrome", timeout=30)
#     response.raise_for_status()
#     save_response(response, f"tickets_{slug}")
#     return response.json()

# # def scrape_details():
# #     """Scrape details for pending links."""
# #     while True:
# #         pending = get_pending_links_and_lock(20)  # Process in small batches
# #         if not pending:
# #             print("No more pending links.")
# #             break

# #         parsed_batch = []
# #         for link in pending:
# #             link_id = link["id"]
# #             slug = link["slug"]
# #             try:
# #                 print(f"Scraping detail for {slug}")
# #                 detail_data = get_event_details(slug)
# #                 tickets_data = get_event_tickets(slug)

# #                 # Save tickets for parser (overwrite for now, or adjust parser)
# #                 with open(os.path.join("pagesaves", "tickets_response.json"), "w") as f:
# #                     json.dump(tickets_data, f, indent=2)

# #                 ticket_types = load_tickets()
# #                 artist_lookup, _ = load_artists()

# #                 if detail_data.get("data"):
# #                     parsed = parse_detail_page(detail_data["data"], artist_lookup, ticket_types)
# #                     parsed_batch.append(parsed)

# #                 update_link_status(link_id, "done")
# #                 time.sleep(1)  # Be gentle

# #             except Exception as e:
# #                 print(f"Failed {slug}: {e}")
# #                 update_link_status(link_id, "failed")

# #         if parsed_batch:
# #             inserted = insert_pdp_batch(parsed_batch)
# #             print(f"Inserted/Updated {inserted} PDP records.")


# # def do_requests():
# #     create_database()
# #     create_table()

# #     print("Fetching event listings...")
# #     page_number = 1
# #     slug_data = {}
# #     while True:
# #         events_response = events(page_number)
# #         for event in events_response.get("items", []):
# #             slug = event.get("slug")
# #             if slug:
# #                 slug_data[slug] = {
# #                     "category": event.get("category"),
# #                     "slug": slug,
# #                     "city": event.get("city"),
# #                     "state": event.get("state")
# #                 }

# #         if len(slug_data) >= 50:  # Larger batch
# #             insert_links_batch(list(slug_data.values()))
# #             slug_data = {}

# #         if not events_response.get("next"):
# #             break
# #         page_number += 1
# #         time.sleep(1)

# #     if slug_data:
# #         insert_links_batch(list(slug_data.values()))

# #     print("Listing fetch complete. Starting detail scraping...")
# #     scrape_details()


# # if __name__ == "__main__":
# #     do_requests()



# import json
# import os
# import time
# from curl_cffi import requests

# # Import from your modules
# from db import (
#     create_database,
#     create_table,
#     insert_links_batch,
#     get_pending_links_and_lock,
#     update_link_status,
#     insert_pdp_batch,
# )
# from parser import parse_detail_page, load_tickets, load_artists

# # ========================================
# # Headers
# # ========================================
# headers = {
#     "accept": "application/json, text/plain, */*",
#     "accept-language": "en-US,en;q=0.9",
#     "cache-control": "no-cache",
#     "content-type": "application/json",
#     "devicetype": "Angular 1",
#     "origin": "https://www.skillboxes.com",
#     "pragma": "no-cache",
#     "priority": "u=1, i",
#     "referer": "https://www.skillboxes.com/events",
#     "sec-ch-ua": "\"Google Chrome\";v=\"149\", \"Chromium\";v=\"149\", \"Not)A;Brand\";v=\"24\"",
#     "sec-ch-ua-mobile": "?0",
#     "sec-ch-ua-platform": "\"Windows\"",
#     "sec-fetch-dest": "empty",
#     "sec-fetch-mode": "cors",
#     "sec-fetch-site": "same-origin",
#     "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
# }


# # ========================================
# # Main Scraping Logic
# # ========================================
# def scrape_details():
#     """Scrape detailed information for all pending events"""
#     print("Starting detail scraping...")

#     while True:
#         pending = get_pending_links_and_lock(limit=15)  # Process in small batches
#         if not pending:
#             print("✅ No more pending links to scrape.")
#             break

#         parsed_batch = []
#         for link in pending:
#             link_id = link["id"]
#             slug = link["slug"]

#             try:
#                 print(f"📌 Scraping: {slug}")

#                 # Fetch all data
#                 detail_data = get_event_details(slug)
#                 tickets_data = get_event_tickets(slug)
#                 artist_data = get_event_artists(slug)

#                 # Save latest artist data for parser
#                 with open(os.path.join("pagesaves", "artist_response.json"), "w", encoding="utf-8") as f:
#                     json.dump(artist_data, f, indent=2, ensure_ascii=False)

#                 # Parse
#                 ticket_types = load_tickets()
#                 artist_lookup, _ = load_artists()

#                 if detail_data.get("data"):
#                     parsed_event = parse_detail_page(
#                         detail_data["data"], 
#                         artist_lookup, 
#                         ticket_types
#                     )
#                     parsed_batch.append(parsed_event)

#                 update_link_status(link_id, "done")

#             except Exception as e:
#                 print(f"❌ Failed {slug}: {e}")
#                 update_link_status(link_id, "failed")

#         # Insert batch to database
#         if parsed_batch:
#             inserted = insert_pdp_batch(parsed_batch)
#             print(f"✅ Inserted/Updated {inserted} events in database.")


# def do_requests():
#     """Main entry point"""
#     # Setup database
#     create_database()
#     create_table()

#     # Step 1: Fetch all event listings and save links
#     print("🔍 Fetching event listings...")
#     page_number = 1
#     slug_data = {}

#     while True:
#         events_response = events(page_number)
#         items = events_response.get("items", [])

#         for event in items:
#             slug = event.get("slug")
#             if slug:
#                 slug_data[slug] = {
#                     "category": event.get("category"),
#                     "slug": slug,
#                     "city": event.get("city_name"),
#                     "country": event.get("country"),
#                     "state": event.get("state")
#                 }

#         print(f"Page {page_number} → {len(items)} events found")

#         if not events_response.get("next"):
#             break

#         page_number += 1
#         time.sleep(1)

#     # Insert remaining links
#     if slug_data:
#         insert_links_batch(list(slug_data.values()))
#         print(f"Total unique events queued: {len(slug_data)}")

#     # Step 2: Scrape detailed pages
#     scrape_details()

#     print("🎉 Scraping completed!")


# if __name__ == "__main__":
#     do_requests()




import json
import os
import time
from curl_cffi import requests

# Import from db and parser
from db import (
    create_database,
    create_table,
    insert_links_batch,
    get_pending_links_and_lock,
    update_link_status,
    insert_pdp_batch,
)
from parser import parse_artists_from_json, parse_detail_page, load_tickets, load_artists, parse_tickets_from_json

# ========================================
# Headers
# ========================================
headers = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9",
    "cache-control": "no-cache",
    "content-type": "application/json",
    "devicetype": "Angular 1",
    "origin": "https://www.skillboxes.com",
    "pragma": "no-cache",
    "priority": "u=1, i",
    "referer": "https://www.skillboxes.com/events",
    "sec-ch-ua": "\"Google Chrome\";v=\"149\", \"Chromium\";v=\"149\", \"Not)A;Brand\";v=\"24\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\"",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
}

# ========================================
# Helper Functions
# ========================================
def save_response(response, request_name, request_type="misc"):
    """Save API response in organized folders by type"""
    content_type = response.headers.get("content-type", "").lower()
    
    # Create organized folder structure
    base_folder = f"pagesaves_{date}"
    type_folder = os.path.join(base_folder, request_type)
    os.makedirs(type_folder, exist_ok=True)

    if "application/json" in content_type:
        response_file = os.path.join(type_folder, f"{request_name}_response.json")
        with open(response_file, "w", encoding="utf-8") as f:
            json.dump(response.json(), f, indent=2, ensure_ascii=False)
        print(f"💾 Saved: {request_type}/{request_name}_response.json")
    else:
        response_file = os.path.join(type_folder, f"{request_name}_response.html")
        with open(response_file, "w", encoding="utf-8") as f:
            f.write(response.text)


def events(page_number=1):
    """Fetch event listing pages"""
    url = "https://www.skillboxes.com/servers/v3/api/event-new/get-event-new"
    json_data = {
        "default_city": 1103349,
        "opcode": "search",
        "type": "fetchAll",
        "eventCityEnb": False,
        "page": page_number,
    }

    response = requests.post(
        url, headers=headers, json=json_data, impersonate="chrome", timeout=30
    )
    response.raise_for_status()
    save_response(response, f"page_{page_number}", request_type="listings")
    return response.json()


def get_event_details(slug: str):
    """Fetch main event details"""
    url = "https://www.skillboxes.com/servers/v3/api/event-new/event-details"
    json_data = {"slug": slug}

    response = requests.post(
        url, headers=headers, json=json_data, impersonate="chrome", timeout=30
    )
    response.raise_for_status()
    save_response(response, slug, request_type="details")
    return response.json()


def get_event_tickets(slug: str):
    """Fetch ticket details"""
    url = "https://www.skillboxes.com/servers/v3/api/event-new/event-tickets"
    json_data = {"slug": slug}

    response = requests.post(
        url, headers=headers, json=json_data, impersonate="chrome", timeout=30
    )
    response.raise_for_status()
    save_response(response, slug, request_type="tickets")
    return response.json()


def get_event_artists(slug: str):
    """Fetch artist details"""
    url = "https://www.skillboxes.com/servers/v3/api/event-new/event-details"
    json_data = {"slug": slug, "opcode": "artist"}

    response = requests.post(
        url, headers=headers, json=json_data, impersonate="chrome", timeout=30
    )
    response.raise_for_status()
    save_response(response, slug, request_type="artists")
    return response.json()


# ========================================
# Detail Scraping
# ========================================
# def scrape_details():
#     """Scrape detailed information for pending events"""
#     print("Starting detail scraping...")

#     while True:
#         pending = get_pending_links_and_lock(limit=15)
#         if not pending:
#             print("✅ No more pending links to scrape.")
#             break

#         parsed_batch = []
#         for link in pending:
#             link_id = link["id"]
#             slug = link["slug"]

#             # try:
#             #     print(f"📌 Scraping: {slug}")

#             #     detail_data = get_event_details(slug)
#             #     tickets_data = get_event_tickets(slug)
#             #     artist_data = get_event_artists(slug)

#             #     # Save artist data for parser (maintain compatibility)
#             #     with open(os.path.join("pagesaves", "artist_response.json"), "w", encoding="utf-8") as f:
#             #         json.dump(artist_data, f, indent=2, ensure_ascii=False)

#             #     ticket_types = load_tickets()
#             #     artist_lookup, _ = load_artists()

#             #     if detail_data.get("data"):
#             #         parsed_event = parse_detail_page(detail_data["data"], artist_lookup, ticket_types)
#             #         parsed_batch.append(parsed_event)

#             #     update_link_status(link_id, "done")

#             # except Exception as e:
#             #     print(f"❌ Failed {slug}: {e}")
#             #     update_link_status(link_id, "failed")

#             try:
#                 print(f"📌 Scraping: {slug}")

#                 # 1. Fetch all data from API
#                 detail_data = get_event_details(slug)
#                 tickets_data = get_event_tickets(slug)
#                 artist_data = get_event_artists(slug)

#                 # 2. Parse directly in memory (No file saving required!)
#                 ticket_types = parse_tickets_from_json(tickets_data)
                
#                 # (Optional: You can also pass artist_data directly if you make a similar function for it)
#                 # For now, we still save artist data to maintain compatibility with load_artists()
#                 with open(os.path.join("pagesaves", "artist_response.json"), "w", encoding="utf-8") as f:
#                     json.dump(artist_data, f, indent=2, ensure_ascii=False)
#                 artist_lookup, _ = load_artists()

#                 # 3. Parse the event
#                 if detail_data.get("data"):
#                     parsed_event = parse_detail_page(
#                         detail_data["data"],
#                         artist_lookup,
#                         ticket_types
#                     )
#                     parsed_batch.append(parsed_event)

#                 update_link_status(link_id, "done")

#             except Exception as e:
#                 print(f"❌ Failed {slug}: {e}")
#                 update_link_status(link_id, "failed")

#         if parsed_batch:
#             inserted = insert_pdp_batch(parsed_batch)
#             print(f"✅ Inserted/Updated {inserted} events in database.")


def scrape_details():
    """Scrape detailed information for pending events"""
    print("Starting detail scraping...")
    while True:
        pending = get_pending_links_and_lock(limit=15)
        if not pending:
            print("✅ No more pending links to scrape.")
            break

        parsed_batch = []
        for link in pending:
            link_id = link["id"]
            slug = link["slug"]

            try:
                print(f"📌 Scraping: {slug}")

                # 1. Fetch all data from APIs (This still saves raw files to disk for backup)
                detail_data = get_event_details(slug)
                tickets_data = get_event_tickets(slug)
                artist_data = get_event_artists(slug)

                # 2. Parse directly in memory (NO manual file overwrites needed!)
                ticket_types = parse_tickets_from_json(tickets_data)
                artist_lookup, _ = parse_artists_from_json(artist_data)

                # 3. Parse the main event
                if detail_data.get("data"):
                    parsed_event = parse_detail_page(
                        detail_data["data"],
                        artist_lookup,
                        ticket_types
                    )
                    parsed_event['type']= detail_data.get("data", {}).get("category_name", "events")
                    parsed_batch.append(parsed_event)

                update_link_status(link_id, "done")

            except Exception as e:
                print(f"❌ Failed {slug}: {e}")
                update_link_status(link_id, "failed")

        # Insert batch to database
        if parsed_batch:
            inserted = insert_pdp_batch(parsed_batch)
            print(f"✅ Inserted/Updated {inserted} events in database.")
            
# ========================================
# Main Entry Point
# ========================================
def do_requests():
    """Main execution flow"""
    create_database()
    create_table()

    print("🔍 Fetching event listings...")
    page_number = 1
    slug_data = {}

    while True:
        events_response = events(page_number)
        items = events_response.get("items", [])

        for event in items:
            slug = event.get("slug")
            if slug:
                slug_data[slug] = {
                    "category": event.get("category"),
                    "slug": slug,
                    "city": event.get("city_name"),
                    "country": event.get("country"),
                    # "state": event.get("state"),
                }
        
        print(f"Page {page_number} → {len(items)} events found")

        if not events_response.get("next"):
            break

        page_number += 1

    if slug_data:
        insert_links_batch(list(slug_data.values()))
        print(f"Total unique events queued: {len(slug_data)}")

    scrape_details()
    print("🎉 Full scraping completed!")


if __name__ == "__main__":
    do_requests()
