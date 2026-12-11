#!/usr/bin/env python3
"""Full-visual status writer: reuse the existing independent canonical check.

write_current() builds the projection and independently validates all current
sources before writing. A second CLI process previously recomputed Deep Lite
metrics yet again. Within this immutable checkout, read back the exact
validated serialization and independently check all source bindings and HEAD.
Do not cache a validation verdict or skip any checks inside write_current().
The standalone --validate-current command remains unchanged for other callers.
"""
import json
import subprocess

import build_site_status as status


def write_verified_current():
    doc = status.write_current()
    expected = (json.dumps(doc, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    actual = status.OUT.read_bytes()
    if actual != expected:
        raise RuntimeError('site status persisted bytes differ from validated document')
    if status.source_bindings() != doc['source_bindings']:
        raise RuntimeError('site status source binding changed after validated write')
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if head != doc['source_snapshot_parent_commit_sha']:
        raise RuntimeError('site status checkout changed after validated write')
    print(
        'SITE_STATUS=VALID_CURRENT '
        f"generated={doc['generated_at_utc']} "
        f"deep_completed={(doc.get('processing_status') or {}).get('deep_authoritative_completed_count')} "
        'verification=exact_validated_bytes_and_current_bindings'
    )
    return doc


if __name__ == '__main__':
    write_verified_current()
