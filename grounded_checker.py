"""Small, dependency-free heuristic checker for answer grounding."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path


_WORD_RE = re.compile(r"[a-z]+|\d+(?:\.\d+)?")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|[\r\n]+")
_NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
_UNIT_RE = re.compile(
    r"\b(?:%|percent|years?|months?|days?|hours?|minutes?|seconds?|"
    r"kg|g|mg|km|miles?|meters?|cm|mm|dollars?|usd|eur|gb|mb)\b",
    re.IGNORECASE,
)
_NEGATIONS = {"no", "not", "never", "neither", "without", "cannot", "cant", "n't"}
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "with", "will",
}


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_RE.split(text or "") if part.strip()]


def _claims(text: str) -> list[str]:
    claims = []
    for sentence in _sentences(text):
        # Split simple compound assertions while preserving ordinary conjunctions.
        parts = re.split(r"\s+(?:but|whereas|while)\s+|;\s*", sentence, flags=re.IGNORECASE)
        claims.extend(part.strip(" ,") for part in parts if part.strip(" ,"))
    return claims


def _tokens(text: str) -> list[str]:
    return [token for token in _WORD_RE.findall(text.lower()) if token not in _STOP_WORDS]


def _coverage_and_similarity(claim: str, evidence: str) -> tuple[float, float]:
    claim_counts, evidence_counts = Counter(_tokens(claim)), Counter(_tokens(evidence))
    if not claim_counts or not evidence_counts:
        return 0.0, 0.0
    overlap = sum(min(count, evidence_counts[token]) for token, count in claim_counts.items())
    coverage = overlap / sum(claim_counts.values())
    similarity = overlap / (sum(claim_counts.values()) + sum(evidence_counts.values()) - overlap)
    return coverage, similarity


def _numbers(text: str) -> list[str]:
    return [str(float(number)).rstrip("0").rstrip(".") if "." in number else number
            for number in _NUMBER_RE.findall(text)]


def _units(text: str) -> list[str]:
    return [unit.lower() for unit in _UNIT_RE.findall(text)]


def _has_negation(text: str) -> bool:
    tokens = set(_tokens(text))
    return bool(tokens & (_NEGATIONS - {"n't"})) or bool(re.search(r"\b\w+n['’]t\b", text.lower()))


def _clear_conflict(claim: str, evidence: str) -> str | None:
    claim_numbers, evidence_numbers = _numbers(claim), _numbers(evidence)
    if claim_numbers and evidence_numbers and claim_numbers != evidence_numbers:
        # A differing number is decisive only when both statements otherwise align well.
        coverage, similarity = _coverage_and_similarity(claim, evidence)
        if coverage >= 0.65 and similarity >= 0.35:
            return "The claim gives a different number from the matching reference statement."

    claim_units, evidence_units = _units(claim), _units(evidence)
    if claim_units and evidence_units and claim_units != evidence_units:
        coverage, similarity = _coverage_and_similarity(claim, evidence)
        if coverage >= 0.65 and similarity >= 0.35:
            return "The claim gives a different unit from the matching reference statement."

    coverage, similarity = _coverage_and_similarity(claim, evidence)
    if (_has_negation(claim) != _has_negation(evidence)
            and coverage >= 0.65 and similarity >= 0.35):
        return "The claim reverses the reference statement with negation."
    return None


def check_grounding(reference: str, answer: str) -> list[dict[str, str]]:
    """Assess answer claims against reference text using conservative heuristics.

    Each result contains ``claim``, ``verdict``, ``evidence``, and ``reason``.
    """
    reference_sentences = _sentences(reference)
    results = []
    for claim in _claims(answer):
        candidates = []
        for sentence in reference_sentences:
            coverage, similarity = _coverage_and_similarity(claim, sentence)
            candidates.append((coverage, similarity, sentence))
        if not candidates:
            results.append({
                "claim": claim,
                "verdict": "UNSUPPORTED",
                "evidence": "",
                "reason": "The reference is empty, so there is no evidence to assess this claim.",
            })
            continue

        coverage, similarity, evidence = max(candidates, key=lambda item: (item[0], item[1]))
        conflict = _clear_conflict(claim, evidence)
        if conflict:
            verdict, reason = "CONTRADICTED", conflict
        elif coverage == 1.0 and similarity >= 0.4:
            verdict, reason = "SUPPORTED", "The reference covers the claim's key terms and details."
        else:
            verdict, reason = "UNSUPPORTED", "The reference does not provide enough matching evidence for this claim."
        results.append({"claim": claim, "verdict": verdict, "evidence": evidence, "reason": reason})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Check answer claims against reference text.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--case", type=Path, help="JSON file with reference and answer fields")
    source.add_argument("--reference", help="Reference policy text")
    parser.add_argument("--answer", help="Answer text to check")
    args = parser.parse_args()

    if args.case:
        with args.case.open(encoding="utf-8") as case_file:
            case = json.load(case_file)
        reference, answer = case["reference"], case["answer"]
    else:
        if args.answer is None:
            parser.error("--answer is required when using --reference")
        reference, answer = args.reference, args.answer

    print(json.dumps(check_grounding(reference, answer), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
