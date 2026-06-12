import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from curl_cffi import requests


URL = "https://www.skillboxes.com/servers/v3/api/event-new/get-event-new"

JSON_DATA = {
    "default_city": 1110667,
    "opcode": "search",
    "type": "fetchAll",
    "eventCityEnb": False,
    "tagId": "MTFjQ2cyZFJCOXRqTE9rOUIvRDlrQT09",
    "page": 1,
}


def make_request(req_id):
    try:
        response = requests.post(
            URL,
            json=JSON_DATA,
            impersonate="chrome",
            timeout=30,
        )

        size_bytes = len(response.content)

        print(
            f"Request #{req_id:<5} | "
            f"Status: {response.status_code:<3} | "
            f"Size: {size_bytes:,} bytes"
        )

        return {
            "success": True,
            "status": response.status_code,
            "size": size_bytes,
        }

    except Exception as e:
        print(f"Request #{req_id:<5} | ERROR: {e}")
        return {
            "success": False,
            "error": str(e),
        }


def run_load_test(total_requests=1000, max_workers=100):
    start = time.time()

    success = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(make_request, i)
            for i in range(1, total_requests + 1)
        ]

        for future in as_completed(futures):
            result = future.result()

            if result["success"]:
                success += 1
            else:
                failed += 1

    elapsed = time.time() - start

    print("\n" + "=" * 60)
    print(f"Total Requests : {total_requests}")
    print(f"Workers        : {max_workers}")
    print(f"Success        : {success}")
    print(f"Failed         : {failed}")
    print(f"Time Taken     : {elapsed:.2f} sec")
    print("=" * 60)


if __name__ == "__main__":

    print("\n===== TEST 1: 1000 Requests =====")
    run_load_test(
        total_requests=1000,
        max_workers=100,
    )

    print("\n===== TEST 2: 5000 Requests =====")
    run_load_test(
        total_requests=5000,
        max_workers=200,
    )