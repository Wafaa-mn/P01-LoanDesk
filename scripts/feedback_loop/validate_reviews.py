import csv

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

reviews = read_csv("output/reviews.csv")
cases = read_csv("output/cases.csv")
flags = read_csv("output/flags.csv")

review_ids = [r["CaseID"] for r in reviews]
case_ids = [r["CaseID"] for r in cases]

assert len(reviews) == 33, "Expected 33 reviews"
assert len(set(review_ids)) == 33, "Duplicate CaseIDs found"
assert set(review_ids) == set(case_ids), "Review cases do not match cases.csv"

flag_codes = {}
for flag in flags:
    flag_codes.setdefault(flag["RecordID"], set()).add(flag["ReasonCode"])

for review in reviews:
    case_id = review["CaseID"]
    confirmed = set(filter(None, review["ConfirmedCodes"].split(";")))

    assert confirmed.issubset(flag_codes.get(case_id, set())), (
        f"Invalid confirmed code for {case_id}"
    )

    expected = "Confirmed" if confirmed else "FalsePositive"
    assert review["ReviewDecision"] == expected, (
        f"Incorrect decision for {case_id}"
    )

print("VALIDATION PASSED")
print("Reviews:", len(reviews))
print("Unique cases:", len(set(review_ids)))
print("All cases matched:", len(set(review_ids)) == len(case_ids))
print("Confirmed codes match original flags: YES")
print("Review decisions consistent: YES")
