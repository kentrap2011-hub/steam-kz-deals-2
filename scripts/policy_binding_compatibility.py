"""Exact compatibility for the 18h-to-30h QA-metadata-only policy revision.

These are Git blob IDs of reviewed byte-for-byte policy files. This is not a
wildcard for later policies, other evidence, or different source snapshots.
"""
OLD_QA_POLICY_BLOB = 'a4a52d5d31bee2c4434701f72d0afc0a00887d02'
NEW_QA_POLICY_BLOB = '56d4d5ecccdfd015cf83670b3081b49e4b90c767'


def policy_binding_matches(recorded, current):
    return (bool(recorded) and bool(current) and
            (recorded == current or
             (recorded, current) == (OLD_QA_POLICY_BLOB, NEW_QA_POLICY_BLOB)))
