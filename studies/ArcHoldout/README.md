# Can six games explain most of the gain across models?

[English](README.md) · [简体中文](README.zh-CN.md) · [Project index](../../README.md)

**Only 3 of 9 models met the target.** We asked whether the same six public ARC-AGI-3 games could account for at least half the net score gain from switching to a provider adapter on seven models, with at least one success at each of three providers. Each provider had one success. The test failed on the number of models.

The [earlier study](../ArcEnvironmentGains/README.md) selected **BP35, G50T, LF52, M0R0, TU93 and WA30** using three series at XHigh effort. We kept those games fixed and tested nine other model entries at Medium effort. This changes both the model mix and effort. The result cannot isolate the effect of either change.

## How the test works

For each model we subtracted the standard score from the provider-adapter score on each of 25 public games. We retained losses, including a drop on WA30 for Claude Fable 5.2. A pass requires a positive total and at least half of it on the six games. Totals sum game scores on a 0 to 1 scale. They can exceed 1. Decisions use the original decimals.

| Official results | Net gain | Gain on six | Share | Pass |
| --- | ---: | ---: | ---: | :---: |
| [anthropic-claude-fable-5-2](https://arcprize.org/results/anthropic-claude-fable-5-2) | 3.985324 | 3.585703 | 89.9727% | Yes |
| [anthropic-claude-sonnet-5-5](https://arcprize.org/results/anthropic-claude-sonnet-5-5) | 2.542402 | 0.245010 | 9.6369% | No |
| [google-gemini-4-argon](https://arcprize.org/results/google-gemini-4-argon) | 10.941619 | 4.433442 | 40.5191% | No |
| [google-gemini-4-carbon](https://arcprize.org/results/google-gemini-4-carbon) | 6.511115 | 4.115239 | 63.2033% | Yes |
| [openai-gpt-6-1-sol](https://arcprize.org/results/openai-gpt-6-1-sol) | 17.100372 | 5.136571 | 30.0378% | No |
| [openai-gpt-6-3-astra](https://arcprize.org/results/openai-gpt-6-3-astra) | 8.891098 | 4.859564 | 54.6565% | Yes |
| [openai-gpt-6-astra](https://arcprize.org/results/openai-gpt-6-astra) | 11.402955 | 4.778431 | 41.9052% | No |
| [openai-gpt-6-luna](https://arcprize.org/results/openai-gpt-6-luna) | 0.062809 | 0.000000 | 0.0000% | No |
| [openai-gpt-6-sol](https://arcprize.org/results/openai-gpt-6-sol) | 1.719291 | 0.163105 | 9.4867% | No |

The same six games account for almost 90% of the gain on Fable 5.2 and less than 10% on Sonnet 5.5. A share describes how gains are distributed. For example, Luna's total gain was small, and all of it came from outside the six.

## Could a different six rescue the claim?

Gemini reports that **even the best common set chosen after seeing all nine models covered only four**. Only one of the 177,100 sets did so, replacing M0R0 and WA30 with SK48 and TN36. Of all the sets, 408 covered at least three models with all three providers represented. That count describes this table. It gives no probability for a future model.

## What the data cover

- Each linked results page provides the model identifier. The frozen input in the script contains 225 pairs from the `tasks.v3` fields `medium` and `provider-adapter-medium`. An independent reviewer can compare the stored page digests and score pairs with a matching snapshot.
- The [ARC Prize documentation](https://docs.arcprize.org/theory/intro-to-games) distinguishes these 25 public demonstrations from the 55 semi-private environments used for ranking. These numbers cannot explain a leaderboard change.
- Five of the nine entries come from one provider. Related models can share behavior. The same public games were used for selection and testing. Only the models were held out.
- The report export restarts some list numbers, including the final game ranking. Use the game IDs to match rows. The reported text is preserved as exported.

## Verification status

Gemini supplied the [Python verifier](verify.py) and [reported output](reported-output.txt). We checked the input records against the frozen task and the source bytes against the reported digest. The code parses. Independent execution and external scientific review are pending. From this directory, run `python3 verify.py` with Python 3.11 or later. Only the Python standard library is needed. [File checksums](SHA256SUMS) cover this directory.
