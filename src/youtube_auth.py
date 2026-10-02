"""Mint a new YouTube refresh token with upload + analytics scopes (run on your own computer).

    python3 -m src.youtube_auth                      # prints the token and where to paste it
    python3 -m src.youtube_auth --set-github-secret  # writes it straight into the GitHub secret instead

Client ID/secret come from YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET, or from a local
client_secret*.json downloaded from Google Cloud (git-ignored; never commit it).
A refresh token's scopes are fixed when you consent, so adding analytics needs this one re-consent.
"""

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from typing import Dict, Optional

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
REPO = "SAI-TARUN-REDDY-ATLA/contentpilot"
ENVIRONMENT = "youtube-production"


def client_config(env: Optional[Dict[str, str]] = None, search_dir: str = ".") -> Dict:
    env = os.environ if env is None else env
    cid, secret = env.get("YOUTUBE_CLIENT_ID"), env.get("YOUTUBE_CLIENT_SECRET")
    if cid and secret:
        return {"installed": {"client_id": cid, "client_secret": secret,
                              "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                              "token_uri": "https://oauth2.googleapis.com/token"}}
    for path in sorted(glob.glob(os.path.join(search_dir, "client_secret*.json"))):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if "installed" in data:
            return data
        raise SystemExit(f"{path} is not a 'Desktop app' OAuth client; create one of type Desktop app.")
    raise SystemExit("Set YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET, or put client_secret.json in this folder.")


def mint_refresh_token(config: Dict) -> str:
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise SystemExit("Missing dependency: pip install google-auth-oauthlib")
    flow = InstalledAppFlow.from_client_config(config, scopes=SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent",
                                  authorization_prompt_message="Opening your browser. Pick the channel that uploads, then allow all permissions.\n")
    granted = set(creds.scopes or [])
    missing = [s for s in SCOPES if s not in granted]
    if missing:
        raise SystemExit("Not all permissions were granted (tick every box): " + ", ".join(missing))
    if not creds.refresh_token:
        raise SystemExit("Google returned no refresh token; run again (consent is forced, so retrying normally fixes it).")
    return creds.refresh_token


def main() -> None:
    parser = argparse.ArgumentParser(description="Re-authorize YouTube with upload + analytics scopes")
    parser.add_argument("--set-github-secret", action="store_true",
                        help=f"store the token as YOUTUBE_REFRESH_TOKEN in the {ENVIRONMENT} environment via gh")
    args = parser.parse_args()
    token = mint_refresh_token(client_config())
    if args.set_github_secret:
        if not shutil.which("gh"):
            raise SystemExit("gh (GitHub CLI) not found; run without --set-github-secret and paste the token instead.")
        subprocess.run(["gh", "secret", "set", "YOUTUBE_REFRESH_TOKEN", "--env", ENVIRONMENT, "-R", REPO],
                       input=token, text=True, check=True)
        print(f"✅ Saved YOUTUBE_REFRESH_TOKEN to the '{ENVIRONMENT}' environment of {REPO}.")
        return
    print("\nNew refresh token (keep it secret):\n")
    print(token)
    print(f"\nPaste it into GitHub → {REPO} → Settings → Environments → {ENVIRONMENT} → "
          "secret YOUTUBE_REFRESH_TOKEN (replace the old value). Then clear this terminal.", file=sys.stderr)


if __name__ == "__main__":
    main()
