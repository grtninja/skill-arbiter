#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

FIXTURES = {
    "crawler_rights_candidate": {
        "source_identity": "https://blog.modelcontextprotocol.io/archives/",
        "source_access_class": "official_blog_archive",
        "rights_context": "public_reference_only",
        "crawler_policy_segmentation": "index_and_excerpt_only",
        "prompt_cache_privacy": "candidate_review_required",
        "provenance_class": "candidate_evidence",
        "c2pa_support_only": True,
        "benchmark_import_only": True,
        "candidate_only": True,
        "runtime_adoption_allowed": False,
        "public_export_allowed": False,
        "notes": "Archive/blog sources are candidate evidence only until owner compatibility review exists."
    }
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a Web Intel source-rights intake packet.")
    parser.add_argument("--fixture", choices=sorted(FIXTURES), required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(FIXTURES[args.fixture], indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
