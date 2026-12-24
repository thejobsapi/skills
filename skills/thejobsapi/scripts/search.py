"""Read one page from The Jobs API without following redirects."""

import argparse
import http.client
import json
import os
import sys
from urllib.parse import urlencode


def search(args):
    query = {"limit": args.limit}
    for name in ("title", "city", "cursor"):
        value = getattr(args, name)
        if value:
            query[name] = value
    if args.remote:
        query["remote"] = "true"

    path = "/v1/demo/jobs"
    headers = {"Accept": "application/json", "User-Agent": "thejobsapi-skill/1"}
    if args.account:
        key = os.environ.get("THEJOBSAPI_KEY", "").strip()
        if not key:
            raise ValueError("Account search requires THEJOBSAPI_KEY in the environment.")
        if not key.isascii() or not key.isprintable() or " " in key:
            raise ValueError("Check the format of THEJOBSAPI_KEY.")
        headers["Authorization"] = "Bearer " + key
        path = "/v1/jobs"
        query["country"] = args.country
    elif args.country != "US":
        raise ValueError("The free sample only covers the US.")

    connection = http.client.HTTPSConnection("api.thejobsapi.com", timeout=15)
    try:
        connection.request("GET", path + "?" + urlencode(query), headers=headers)
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Job search returned HTTP {response.status}.")
        data = json.load(response)
    finally:
        connection.close()

    if (not isinstance(data, dict) or not isinstance(data.get("jobs"), list)
            or not all(isinstance(job, dict) for job in data["jobs"])):
        raise ValueError("Expected a page of job listings.")
    fields = (
        "id", "title", "organization", "url", "locations",
        "remote", "work_arrangement", "salary", "posted_at",
    )
    data["jobs"] = [{k: job.get(k) for k in fields} for job in data["jobs"]]
    return {k: data[k] for k in ("sample", "jobs", "next_cursor") if k in data}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", action="store_true", help="Use account allowance")
    parser.add_argument("--country", choices=("US", "CA", "GB", "AU", "DE"), default="US")
    parser.add_argument("--city")
    parser.add_argument("--title")
    parser.add_argument("--remote", action="store_true")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--cursor")
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("Choose a page size from 1 to 100.")
    try:
        print(json.dumps(search(args), ensure_ascii=False))
    except (OSError, http.client.HTTPException, json.JSONDecodeError):
        sys.exit("Could not read a JSON response from The Jobs API.")
    except (ValueError, RuntimeError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
