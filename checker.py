"""Check short English support answers against a reference policy."""

import argparse
import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from difflib import get_close_matches


JOIN = re.compile(r",?\s+(?:and|but)\s+", re.I)
VERB = re.compile(
    r"\b(?:is|are|can|cannot|may|must|will|has|have|bring|needs?|pays?|"
    r"costs?|takes?|includes?|offers?|provides?|delivers?|ships?|requires?)\b",
    re.I,
)
CONDITION = re.compile(r"\b(if|unless|when|only|except|provided)\b", re.I)
TOKEN = re.compile(r"\d+(?:\.\d+)?|\.\d+|[^\W\d_]+|[%$€£+<>=≤≥-]")
NUMBER_WORDS = {
    word: str(n) for n, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}
NUMBER_WORDS.update({"fourteen": "14", "thirty": "30", "sixty": "60", "ninety": "90"})
Tokens = tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    claim: str
    verdict: str
    reason: str
    evidence: str | None = None


@dataclass
class Report:
    claims: list[Finding]
    missing: list[str]


def split_clauses(sentence: str) -> list[str]:
    # A condition may govern both clauses. Keep them together if in doubt.
    if CONDITION.search(sentence):
        return [sentence]

    # Look on both sides so "drills and saws are free" stays intact.
    parts = JOIN.split(sentence)
    clauses = [parts[0]]
    for join, part in zip(JOIN.finditer(sentence), parts[1:]):
        verb = VERB.search(part)
        if VERB.search(clauses[-1]) and verb and verb.start() > 0:
            clauses.append(part)
        else:
            clauses[-1] += join.group() + part
    return clauses


def split_claims(text: str) -> list[str]:
    claims = []
    for sentence in re.split(r"(?<=[.!?])\s+|[;\n]+", text):
        if re.search(r"\w", sentence):
            claims.extend(split_clauses(sentence.strip()))
    return claims


def normalize(text: str) -> Tokens:
    text = text.casefold().replace("’", "'")
    text = re.sub(r"\b(?:can't|cannot)\b", "can not", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = text.replace("n't", " not")
    text = re.sub(r"\b(you|members|customers) may\b", r"\1 can", text)
    text = re.sub(r"\bworking days\b", "business days", text)
    text = re.sub(r"\b(?:free of charge|at no (?:cost|charge))\b", "free", text)

    words = []
    for word in TOKEN.findall(text):
        if word.startswith("."):
            word = "0" + word
        if "." in word:  # Compare $5.00 and $5 without rounding prices.
            word = word.rstrip("0").rstrip(".")
        words.append(NUMBER_WORDS.get(word, word))
    return tuple(words)


def conflict(claim: Tokens, fact: Tokens) -> str | None:
    """Only flag a conflict when the surrounding words agree."""
    if {claim.count("not"), fact.count("not")} == {0, 1}:
        negative, positive = (claim, fact) if "not" in claim else (fact, claim)
        if tuple(w for w in negative if w != "not") == positive:
            return "The policy says the opposite."

    if len(claim) == len(fact) and "not" not in fact:
        changes = [(a, b) for a, b in zip(claim, fact) if a != b]
        if len(changes) == 1:
            given, expected = changes[0]
            if given[0].isdigit() and expected[0].isdigit():
                return f"Expected {expected} but found {given}."
    return None


def assess(claim: str, policy: dict[Tokens, str]) -> Finding:
    words = normalize(claim)
    if words in policy:
        return Finding(claim, "supported", "Matches the policy.", policy[words])

    for fact, quote in policy.items():
        reason = conflict(words, fact)
        if reason:
            return Finding(claim, "contradicted", reason, quote)

    # Similarity selects a quote for review. It never decides support.
    for fact, quote in policy.items():
        if len(words) >= 3 and fact[:len(words)] == words:
            return Finding(claim, "unsupported", "The policy statement continues.", quote)
    nearest = get_close_matches(words, policy, n=1, cutoff=0.7)
    if nearest:
        reason = "Similar wording, but the full claim could not be verified."
        return Finding(claim, "unsupported", reason, policy[nearest[0]])
    return Finding(claim, "unsupported", "No matching policy statement.")


def check(reference: str, answer: str, *, required: Iterable[int] = ()) -> Report:
    """Required numbers refer to policy facts after splitting, starting at 1."""
    quotes = split_claims(reference)
    policy = {normalize(quote): quote for quote in quotes}
    numbers = sorted(set(required))
    if any(i < 1 or i > len(quotes) for i in numbers):
        raise ValueError(f"Required fact out of range. The policy has {len(quotes)} facts.")

    findings = [assess(claim, policy) for claim in split_claims(answer)]
    covered = {normalize(f.claim) for f in findings if f.verdict == "supported"}
    required_quotes = (quotes[i - 1] for i in numbers)
    missing = [quote for quote in required_quotes if normalize(quote) not in covered]
    return Report(findings, missing)


def display(report: Report) -> None:
    for finding in report.claims:
        print(f"  [{finding.verdict}] {finding.claim}")
        if finding.evidence:
            print(f"    Policy: {finding.evidence}")
        if finding.verdict != "supported":
            print(f"    {finding.reason}")
    if not report.claims:
        print("  No claims found.")
    for fact in report.missing:
        print(f"  [missing] {fact}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="policy text")
    parser.add_argument("answer", help="answer text")
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    parser.add_argument(
        "--require", type=int, action="append", default=[], metavar="N",
        help="flag omitted policy fact N (1-based, repeatable)",
    )
    args = parser.parse_args()
    try:
        report = check(args.reference, args.answer, required=args.require)
    except ValueError as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
    else:
        display(report)


if __name__ == "__main__":
    main()
