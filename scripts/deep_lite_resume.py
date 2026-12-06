"""Local, append-only Deep Lite RESUME journal. No network or scoring authority."""
import argparse
import hashlib
import json
import math
import os
import re
from pathlib import Path

PLAN = "DEEP-LITE-RESUME-PLAN-V1"
EVENT = "DEEP-LITE-RESUME-CHECKPOINT-V1"
FIELDS = {"appid", "positives", "negatives", "nuances", "placement_reason",
          "fit_status", "higher_anchor_id", "lower_anchor_id"}
HEX = re.compile(r"[a-f0-9]{64}\Z")
EVENT_NAME = re.compile(r"checkpoint-([1-9][0-9]*)-([a-f0-9]{64})-([a-f0-9]{64})\.json\Z")
PLAN_NAME = re.compile(r"plan-([a-f0-9]{64})\.json\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(doc):
    return (json.dumps(doc, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=no_duplicates,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))


def hex64(s):
    return isinstance(s, str) and HEX.fullmatch(s) is not None


def write_once(path, raw):
    """Local only. The caller must confirm Library upload before advancing."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    created = not path.exists()
    if not created:
        require(path.read_bytes() == raw, "immutable local file collision")
    else:
        with path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    require(path.read_bytes() == raw, "local checkpoint readback mismatch")
    return {"path": str(path), "sha256": digest(raw), "bytes": len(raw), "created": created}


def validate_plan(plan):
    require(isinstance(plan, dict) and set(plan) == {
        "schema", "pin", "manifest_id", "submission_path", "profile_key",
        "calibration_key", "anchor_levels", "items"
    } and plan["schema"] == PLAN, "invalid resume plan")
    require(isinstance(plan["pin"], str) and re.fullmatch(r"[a-f0-9]{40}", plan["pin"])
            and all(hex64(plan[k]) for k in ("manifest_id", "profile_key", "calibration_key")),
            "invalid plan pin")
    require(plan["submission_path"] ==
            "data/ai_inbox/deep_lite/results/batch_" + plan["manifest_id"] + ".json",
            "invalid submission path")
    levels = plan["anchor_levels"]
    require(isinstance(levels, dict) and levels and all(
        isinstance(k, str) and k and type(v) in (float, int) and math.isfinite(v)
        and 0 <= v <= 56 for k, v in levels.items()), "invalid anchor levels")
    require(isinstance(plan["items"], list) and plan["items"], "empty plan")
    ids, keys, item_ids = set(), set(), set()
    for item in plan["items"]:
        require(isinstance(item, dict) and set(item) == {"appid", "item_id", "input_key", "title"}
                and isinstance(item["appid"], str) and re.fullmatch(r"[1-9][0-9]*", item["appid"])
                and hex64(item["item_id"]) and hex64(item["input_key"])
                and isinstance(item["title"], str) and item["title"].strip(), "invalid item")
        require(item["appid"] not in ids and item["input_key"] not in keys
                and item["item_id"] not in item_ids, "duplicate plan item")
        ids.add(item["appid"])
        keys.add(item["input_key"])
        item_ids.add(item["item_id"])
    return plan


def interval(row, levels):
    require(isinstance(row, dict) and set(row) == FIELDS, "wrong manual row fields")
    require(isinstance(row["appid"], str) and re.fullmatch(r"[1-9][0-9]*", row["appid"]),
            "invalid AppID")
    for field in ("positives", "negatives", "nuances"):
        values = row[field]
        require(isinstance(values, list) and len(values) <= 8 and all(
            isinstance(s, str) and s.strip() and len(s) <= 600 for s in values),
            "invalid qualitative section")
    require(isinstance(row["placement_reason"], str) and row["placement_reason"].strip()
            and len(row["placement_reason"]) <= 1200, "missing placement reason")
    require(row["fit_status"] in ("fit", "not_fit", "insufficient"), "invalid fit status")
    high, low = row["higher_anchor_id"], row["lower_anchor_id"]
    if row["fit_status"] != "fit":
        require(high is None and low is None, "non-fit has fabricated placement")
        return None
    require(row["positives"] and (high is not None or low is not None)
            and (high is None or isinstance(high, str) and high in levels)
            and (low is None or isinstance(low, str) and low in levels), "unknown anchor")
    hi = 56 if high is None else levels[high]
    lo = 0 if low is None else levels[low]
    require(hi > lo and not any(lo < score < hi for score in levels.values()),
            "non-adjacent or reversed anchor levels")
    return hi, lo


def insert(order, event, levels):
    """Only insert. Never re-score or move an earlier completed comparison."""
    span = interval(event["row"], levels)
    before = event["before_key"]
    if span is None:
        require(before is None, "non-fit has no ranked neighbor")
        return order + [event]
    same = [i for i, old in enumerate(order) if interval(old["row"], levels) == span]
    if before is not None:
        require(hex64(before), "invalid neighbor identity")
        matches = [i for i in same if order[i]["input_key"] == before]
        require(len(matches) == 1, "neighbor must belong to same interval")
        pos = matches[0]
    elif same:
        pos = same[-1] + 1
    else:
        pos = next((i for i, old in enumerate(order)
                    if interval(old["row"], levels) is None
                    or interval(old["row"], levels)[0] < span[0]), len(order))
    return order[:pos] + [event] + order[pos:]


def restore(folder):
    folder = Path(folder)
    plans, events, order, seen = {}, [], [], set()
    calibration = None
    for path in folder.glob("plan-*"):
        match = PLAN_NAME.fullmatch(path.name)
        raw = path.read_bytes()
        require(match and digest(raw) == match[1], "plan digest mismatch")
        plan = validate_plan(decode(raw))
        context = (plan["profile_key"], plan["calibration_key"], plan["anchor_levels"])
        require(calibration is None or context == calibration, "mixed calibration journal")
        calibration = context
        plans[match[1]] = plan
    for path in folder.glob("checkpoint-*"):
        match = EVENT_NAME.fullmatch(path.name)
        require(match, "invalid checkpoint filename")
        events.append((int(match[1]), match[2], match[3], path))
    previous = None
    for seq, key, sha, path in sorted(events):
        raw = path.read_bytes()
        require(digest(raw) == sha, "checkpoint digest mismatch")
        event = decode(raw)
        require(isinstance(event, dict) and set(event) == {
            "schema", "seq", "previous_sha", "plan_sha", "input_key", "before_key", "row"
        } and event["schema"] == EVENT and type(event["seq"]) is int
                and event["seq"] == seq and event["input_key"] == key
                and event["previous_sha"] == previous and key not in seen,
                "checkpoint identity, chain or fork mismatch")
        require(seq == len(order) + 1, "checkpoint sequence gap")
        plan = plans.get(event["plan_sha"])
        require(plan is not None, "checkpoint plan missing")
        item = next((x for x in plan["items"] if x["input_key"] == key), None)
        require(item is not None and event["row"].get("appid") == item["appid"],
                "checkpoint outside exact plan")
        order = insert(order, event, plan["anchor_levels"])
        seen.add(key)
        previous = sha
    return plans, order, previous


def add_plan(folder, plan):
    plan = validate_plan(plan)
    plans, _, _ = restore(folder)
    require(all((p["profile_key"], p["calibration_key"], p["anchor_levels"]) ==
                (plan["profile_key"], plan["calibration_key"], plan["anchor_levels"])
                for p in plans.values()), "new calibration needs a separate folder")
    # An unrelated main commit can move the pin without changing the exact work.
    # Preserve the already durable plan; never upload duplicate copies.
    material = {k: v for k, v in plan.items() if k != "pin"}
    for old_sha, old in plans.items():
        if old["manifest_id"] == plan["manifest_id"]:
            require({k: v for k, v in old.items() if k != "pin"} == material,
                    "same manifest with different plan material")
            return write_once(Path(folder) / ("plan-" + old_sha + ".json"), encode(old))
    raw = encode(plan)
    return write_once(Path(folder) / ("plan-" + digest(raw) + ".json"), raw)


def view(folder, plan_sha):
    plans, order, previous = restore(folder)
    require(plan_sha in plans, "unknown current plan")
    plan = plans[plan_sha]
    active = {i["input_key"]: i for i in plan["items"]}
    completed = {e["input_key"] for e in order}
    return {"plan": plan, "ranked": [{"input_key": e["input_key"], "row": e["row"],
                                    "active": e["input_key"] in active} for e in order],
            "pending": [i for i in plan["items"] if i["input_key"] not in completed],
            "previous_sha": previous}


def append(folder, plan_sha, row, before_key=None, reuse_from=None):
    v = view(folder, plan_sha)
    item = next((x for x in v["pending"] if x["appid"] == row.get("appid")), None)
    require(item is not None, "already completed or unassigned game")
    key = item["input_key"]
    if reuse_from is not None:
        archived_plans, archived, _ = restore(reuse_from)
        old_event = next((x for x in archived if x["input_key"] == key), None)
        old = old_event["row"] if old_event else None
        require(old is not None and all(row[k] == old[k] for k in
                ("appid", "positives", "negatives", "nuances", "fit_status")),
                "reuse must keep unchanged qualitative evidence and fit status")
    event = {"schema": EVENT, "seq": len(v["ranked"]) + 1,
             "previous_sha": v["previous_sha"], "plan_sha": plan_sha,
             "input_key": key, "before_key": before_key, "row": row}
    order = [{"input_key": x["input_key"], "row": x["row"]} for x in v["ranked"]]
    new_order = insert(order, event, v["plan"]["anchor_levels"])  # validate before writing
    if reuse_from is not None:
        source_plan = archived_plans[old_event["plan_sha"]]
        if source_plan["calibration_key"] == v["plan"]["calibration_key"]:
            require(source_plan["anchor_levels"] == v["plan"]["anchor_levels"]
                    and interval(old, source_plan["anchor_levels"]) ==
                    interval(row, v["plan"]["anchor_levels"]),
                    "unchanged calibration cannot change a restored interval")
            # A returning game from the same calibration must preserve every
            # old pairwise relation that still has both endpoints in this journal.
            prior_order = [x["input_key"] for x in archived]
            present = {x["input_key"] for x in new_order}
            prior_present = [x for x in prior_order if x in present]
            prior_set = set(prior_present)
            require([x["input_key"] for x in new_order if x["input_key"] in prior_set]
                    == prior_present, "restored relative order changed")
    raw = encode(event)
    path = Path(folder) / f"checkpoint-{event['seq']}-{key}-{digest(raw)}.json"
    out = write_once(path, raw)
    restore(folder)  # fail closed before Library upload
    return out


def render_batch(v):
    require(not v["pending"], "incomplete current cohort; keep checkpoints, do not submit")
    plan = v["plan"]
    rows = [e["row"] for e in v["ranked"] if e["active"]]
    require(len(rows) == len(plan["items"]), "incomplete current scope")
    # JSON, not JSONL: one exact row per line permits lossless Files paging.
    header = '{"contract":"DEEP-LITE-MANUAL-BATCH-V1","manifest_id":"' + plan["manifest_id"] + '","ranked_games":[\n'
    raw = (header + ",\n".join(encode(row).decode("utf-8").rstrip("\n") for row in rows)
           + "\n]}\n").encode("utf-8")
    require(decode(raw)["ranked_games"] == rows, "batch serialization mismatch")
    return raw, len(rows)


def batch(folder, plan_sha):
    v = view(folder, plan_sha)
    raw, count = render_batch(v)
    plan = v["plan"]
    out = write_once(Path(folder) / ("batch_" + plan["manifest_id"] + ".json"), raw)
    return {**out, "manifest_id": plan["manifest_id"], "rows": count,
            "submission_path": plan["submission_path"], "total_lines": count + 2}


def inspect_submission(folder):
    """Verify an exact saved batch against the recovered journal; no writes."""
    folder = Path(folder)
    plans, _, _ = restore(folder)
    batches = list(folder.glob("batch_*"))
    sent_path = folder / "sent.json"
    if not batches:
        require(not sent_path.exists(), "sent marker without durable batch")
        return {"status": "no_batch"}
    require(len(batches) == 1, "multiple saved batches in one active journal")
    path = batches[0]
    matches = [(sha, p) for sha, p in plans.items()
               if path.name == "batch_" + p["manifest_id"] + ".json"]
    require(len(matches) == 1, "saved batch has no unique exact plan")
    plan_sha, plan = matches[0]
    raw, count = render_batch(view(folder, plan_sha))
    require(path.read_bytes() == raw, "saved batch differs from recovered comparative order")
    meta = {"manifest_id": plan["manifest_id"], "path": str(path),
            "submission_path": plan["submission_path"], "sha256": digest(raw),
            "bytes": len(raw), "rows": count}
    sent = None
    if sent_path.exists():
        sent = decode(sent_path.read_bytes())
        require(isinstance(sent, dict) and set(sent) == {
            "schema", "path", "manifest_id", "commit", "sha256", "file_id", "rows"
        } and sent["schema"] == "DEEP-LITE-RESUME-SENT-V1"
                and sent["path"] == meta["submission_path"]
                and sent["manifest_id"] == meta["manifest_id"]
                and sent["sha256"] == meta["sha256"] and sent["rows"] == count
                and isinstance(sent["commit"], str) and re.fullmatch(r"[a-f0-9]{40}", sent["commit"])
                and isinstance(sent["file_id"], str) and sent["file_id"],
                "sent marker does not bind exact saved batch")
    return {"status": "saved_batch", "batch": meta, "original_plan": plan, "sent": sent}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "view", "append", "batch", "inspect"])
    parser.add_argument("folder")
    parser.add_argument("plan", nargs="?", help="plan JSON path for plan; verified SHA256 otherwise")
    parser.add_argument("--expected-sha")
    parser.add_argument("--row")
    parser.add_argument("--before")
    parser.add_argument("--reuse-from")
    args = parser.parse_args()
    if args.command == "plan":
        raw = Path(args.plan).read_bytes()
        require(hex64(args.expected_sha) and digest(raw) == args.expected_sha,
                "bridge plan transfer SHA256 mismatch")
        result = add_plan(args.folder, decode(raw))
    elif args.command == "view":
        result = view(args.folder, args.plan)
    elif args.command == "append":
        require(args.row, "row file required")
        result = append(args.folder, args.plan, decode(Path(args.row).read_bytes()),
                        args.before, args.reuse_from)
    elif args.command == "batch":
        result = batch(args.folder, args.plan)
    else:
        result = inspect_submission(args.folder)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
