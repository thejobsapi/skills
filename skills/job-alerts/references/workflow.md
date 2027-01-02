# Which ads appeared since yesterday?

Fictional example for practice.

Run `python3 scripts/diff.py assets/previous.json assets/current.json` here. ID 3 is new to this snapshot. ID 2 persists. ID 1 may have rotated out of the sample. Its absence cannot confirm a closure.

If the sample refresh changes during pagination, discard the incomplete run and keep the last complete checkpoint. Check the delivery ledger before preparing a repeat notification. These fixtures send nothing.

## Should an edited title trigger a new listing alert?

Review the [fictional input](cases/input.json). Run this offline from the skill folder.

```sh
python3 scripts/diff.py assets/previous.json references/cases/input.json
```

Compare with the [expected result](cases/expected.json). The same IDs appear in a different order. ID 1 changed title, but no new ID appeared. Track edits separately from new listings.
