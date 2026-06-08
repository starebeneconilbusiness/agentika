#!/usr/bin/env python3
"""
Suno AI music generation skill for agentika.
Generates original background music from text prompts.

Usage:
  python suno.py generate --prompt "Upbeat background music for a bakery reel" --output music.mp3
"""

import argparse
import json
import os
import sys
import time

import httpx

API_BASE = "https://api.sunoaiapi.com/api/v1"
POLL_INTERVAL = 5
MAX_WAIT = 300


def get_headers() -> dict:
    api_key = os.environ.get("SUNO_API_KEY")
    if not api_key:
        print(json.dumps({"success": False, "error": "SUNO_API_KEY not set"}))
        sys.exit(1)
    return {"api-key": api_key, "Content-Type": "application/json"}


def poll_status(client: httpx.Client, song_ids: list[str]) -> list[dict]:
    ids_param = ",".join(song_ids)
    elapsed = 0
    while elapsed < MAX_WAIT:
        resp = client.get(
            f"{API_BASE}/gateway/feed/{ids_param}",
            headers=get_headers(),
        )
        resp.raise_for_status()
        songs = resp.json()
        if all(s.get("status") == "complete" for s in songs):
            return songs
        failed = [s for s in songs if s.get("status") == "error"]
        if failed:
            raise RuntimeError(f"Song generation failed: {failed[0].get('meta_data', {})}")
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
    raise TimeoutError(f"Song generation timed out after {MAX_WAIT}s")


def download_audio(url: str, output_path: str) -> None:
    with httpx.stream("GET", url) as resp:
        resp.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=8192):
                f.write(chunk)


def cmd_generate(args) -> None:
    payload = {
        "gpt_description_prompt": args.prompt,
        "mv": "chirp-v3-5",
        "title": getattr(args, "title", "agentika track"),
        "tags": getattr(args, "tags", "background music"),
    }

    with httpx.Client(timeout=30) as client:
        resp = client.post(
            f"{API_BASE}/gateway/generate/gpt_desc",
            headers=get_headers(),
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()
        song_ids = [item["song_id"] for item in data.get("data", [])]

        if not song_ids:
            print(json.dumps({"success": False, "error": "No song IDs returned"}))
            sys.exit(1)

        songs = poll_status(client, song_ids)
        audio_url = songs[0]["audio_url"]
        download_audio(audio_url, args.output)

    print(json.dumps({
        "success": True,
        "path": args.output,
        "song_id": song_ids[0],
        "title": songs[0].get("title", ""),
    }))


def main():
    parser = argparse.ArgumentParser(description="Suno AI music generation")
    subparsers = parser.add_subparsers(dest="command")

    gen = subparsers.add_parser("generate", help="Generate music from a text prompt")
    gen.add_argument("--prompt", required=True, help="Description of the music to generate")
    gen.add_argument("--output", required=True, help="Output mp3 file path")
    gen.add_argument("--title", default="agentika track", help="Track title")
    gen.add_argument("--tags", default="background music", help="Style tags")

    args = parser.parse_args()

    if args.command == "generate":
        cmd_generate(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
