"""Export open service requests from a paginated mock API to CSV."""
import csv
import sys

FIELDS = ["id", "title", "status"]

# Step 1: mock API as a local dict. path -> (http_status, body)
MOCK_RESPONSES = {
    "/requests": (200, {
        "items": [
            {"id": "R1", "title": "Check meter", "status": "open"},
            {"id": "R2", "title": "Close ticket", "status": "closed"},
        ],
        "next": "/requests?page=2",
    }),
    "/requests?page=2": (200, {
        "items": [
            {"id": "R1", "title": "Updated title", "status": "open"},
            {"id": "R3", "title": "Review pump, then log", "status": "open"},
        ],
        "next": None,
    }),
}


def get(path, responses=MOCK_RESPONSES):
    """Mock HTTP GET. Returns (status_code, body)."""
    return responses.get(path, (404, {}))


class ApiError(Exception):
    def __init__(self, path, status):
        super().__init__(f"GET {path} failed with HTTP {status}")
        self.path = path
        self.status = status


# Step 2: follow `next` until null. Any non-200 aborts the whole export.
def fetch_all(get_fn=get, start="/requests"):
    items = []
    visited = set()
    path = start
    while path:
        if path in visited:
            raise ApiError(path, "cycle")
        visited.add(path)
        status, body = get_fn(path)
        if status != 200:
            raise ApiError(path, status)
        items.extend(body.get("items", []))
        path = body.get("next")
    return items


# Step 3: dedupe by id (last seen wins, first-seen position kept), then keep open.
def open_requests(items):
    latest = {}
    for item in items:
        latest[item["id"]] = item
    return [i for i in latest.values() if i.get("status") == "open"]


# Step 4: CSV + CLI.
def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None, get_fn=get):
    argv = sys.argv[1:] if argv is None else argv
    out = argv[0] if argv else "open_requests.csv"
    try:
        rows = open_requests(fetch_all(get_fn))
    except ApiError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    write_csv(rows, out)
    print(f"wrote {len(rows)} rows to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
