"""Post the next queued file to one Instagram account and one Facebook Page."""
import argparse, json, os, sys, time
from pathlib import Path
from urllib.parse import quote

import requests

API = "v26.0"
GRAPH = f"https://graph.facebook.com/{API}"
ROOT = Path(__file__).parent
QUEUE = ROOT / "content" / "pair1" / "queue"
STATE = ROOT / "state.json"
IMAGES, VIDEOS = {".jpg", ".jpeg"}, {".mp4"}


def env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"Missing setting: {name}")
    return value


def call(method, url, **kwargs):
    response = requests.request(method, url, timeout=300, **kwargs)
    if not response.ok:
        # Meta's error text explains the problem and does not include the token.
        raise RuntimeError(f"Meta API error {response.status_code}: {response.text}")
    return response.json()


def next_item(state):
    for path in sorted(QUEUE.iterdir()):
        if path.suffix.lower() not in IMAGES | VIDEOS:
            continue
        done = state.get(path.name, {})
        if not ("instagram" in done and "facebook" in done):
            return path
    return None


def caption_for(path):
    text = path.with_suffix(".txt")
    return text.read_text(encoding="utf-8").strip() if text.exists() else ""


def wait_until_ready(container, headers, tries=60):
    for _ in range(tries):
        data = call("GET", f"{GRAPH}/{container}",
                    params={"fields": "status_code,status"}, headers=headers)
        if data["status_code"] == "FINISHED":
            return
        if data["status_code"] in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram rejected the media: {data}")
        time.sleep(5)
    raise RuntimeError("Instagram took too long to process the media")


def post_instagram(path, caption, token):
    ig = env("IG_USER_ID")
    headers = {"Authorization": f"Bearer {token}"}
    if path.suffix.lower() in IMAGES:
        # Instagram downloads images itself, so the file must be public.
        relative = quote(path.relative_to(ROOT).as_posix())
        url = (f"https://raw.githubusercontent.com/{env('GITHUB_REPOSITORY')}/"
               f"{env('GITHUB_SHA')}/{relative}")
        container = call("POST", f"{GRAPH}/{ig}/media", headers=headers,
                         data={"image_url": url, "caption": caption})["id"]
    else:
        container = call("POST", f"{GRAPH}/{ig}/media", headers=headers,
                         data={"media_type": "REELS", "upload_type": "resumable",
                               "caption": caption})["id"]
        with path.open("rb") as video:
            call("POST", f"https://rupload.facebook.com/ig-api-upload/{API}/{container}",
                 headers={"Authorization": f"OAuth {token}", "offset": "0",
                          "file_size": str(path.stat().st_size)},
                 data=video)
    wait_until_ready(container, headers)
    return call("POST", f"{GRAPH}/{ig}/media_publish", headers=headers,
                data={"creation_id": container})["id"]


def post_facebook(path, caption, token):
    page = env("PAGE_ID")
    headers = {"Authorization": f"Bearer {token}"}
    if path.suffix.lower() in IMAGES:
        url, data = f"{GRAPH}/{page}/photos", {"message": caption}
    else:
        url = f"https://graph-video.facebook.com/{API}/{page}/videos"
        data = {"description": caption}
    with path.open("rb") as media:
        return call("POST", url, headers=headers, data=data,
                    files={"source": (path.name, media)})["id"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="show the next post only")
    args = parser.parse_args()

    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    item = next_item(state)
    if item is None:
        print("Nothing left to post. Add files to content/pair1/queue.")
        return 0
    caption = caption_for(item)
    print(f"Next: {item.name}\nCaption: {caption or '(none)'}")
    if args.dry_run:
        return 0

    token = env("PAGE_TOKEN")
    failed = False
    for name, post in (("instagram", post_instagram), ("facebook", post_facebook)):
        if name in state.get(item.name, {}):
            print(f"{name}: already posted, skipping")
            continue
        try:
            post_id = post(item, caption, token)
        except (RuntimeError, requests.RequestException) as error:
            print(f"{name}: FAILED - {error}")
            failed = True
            continue
        state.setdefault(item.name, {})[name] = post_id
        STATE.write_text(json.dumps(state, indent=2))
        print(f"{name}: posted ({post_id})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
