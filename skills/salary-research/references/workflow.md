# What is the median range for two hourly listings plus one minimum-only ad?

Fictional example for practice.

Run `python3 scripts/pay.py < assets/example.json` from the skill folder. The two complete USD hourly ranges give a median lower bound of 21 and upper bound of 27. Report the third ad separately as a floor of 19. A floor cannot supply an upper bound.

If an annual ad appears, keep its annual group separate. If there are no complete ranges, report the one-sided counts and leave both medians unknown. Do not estimate annual earnings from unstated weekly hours.

## What if every ad supplies only a minimum?

Review the [fictional input](cases/input.json). Run this offline from the skill folder.

```sh
python3 scripts/pay.py < references/cases/input.json
```

Compare with the [expected result](cases/expected.json). Report a USD 19 hourly floor from one posting. Neither a midpoint nor an upper bound can be inferred.
