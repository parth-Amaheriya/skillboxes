

# import mysql.connector
# import json
# from datetime import datetime, timezone

# DB_CONFIG = {
#     "host": "localhost",
#     "user": "root",
#     "password": "actowiz",
# }

# DATABASE = "skillboxes"
# LINK_LIMIT = 100

# # Use UTC for consistency
# date = datetime.now(timezone.utc).strftime("%Y_%m_%d")
# print(f"Using date suffix: {date}")


# def get_connection():
#     return mysql.connector.connect(**DB_CONFIG)


# def get_db_connection():
#     config = DB_CONFIG.copy()
#     config["database"] = DATABASE
#     return mysql.connector.connect(**config)


# def create_database():
#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE}")
#     conn.commit()
#     cursor.close()
#     conn.close()


# def create_table():
#     conn = get_db_connection()
#     cursor = conn.cursor()

#     # PDP Data Table
#     cursor.execute(f"""
#     CREATE TABLE IF NOT EXISTS pdp_data_{date} (
#         id BIGINT AUTO_INCREMENT PRIMARY KEY,

#         url VARCHAR(500) NOT NULL,
#         scrapedAt DATETIME NULL,

#         platform VARCHAR(100),
#         type VARCHAR(100),

#         title TEXT,
#         description LONGTEXT,
#         image JSON,

#         date VARCHAR(100),
#         startDate DATETIME NULL,
#         endDate DATETIME NULL,
#         time VARCHAR(100),
#         duration VARCHAR(100) NULL,

#         venue VARCHAR(500),
#         location TEXT,
#         city VARCHAR(255),
#         geocodingString TEXT,
       
#         longLat JSON,
#         platformCategories JSON,
#         ageLimit VARCHAR(100),
#         language VARCHAR(100),

#         eventLayout VARCHAR(255),
#         seatingArrangement VARCHAR(255),
#         seatingType VARCHAR(255),

#         isKidsFriendly BOOLEAN NULL,
#         isPetFriendly BOOLEAN NULL,

#         artistsDetails JSON,
#         qnaList JSON,
#         amenitiesList JSON,
#         reasonToBuy JSON,

#         price VARCHAR(255),
#         ticketTypes JSON,

#         rawPageData JSON,

#         created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
#         updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

#         UNIQUE KEY unique_url (url(255))
#     );
#     """)

#     # Links Table
#     create_table_query = f"""
#     CREATE TABLE IF NOT EXISTS events_links_{date} (
#         id BIGINT AUTO_INCREMENT PRIMARY KEY,
#         category VARCHAR(100),
#         slug VARCHAR(500) NOT NULL,
#         city VARCHAR(100),
#         country VARCHAR(100),
#         status ENUM('pending', 'processing', 'done', 'failed') DEFAULT 'pending',
#         created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

#         UNIQUE KEY unique_slug (slug)
#     ); """

#     cursor.execute(create_table_query)
#     conn.commit()
#     cursor.close()
#     conn.close()
#     print(f"✅ Tables for {date} created/verified successfully.")


# # ====================== Helper Functions ======================

# def is_empty(value):
#     """Check if a value should be treated as NULL in DB"""
#     if value is None:
#         return True
#     if isinstance(value, str):
#         return value.strip() == ""
#     if isinstance(value, (list, dict)):
#         return len(value) == 0
#     return False


# def clean_value(value):
#     """Convert empty values to None (which becomes NULL in MySQL)"""
#     if is_empty(value):
#         return None
#     return value


# def to_json(value):
#     """Convert to JSON string or None if empty"""
#     cleaned = clean_value(value)
#     if cleaned is None:
#         return None
#     if isinstance(cleaned, (list, dict)):
#         return json.dumps(cleaned)
#     return json.dumps(cleaned) if cleaned else None


# # ====================== Updated Functions ======================

# def update_link_status(link_id, status):
#     conn = get_db_connection()
#     cursor = conn.cursor()
#     query = f"UPDATE events_links_{date} SET status = %s WHERE id = %s"
#     cursor.execute(query, (status, link_id))
#     conn.commit()
#     cursor.close()
#     conn.close()


# def get_pending_links_and_lock(limit=LINK_LIMIT):
#     conn = get_db_connection()
#     cursor = conn.cursor(dictionary=True)

#     select_query = f"""
#     SELECT id, slug
#     FROM events_links_{date}
#     WHERE status = 'pending'
#     LIMIT %s
#     """
#     cursor.execute(select_query, (limit,))
#     rows = cursor.fetchall()

#     if rows:
#         ids = [str(row["id"]) for row in rows]
#         update_query = f"""
#         UPDATE events_links_{date}
#         SET status = 'processing'
#         WHERE id IN ({','.join(ids)})
#         """
#         cursor.execute(update_query)
#         conn.commit()

#     cursor.close()
#     conn.close()
#     return rows


# def insert_links_batch(items):
#     if not items:
#         return 0
#     conn = get_db_connection()
#     cursor = conn.cursor()

#     query = f"""
#     INSERT IGNORE INTO events_links_{date} (category, slug, city, country)
#     VALUES (%s, %s, %s, %s)
#     """
#     values = [(item.get("category"), item.get("slug"), item.get("city"), item.get("country")) for item in items]
#     cursor.executemany(query, values)
#     conn.commit()
#     inserted = cursor.rowcount
#     cursor.close()
#     conn.close()
#     return inserted


# def normalize_for_db(parsed_event: dict) -> dict:
#     """Convert parser output to DB format with proper NULL handling"""
#     longlat = parsed_event.get("longLat") or {}

#     # Image handling
#     image_data = parsed_event.get("images") or parsed_event.get("image")
#     if isinstance(image_data, str):
#         try:
#             image_data = json.loads(image_data)
#         except:
#             image_data = [image_data] if image_data else None
#     elif not isinstance(image_data, (list, dict)):
#         image_data = [image_data] if image_data else None

#     return {
#         "url": parsed_event.get("url"),
#         "scrapedAt": clean_value(parsed_event.get("scrapedAt")),
#         "platform": clean_value(parsed_event.get("platform")),
#         "type": clean_value(parsed_event.get("type")),
#         "title": clean_value(parsed_event.get("title")),
#         "description": clean_value(parsed_event.get("description")),
#         "date": clean_value(parsed_event.get("date")),
#         "startDate": clean_value(parsed_event.get("startDate")),
#         "endDate": clean_value(parsed_event.get("endDate")),
#         "time": clean_value(parsed_event.get("time")),
#         "duration": clean_value(parsed_event.get("duration")),
#         "venue": clean_value(parsed_event.get("venue")),
#         "location": clean_value(parsed_event.get("location")),
#         "city": clean_value(parsed_event.get("city")),
#         "geocodingString": clean_value(parsed_event.get("geocodingString")),
#         "longLat": to_json(longlat),
#         "platformCategories": parsed_event.get("platformCategories"),
#         "ageLimit": clean_value(parsed_event.get("ageLimit")),
#         "language": clean_value(parsed_event.get("language")),
#         "eventLayout": clean_value(parsed_event.get("eventLayout")),
#         "seatingArrangement": clean_value(parsed_event.get("seatingArrangement")),
#         "seatingType": clean_value(parsed_event.get("seatingType")),
#         "isKidsFriendly": clean_value(parsed_event.get("isKidsFriendly")),
#         "isPetFriendly": clean_value(parsed_event.get("isPetFriendly")),
#         "price": clean_value(parsed_event.get("price")),
#         "image": image_data,
#         "artistsDetails": parsed_event.get("artistsDetails"),
#         "qnaList": parsed_event.get("qnaList"),
#         "amenitiesList": parsed_event.get("amenitiesList"),
#         "ticketTypes": parsed_event.get("ticketTypes"),
#         "reasonToBuy": parsed_event.get("reasonToBuy"),
#         "rawPageData": parsed_event.get("rawPageData"),
#     }


# def insert_pdp_batch(items):
#     if not items:
#         return 0

#     conn = get_db_connection()
#     cursor = conn.cursor()

#     query = f"""
#     INSERT INTO pdp_data_{date} (
#         url, scrapedAt, platform, type, title, description, date, 
#         startDate, endDate, time, duration, venue, location, city, 
#         geocodingString, longLat, platformCategories, ageLimit, language,
#         eventLayout, seatingArrangement, seatingType,
#         isKidsFriendly, isPetFriendly, price, image,
#         artistsDetails, qnaList, amenitiesList, ticketTypes, 
#         reasonToBuy, rawPageData
#     ) VALUES (
#         %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
#         %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
#         %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
#         %s, %s
#     )
#     ON DUPLICATE KEY UPDATE
#         scrapedAt = VALUES(scrapedAt),
#         title = VALUES(title),
#         description = VALUES(description),
#         updated_at = CURRENT_TIMESTAMP
#     """

#     values = []
#     for item in items:
#         db_item = normalize_for_db(item)
        
#         values.append((
#             db_item["url"],
#             db_item["scrapedAt"],
#             db_item["platform"],
#             db_item["type"],
#             db_item["title"],
#             db_item["description"],
#             db_item["date"],
#             db_item["startDate"],
#             db_item["endDate"],
#             db_item["time"],
#             db_item["duration"],
#             db_item["venue"],
#             db_item["location"],
#             db_item["city"],
#             db_item["geocodingString"],
#             db_item["longLat"],
#             to_json(db_item.get("platformCategories")),
#             db_item["ageLimit"],
#             db_item["language"],
#             db_item["eventLayout"],
#             db_item["seatingArrangement"],
#             db_item["seatingType"],
#             db_item["isKidsFriendly"],
#             db_item["isPetFriendly"],
#             db_item["price"],
#             to_json(db_item.get("image")),
#             to_json(db_item.get("artistsDetails")),
#             to_json(db_item.get("qnaList")),
#             to_json(db_item.get("amenitiesList")),
#             to_json(db_item.get("ticketTypes")),
#             to_json(db_item.get("reasonToBuy")),
#             to_json(db_item.get("rawPageData"))
#         ))

#     cursor.executemany(query, values)
#     conn.commit()
#     inserted = cursor.rowcount
#     cursor.close()
#     conn.close()
#     return inserted

import mysql.connector
import json
from datetime import datetime, timezone

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "actowiz",
}

DATABASE = "skillboxes"
LINK_LIMIT = 100

# Use UTC for consistency
date = datetime.now(timezone.utc).strftime("%Y_%m_%d")
print(f"Using date suffix: {date}")


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def get_db_connection():
    config = DB_CONFIG.copy()
    config["database"] = DATABASE
    return mysql.connector.connect(**config)


def create_database():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DATABASE}")
    conn.commit()
    cursor.close()
    conn.close()


def create_table():
    conn = get_db_connection()
    cursor = conn.cursor()

    # PDP Data Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS pdp_data_{date} (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,

        url VARCHAR(500) NOT NULL,
        scrapedAt DATETIME NULL,

        platform VARCHAR(100),
        type VARCHAR(100),

        title TEXT,
        description LONGTEXT,
        image JSON,

        date VARCHAR(100),
        startDate DATETIME NULL,
        endDate DATETIME NULL,
        time VARCHAR(100),
        duration VARCHAR(100) NULL,

        venue VARCHAR(500),
        location TEXT,
        city VARCHAR(255),
        geocodingString TEXT,
       
        longLat JSON,
        platformCategories JSON,
        ageLimit VARCHAR(100),
        language VARCHAR(100),

        eventLayout VARCHAR(255),
        seatingArrangement VARCHAR(255),
        seatingType VARCHAR(255),

        isKidsFriendly BOOLEAN NULL,
        isPetFriendly BOOLEAN NULL,

        artistsDetails JSON,
        qnaList JSON,
        amenitiesList JSON,
        reasonToBuy JSON,

        price VARCHAR(255),
        ticketTypes JSON,

        rawPageData JSON,

        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

        UNIQUE KEY unique_url (url(255))
    );
    """)

    # Links Table
    create_table_query = f"""
    CREATE TABLE IF NOT EXISTS events_links_{date} (
        id BIGINT AUTO_INCREMENT PRIMARY KEY,
        category VARCHAR(100),
        slug VARCHAR(500) NOT NULL,
        city VARCHAR(100),
        country VARCHAR(100),
        status ENUM('pending', 'processing', 'done', 'failed') DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        UNIQUE KEY unique_slug (slug)
    ); """

    cursor.execute(create_table_query)
    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ Tables for {date} created/verified successfully.")


# ====================== Helper Functions ======================

def is_empty(value):
    """Check if value should be treated as NULL"""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def deep_clean(value):
    """Recursively clean empty values in nested dicts and lists.
    Preserves explicit None values in dicts (null in JSON).
    """
    if isinstance(value, dict):
        cleaned = {}
        for k, v in value.items():
            cleaned_v = deep_clean(v)
            # Preserve explicit None/null values in dicts
            # Only skip truly empty strings/lists/dicts, not None
            if not is_empty(cleaned_v):
                cleaned[k] = cleaned_v
            elif cleaned_v is None:
                # Explicit None should remain as null in JSON
                cleaned[k] = None
        return cleaned if cleaned else None
    
    elif isinstance(value, list):
        cleaned = [deep_clean(item) for item in value if not is_empty(deep_clean(item))]
        return cleaned if cleaned else None
    
    else:
        return value if not is_empty(value) else None


def to_json(value):
    """Convert to JSON string or None if fully empty after deep cleaning"""
    if value is None:
        return None
    cleaned = deep_clean(value)
    if is_empty(cleaned):
        return None
    return json.dumps(cleaned, ensure_ascii=False)


def clean_value(value):
    """Clean simple values (strings, booleans, etc.)"""
    return None if is_empty(value) else value


# ====================== Updated Functions ======================

def update_link_status(link_id, status):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = f"UPDATE events_links_{date} SET status = %s WHERE id = %s"
    cursor.execute(query, (status, link_id))
    conn.commit()
    cursor.close()
    conn.close()


def get_pending_links_and_lock(limit=LINK_LIMIT):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    select_query = f"""
    SELECT id, slug
    FROM events_links_{date}
    WHERE status = 'pending'
    LIMIT %s
    """
    cursor.execute(select_query, (limit,))
    rows = cursor.fetchall()

    if rows:
        ids = [str(row["id"]) for row in rows]
        update_query = f"""
        UPDATE events_links_{date}
        SET status = 'processing'
        WHERE id IN ({','.join(ids)})
        """
        cursor.execute(update_query)
        conn.commit()

    cursor.close()
    conn.close()
    return rows


def insert_links_batch(items):
    if not items:
        return 0
    conn = get_db_connection()
    cursor = conn.cursor()

    query = f"""
    INSERT IGNORE INTO events_links_{date} (category, slug, city, country)
    VALUES (%s, %s, %s, %s)
    """
    values = [(item.get("category"), item.get("slug"), item.get("city"), item.get("country")) for item in items]
    cursor.executemany(query, values)
    conn.commit()
    inserted = cursor.rowcount
    cursor.close()
    conn.close()
    return inserted

def to_json_array(value):
    """Always return JSON array, never NULL"""
    if value is None:
        return "[]"

    cleaned = deep_clean(value)

    if cleaned is None:
        return "[]"

    return json.dumps(cleaned, ensure_ascii=False)

def normalize_for_db(parsed_event: dict) -> dict:
    """Convert parser output to DB format with deep cleaning"""
    longlat = parsed_event.get("longLat") or {}

    # Image handling
    image_data = parsed_event.get("images") or parsed_event.get("image")
    if isinstance(image_data, str):
        try:
            image_data = json.loads(image_data)
        except:
            image_data = [image_data] if image_data else None
    elif not isinstance(image_data, (list, dict)):
        image_data = [image_data] if image_data else None
    
    raw_page_data = parsed_event.get("rawPageData") or {}

    raw_page_data["ldJsonBlocks"] = raw_page_data.get("ldJsonBlocks") or []
    raw_page_data["mapLinks"] = raw_page_data.get("mapLinks") or []

    return {
        "url": parsed_event.get("url"),
        "scrapedAt": clean_value(parsed_event.get("scrapedAt")),
        "platform": clean_value(parsed_event.get("platform")),
        "type": clean_value(parsed_event.get("type")),
        "title": clean_value(parsed_event.get("title")),
        "description": clean_value(parsed_event.get("description")),
        "date": clean_value(parsed_event.get("date")),
        "startDate": clean_value(parsed_event.get("startDate")),
        "endDate": clean_value(parsed_event.get("endDate")),
        "time": clean_value(parsed_event.get("time")),
        "duration": clean_value(parsed_event.get("duration")),
        "venue": clean_value(parsed_event.get("venue")),
        "location": clean_value(parsed_event.get("location")),
        "city": clean_value(parsed_event.get("city")),
        "geocodingString": clean_value(parsed_event.get("geocodingString")),
        "longLat": to_json(longlat),
        "platformCategories": parsed_event.get("platformCategories"),
        "ageLimit": clean_value(parsed_event.get("ageLimit")),
        "language": clean_value(parsed_event.get("language")),
        "eventLayout": clean_value(parsed_event.get("eventLayout")),
        "seatingArrangement": clean_value(parsed_event.get("seatingArrangement")),
        "seatingType": clean_value(parsed_event.get("seatingType")),
        "isKidsFriendly": False,
        "isPetFriendly": False,
        "price": clean_value(parsed_event.get("price")),
        "image": image_data,
        "artistsDetails": parsed_event.get("artistsDetails"),
        "qnaList": parsed_event.get("qnaList"),
        "amenitiesList": parsed_event.get("amenitiesList"),
        "ticketTypes": parsed_event.get("ticketTypes"),
        "reasonToBuy": parsed_event.get("reasonToBuy"),
        "rawPageData": raw_page_data
        }


def insert_pdp_batch(items):
    if not items:
        return 0

    conn = get_db_connection()
    cursor = conn.cursor()

    query = f"""
    INSERT INTO pdp_data_{date} (
        url, scrapedAt, platform, type, title, description, date, 
        startDate, endDate, time, duration, venue, location, city, 
        geocodingString, longLat, platformCategories, ageLimit, language,
        eventLayout, seatingArrangement, seatingType,
        isKidsFriendly, isPetFriendly, price, image,
        artistsDetails, qnaList, amenitiesList, ticketTypes, 
        reasonToBuy, rawPageData
    ) VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s
    )
    ON DUPLICATE KEY UPDATE
        scrapedAt = VALUES(scrapedAt),
        title = VALUES(title),
        description = VALUES(description),
        updated_at = CURRENT_TIMESTAMP
    """

    values = []
    for item in items:
        db_item = normalize_for_db(item)
        
        values.append((
            db_item["url"],
            db_item["scrapedAt"],
            db_item["platform"],
            db_item["type"],
            db_item["title"],
            db_item["description"],
            db_item["date"],
            db_item["startDate"],
            db_item["endDate"],
            db_item["time"],
            db_item["duration"],
            db_item["venue"],
            db_item["location"],
            db_item["city"],
            db_item["geocodingString"],
            db_item["longLat"],
            to_json(db_item.get("platformCategories")),
            db_item["ageLimit"],
            db_item["language"],
            db_item["eventLayout"],
            db_item["seatingArrangement"],
            db_item["seatingType"],
            db_item["isKidsFriendly"],
            db_item["isPetFriendly"],
            db_item["price"],
            to_json(db_item.get("image")),
            to_json(db_item.get("artistsDetails")),
            to_json(db_item.get("qnaList")),
            to_json(db_item.get("amenitiesList")),
            to_json_array(db_item.get("ticketTypes")),
            to_json(db_item.get("reasonToBuy")),
            to_json(db_item.get("rawPageData"))
        ))

    cursor.executemany(query, values)
    conn.commit()
    inserted = cursor.rowcount
    cursor.close()
    conn.close()
    return inserted