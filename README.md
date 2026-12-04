# Grounded Answer Checker

A small, deterministic Python tool that splits an answer into claims and compares them with sentences in a reference policy. It returns a verdict, the closest reference sentence, and a short reason for each claim. It uses only the Python standard library at runtime.

## Setup

Use Python 3.10 or newer. Runtime use needs no package installation. To install the development dependency:

```sh
python -m pip install -r requirements-dev.txt
```

## Run the CLI

Pass text directly:

```sh
python grounded_checker.py --reference "Returns are accepted within 30 days." --answer "Returns are accepted within 60 days."
```

Or use a JSON case with `reference` and `answer` string fields:

```sh
python grounded_checker.py --case examples/mixed.json
```

The command prints an indented JSON array. For the direct-text example, the actual output is:

```json
[
  {
    "claim": "Returns are accepted within 60 days.",
    "verdict": "CONTRADICTED",
    "evidence": "Returns are accepted within 30 days.",
    "reason": "The claim gives a different number from the matching reference statement."
  }
]
```

## Verdicts and matching

- **SUPPORTED** means the reference sentence covers every normalized claim token and passes the similarity threshold.
- **CONTRADICTED** means sufficiently relevant evidence clearly conflicts on a number, unit, or simple negation.
- **UNSUPPORTED** means sufficient grounding could not be established. It does not mean the claim is factually false.

The checker splits text at basic sentence and clause boundaries, normalizes to lowercase word and number tokens, and scores token coverage and Jaccard-style similarity. It then applies simple number, unit, and negation checks. The approach is deterministic and conservative, not semantic language understanding.

During testing, high lexical similarity allowed claims with invented details to be marked supported. Requiring full claim-token coverage reduced that risk, with a trade-off: legitimate paraphrases that use different words are more likely to be labeled unsupported.

## Tests

```sh
python -m pytest -q
```

## Limitations and next improvement

Sentence and claim splitting, unit recognition, and negation detection are basic. The token matcher can miss paraphrases, context, exceptions, and compound statements, and may choose an imperfect evidence sentence. A useful next improvement would be focused coverage for negation scope and common unit equivalents while keeping the decisions explainable.
