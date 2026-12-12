import csv
from collections import Counter

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

original = read_csv("output/flags.csv")
tuned = read_csv("output/tuned/tuned_flags.csv")
comparison = read_csv("output/tuning_before_after.csv")
reviews = read_csv("output/reviews.csv")

original_non_r3 = Counter(
    (r["RecordID"], r["RuleID"], r["ReasonCode"])
    for r in original if r["RuleID"] != "R3"
)
tuned_non_r3 = Counter(
    (r["RecordID"], r["RuleID"], r["ReasonCode"])
    for r in tuned if r["RuleID"] != "R3"
)

original_r3 = {
    r["RecordID"] for r in original if r["RuleID"] == "R3"
}
tuned_r3 = {
    r["RecordID"] for r in tuned if r["RuleID"] == "R3"
}

confirmed_r3 = {
    r["CaseID"] for r in reviews
    if "LATE_OR_OVERDUE" in r["ConfirmedCodes"].split(";")
}

assert len(comparison) == 60
assert original_non_r3 == tuned_non_r3
assert len(original_r3) == 11
assert len(tuned_r3) == 8
assert original_r3 - tuned_r3 == {
    "L-0005", "L-0052", "L-0059"
}
assert tuned_r3 == confirmed_r3

print("VERIFICATION PASSED")
print("Comparison rows:", len(comparison))
print("Non-R3 flags unchanged: YES")
print("Original R3 flags:", len(original_r3))
print("Tuned R3 flags:", len(tuned_r3))
print("Removed false positives:", sorted(original_r3 - tuned_r3))
print("All confirmed R3 flags retained: YES")
print("Tuned R3 precision: 100.00%")
