"""
One refresh from the command line - for a scheduler outside the API (AWS: an EventBridge Scheduler rule starts this as
an ECS task every night; it is the same job the admin console runs, with the same database lock, so a console job and
the scheduled one never overlap).

    python -m ingest.refresh            full refresh (discover, crawl, PDFs, dedup, chunk, embed, activate)
    python -m ingest.refresh reindex    rebuild from stored pages only
Exit code: 0 succeeded (also 'partial': the site blocked some requests, last good copies kept), 1 failed, 2 busy.
"""

import sys
import time


def main(argv=None) -> int:
    from api.admin import make_runner
    from api.jobs import PRESETS, JobBusy
    from core.config import load_settings
    args = sys.argv[1:] if argv is None else argv
    preset = args[0] if args else "full"
    if preset not in PRESETS or preset == "url":
        print(f"preset must be one of: {', '.join(p for p in PRESETS if p != 'url')}")
        return 1
    runner = make_runner(load_settings())
    try:
        job = runner.start(preset, requested_by="scheduler")
    except JobBusy as e:
        print(f"not started: {e}")
        return 2
    shown = 0
    while True:
        view = job.view(shown)
        for line in view["log"]:
            print(line, flush=True)
        shown = view["next"]
        if job.status not in ("queued", "running"):
            break
        time.sleep(2)
    print(f"refresh {preset}: {job.status}")
    return 0 if job.status in ("succeeded", "partial") else 1


if __name__ == "__main__":
    sys.exit(main())