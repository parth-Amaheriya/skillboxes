import json
import uuid
import mysql.connector
from datetime import datetime
import os

# Database Configuration
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "actowiz",
    "database": "skillboxes"
}

Date = datetime.now().strftime("%Y_%m_%d")
TABLE_NAME = f"pdp_data_{Date}"

# List of columns that should be JSON
JSON_COLUMNS = [
    "image", "longLat", "platformCategories", "artistsDetails",
    "qnaList", "amenitiesList", "reasonToBuy", "ticketTypes",
    "rawPageData"
]

def normalize_ticket_types(ticket_types):
    if not isinstance(ticket_types, list):
        return ticket_types

    for ticket in ticket_types:
        if isinstance(ticket, dict):
            price = ticket.get("price")

            if price in ["0", 0, 0.0, "0.0", ""]:
                ticket["price"] = None

    return ticket_types

def safe_json_loads(value):
    """Safely convert string JSON to Python object"""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
    return value


def convert_boolean_fields(row):
    """Convert isKidsFriendly and isPetFriendly to proper boolean"""
    for field in ["isKidsFriendly", "isPetFriendly"]:
        if field in row:
            val = row[field]
            # if val == 1 or val == "1" or val is True:
            row[field] = None
            # else:
            #     row[field] = False  # 0, None, False → false
    return row


def reorder_raw_page_data(raw_page_data):
    if not isinstance(raw_page_data, dict):
        return raw_page_data

    ordered = {}
    priority_keys = ["visibleText", "ldJsonBlocks", "imageUrls", "mapLinks"]

    for key in priority_keys:
        if key in raw_page_data:
            ordered[key] = raw_page_data[key]
            if key == "ldJsonBlocks" and raw_page_data[key]==None:
                ordered[key] = []
            if key == "mapLinks" and raw_page_data[key]==None:
                ordered[key] = []    

    # # Add remaining keys
    # for key, value in raw_page_data.items():
    #     if key not in ordered:
    #         ordered[key] = value

    return ordered


def reorder_artists_details(artists_details):
    if artists_details is None:
        return []
    if not isinstance(artists_details, list):
        return artists_details

    reordered_list = []
    for artist in artists_details:
        if not isinstance(artist, dict):
            reordered_list.append(artist)
            continue

        reordered = {
            "name": artist.get("name"),
            "description": artist.get("description"),
            "subtitle": artist.get("subtitle"),
        }
        for key, value in artist.items():
            if key not in reordered:
                reordered[key] = value
        reordered_list.append(reordered)

    return reordered_list


def generate_uuid_from_url(event_url: str) -> str:
    clean_url = event_url.strip()
    event_uuid_str = str(uuid.uuid5(uuid.NAMESPACE_URL, clean_url))
    modified_uuid_str = event_uuid_str[:14] + '4' + event_uuid_str[15:]
    return modified_uuid_str


def fetch_and_export_to_json(limit=1000, offset=0, output_file=None):
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"skillboxes_export_{timestamp}.json"

    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)

        query = f"""
            SELECT * FROM {TABLE_NAME}
            LIMIT %s OFFSET %s
        """

        cursor.execute(query, (limit, offset))
        rows = cursor.fetchall()

        processed_rows = []
        for row in rows:
            row.pop("id", None)
            row.pop("created_at", None)
            row.pop("updated_at", None)
            

            # Convert datetime
            for key, value in row.items():
                if key=='price' and value=='0':
                    row[key] = None

                if isinstance(value, datetime):
                    row[key] = value.isoformat()
                elif key in JSON_COLUMNS and value is not None:
                    row[key] = safe_json_loads(value)

            # Convert boolean fields
            row = convert_boolean_fields(row)
            
            # Reorder special fields
            if isinstance(row.get("rawPageData"), dict):
                row["rawPageData"] = reorder_raw_page_data(row["rawPageData"])
            
            
            if isinstance(row.get("artistsDetails"), list):
                row["artistsDetails"] = reorder_artists_details(row["artistsDetails"])
                if row["artistsDetails"]==None:
                    row["artistsDetails"] = []

            if row.get("artistsDetails") is None:
                row["artistsDetails"] = []
    
            # if isinstance(row.get("ticketTypes"), list):
            #     row["ticketTypes"] = normalize_ticket_types(row["ticketTypes"])    

            # Add UUID id
            processed_rows.append({
                "id": generate_uuid_from_url(row.get("url", "")),
                **row
            })

        # Save to JSON
        os.makedirs("exports", exist_ok=True)
        output_path = os.path.join("exports", output_file)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(processed_rows, f, indent=2, ensure_ascii=False)

        print(f"✅ Successfully exported {len(processed_rows)} records to:")
        print(f"   {output_path}")

        return processed_rows

    except mysql.connector.Error as err:
        print(f"❌ Database Error: {err}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()


if __name__ == "__main__":
    fetch_and_export_to_json(limit=20)
    # fetch_and_export_to_json(limit=1000, offset=0)