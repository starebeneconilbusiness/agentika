#!/usr/bin/env python3
"""
Higgsfield AI video generation skill for agentika.
Generates cinematic AI video clips from text prompts or images.

Usage:
  python higgsfield.py generate --prompt "..." --output video.mp4
  python higgsfield.py img2video --image path/to/image.jpg --prompt "..." --output video.mp4
"""

import argparse
import json
import os
import sys
import time

import httpx

API_BASE = "https://api.higgsfield.ai/v1"
POLL_INTERVAL = 5
MAX_WAIT = 300


def get_headers() -> dict:
    api_key = os.environ.get("HIGGSFIELD_API_KEY")
    if not api_key:
        print(json.dumps({"success": False, "error": "HIGGSFIELD_API_KEY not set"}))
        sys.exit(1)
    return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}


def poll_job(client: httpx.Client, job_id: str) -> dict:
    elapsed = 0
    while elapsed < MAX_WAIT:
        resp = client.get(f"{API_BASE}/api/jobs/{job_id}", headers=get_headers())
        resp.raise_for_status()
        data = resp.json()
        status = data.get("status", "")
        if status == "completed":
            return data
        if status == "failed":
            raise RuntimeError(f"Job {job_id} failed: {data.get('error', 'unknown')}")
        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
    raise TimeoutError(f"Job {job_id} timed out after {MAX_WAIT}s")


def download_video(url: str, output_path: str) -> None:
    with httpx.stream("GET", url) as resp:
        resp.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=8192):
                f.write(chunk)


def cmd_generate(args) -> None:
    payload = {
        "prompt": args.prompt,
        "duration": getattr(args, "duration", 5),
        "aspect_ratio": getattr(args, "aspect_ratio", "9:16"),
    }
    with httpx.Client(timeout=30) as client:
        resp = client.post(
            f"{API_BASE}/api/text-to-video",
            headers=get_headers(),
            json=payload,
        )
        resp.raise_for_status()
        job_id = resp.json()["job_id"]
        result = poll_job(client, job_id)
        video_url = result["output_url"]
        download_video(video_url, args.output)
    print(json.dumps({"success": True, "path": args.output, "job_id": job_id}))


def cmd_img2video(args) -> None:
    with open(args.image, "rb") as img_file:
        image_data = img_file.read()

    with httpx.Client(timeout=30) as client:
        upload_resp = client.post(
            f"{API_BASE}/api/upload",
            headers={"Authorization": f"Bearer {os.environ['HIGGSFIELD_API_KEY']}"},
            files={"file": (os.path.basename(args.image), image_data)},
        )
        upload_resp.raise_for_status()
        image_url = upload_resp.json()["url"]

        payload = {
            "image_url": image_url,
            "prompt": getattr(args, "prompt", ""),
            "duration": getattr(args, "duration", 5),
        }
        resp = client.post(
            f"{API_BASE}/api/image-to-video",
            headers=get_headers(),
            json=payload,
        )
        resp.raise_for_status()
        job_id = resp.json()["job_id"]
        result = poll_job(client, job_id)
        video_url = result["output_url"]
        download_video(video_url, args.output)

    print(json.dumps({"success": True, "path": args.output, "job_id": job_id}))


def main():
    parser = argparse.ArgumentParser(description="Higgsfield AI video generation")
    subparsers = parser.add_subparsers(dest="command")

    gen = subparsers.add_parser("generate", help="Text-to-video generation")
    gen.add_argument("--prompt", required=True)
    gen.add_argument("--output", required=True)
    gen.add_argument("--duration", type=int, default=5)
    gen.add_argument("--aspect-ratio", default="9:16")

    i2v = subparsers.add_parser("img2video", help="Image-to-video generation")
    i2v.add_argument("--image", required=True)
    i2v.add_argument("--prompt", default="")
    i2v.add_argument("--output", required=True)
    i2v.add_argument("--duration", type=int, default=5)

    args = parser.parse_args()

    if args.command == "generate":
        cmd_generate(args)
    elif args.command == "img2video":
        cmd_img2video(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
