import re
from math import isfinite


def chart_kind(question):
    if not re.search(r"\b(chart|graph|plot|visuali[sz]e)\b", question, re.I):
        return None
    for kind in ("pie", "line", "bar"):
        if re.search(rf"\b{kind}\b", question, re.I):
            return kind
    return "bar"


def chart_from_result(kind, question, answer):
    if not kind or not answer.get("sources") or not answer.get("rows"):
        return None
    columns, rows = answer["columns"], answer["rows"]
    label_index = next((i for i, label in enumerate(columns) if label.casefold().endswith("_name")), 0)
    def numeric(value):
        if type(value) in (int, float):
            return value if isfinite(value) else None
        if isinstance(value, str) and re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", value.strip()):
            number = float(value)
            return number if isfinite(number) else None
        return None
    if len(rows) > 30 or answer.get("truncated"):
        return None
    for measure in reversed(range(1, len(columns))):
        if measure == label_index:
            continue
        values = [numeric(row[measure]) for row in rows]
        if all(value is not None for value in values):
            break
    else:
        return None
    points = [[str(row[label_index]), value] for row, value in zip(rows, values)]
    if kind == "pie" and (min(value for _, value in points) < 0 or not sum(value for _, value in points)):
        return None
    return {"kind": kind, "title": question, "x": columns[label_index], "y": columns[measure], "points": points}


def grounded_return_fee(question, answer, evidence):
    if not re.search(r"\bif\s+it\s+were\b", question, re.I):
        return None
    elapsed = re.search(r"\b(\d+)\s+days?\s+after delivery\b", question, re.I)
    tier_index = next((i for i, column in enumerate(answer["columns"])
                       if column.lower() in {"loyalty_tier", "membership_tier", "tier"}), None)
    if not elapsed or tier_index is None:
        return None
    tiers = {str(row[tier_index]) for row in answer["rows"] if row[tier_index]}
    if len(tiers) != 1:
        return None
    tier = next(iter(tiers))
    columns = [name.casefold() for name in answer["columns"]]
    if "category" not in columns:
        return None
    category_index = columns.index("category")
    terms = {word.rstrip("s") for word in re.findall(r"[a-z]{4,}", question.casefold())}
    categories = {str(row[category_index]).casefold() for row in answer["rows"]}
    matches = [category for category in categories
               if any(category.rstrip("s").endswith(word) for word in terms)]
    if len(matches) != 1:
        return None
    pattern = re.compile(
        rf"\b{re.escape(matches[0])}\s+may be returned within (\d+) days? of delivery[^.!?]*[.!?]?",
        re.I
    )
    windows = [(source, match) for source in evidence.values()
               if (match := pattern.search(source["text"]))]
    if len({source["family"] for source, _ in windows}) != 1:
        return None
    policy, window = max(windows, key=lambda pair: pair[0]["date"] or "")
    date, days = policy["date"], int(window[1])
    quote = window[0]
    window_claim = {"text": quote, "quote": quote, "filename": policy["filename"],
                    "date": date, "location": policy["location"]}
    for source in evidence.values():
        if source["date"] != date or source["family"] != policy["family"] or "fee" not in source["location"].casefold():
            continue
        match = re.search(r"[^.!?]*\bfee is waived for\s+" + re.escape(tier) + r"\b[^.!?]*[.!?]?",
                          source["text"], re.I)
        if not match:
            continue
        quote = match.group().strip()
        claim = {"text": quote, "quote": quote, "filename": source["filename"],
                 "date": source["date"], "location": source["location"]}
        elapsed_days = int(elapsed.group(1))
        if elapsed_days <= days:
            return None
        conclusion = (f"The return is outside the {days}-day window because {elapsed_days} days have elapsed. "
                      f"If the return were within the window, the fee would be waived for this {tier} member.")
        return conclusion, [window_claim, claim]
    return None

def recorded_in_store_activity(answer):
    """Use explicit physical-channel counts when interpreting a closure notice."""
    columns = [name.casefold() for name in answer["columns"]]
    if "channel" not in columns:
        return None
    counts = [index for index, column in enumerate(columns)
              if column in {"count", "orders", "order_count", "order_ct", "total_orders"}]
    if len(counts) != 1:
        return None
    channel_index = columns.index("channel")
    count_index = counts[0]
    in_store = [row[count_index] for row in answer["rows"]
                if str(row[channel_index]).casefold().replace("-", " ") == "in store"]
    if not in_store or any(type(value) is not int or value < 0 for value in in_store):
        return None
    count = sum(in_store)
    if count == 0:
        return None
    noun = "order" if count == 1 else "orders"
    return (f"The order data conflicts with the closure notice. The query found {count} in-store "
            f"{noun} in the period. Online orders alone do not establish physical store activity.")
