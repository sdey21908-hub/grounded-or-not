# Grounded or not?

A tool library lets you renew hand tools once. A support reply repeats that rule
and adds a renewal fee. Which part can a customer rely on?

Run the examples with Python 3.10 or newer. Everything runs locally with the
standard library.

```sh
python3 examples.py
```

The mixed example gives this result for “You can renew hand tools once, but you
must pay a renewal fee.”

```text
  [supported] You can renew hand tools once
    Policy: You can renew hand tools once.
  [unsupported] you must pay a renewal fee.
    No matching policy statement.
```

The fee might exist. The policy doesn't say either way. By contrast, a claim
that power tools can be renewed directly contradicts the policy.

## Check your own text

Pass the policy first and the answer second.

```sh
python3 checker.py 'Pickup is free. Delivery costs $5.' 'Pickup is free and delivery costs $8.'
```

Add `--json` for structured output. If a particular reply must include a fact,
use `--require N` for its position in the policy after splitting, starting at 1.
Repeat the flag for multiple facts. By default, nothing is required.

```sh
python3 checker.py 'Pickup is free. Bring your ID.' 'Pickup is free.' --require 2
```

This flags “Bring your ID.” as missing. The caller decides which facts matter
because a customer asking about a fee may have no reason to ask about ID.

You can also import `check(reference, answer, required=[2])` from
[`checker.py`](checker.py). It returns a report with `claims` and `missing`.

## How it decides

The checker splits both texts at sentence endings, newlines and semicolons. It
also splits simple clauses joined by “and” or “but”. It keeps sentences with
words like “if” together so a condition isn't accidentally dropped.

- **Supported** means the ordered tokens match a policy statement after a few
  rewrites, such as “you may” to “you can”, “seven” to “7” and “$5.00” to “$5”.
- **Contradicted** means the wording matches except for a negation or one
  changed number. An exact match anywhere in the policy takes priority.
- **Unsupported** covers everything else, including off-topic claims. A similar
  policy quote can help a reviewer spot a missing condition. Similarity alone
  never earns a supported verdict.

## Tests

```sh
python3 -m unittest -v
```

The tests run the [sample answers](examples.py) and check cases where a small
edit changes the meaning, including a reversed comparison and a dropped condition.

## Where it gets things wrong

“Bring your ID” and “Show identification at pickup” can express the same rule,
but the checker misses that paraphrase. It can also overstate a conflict.
“Delivery takes up to 3 days” and “Delivery takes up to 5 days” can both be true.

I'd tackle the second problem first. I'd separate exact amounts from upper and
lower bounds, then test each kind of comparison before calling it a contradiction.
