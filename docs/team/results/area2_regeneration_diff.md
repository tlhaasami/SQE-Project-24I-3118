Cases before: 1041, after: 1041; differing: 30

| change | case id | before (value -> expected) | after (value -> expected) |
|---|---|---|---|
| changed | `leads_create.company_name.BVA.maxLength.above` | "a2xxxxxxxxx...(256 chars) -> reject 400 | "a2xxxxxxxxx...(101 chars) -> reject 400 |
| changed | `leads_create.company_name.BVA.maxLength.at` | "a2xxxxxxxxx...(255 chars) -> accept 200 | "a2xxxxxxxxx...(100 chars) -> accept 200 |
| changed | `leads_create.company_name.BVA.maxLength.below` | "a2xxxxxxxxx...(254 chars) -> accept 200 | "a2xxxxxxxxx...(99 chars) -> accept 200 |
| changed | `leads_create.company_name.EP.too_long` | "a2xxxxxxxxx...(510 chars) -> reject 400 | "a2xxxxxxxxx...(200 chars) -> reject 400 |
| changed | `leads_create.probability.BVA.maximum.above` | 101 -> reject 400 | 51 -> reject 400 |
| changed | `leads_create.probability.BVA.maximum.at` | 100 -> accept 200 | 50 -> accept 200 |
| changed | `leads_create.probability.BVA.maximum.below` | 99 -> accept 200 | 49 -> accept 200 |
| changed | `leads_create.probability.EP.above_maximum` | 150 -> reject 400 | 100 -> reject 400 |
| changed | `leads_create.probability.EP.non_integer` | 50.5 -> reject 400 | 25.5 -> reject 400 |
| changed | `leads_create.probability.EP.valid` | 50 -> accept 200 | 25 -> accept 200 |
| changed | `leads_partial_update.company_name.BVA.maxLength.above` | "a2xxxxxxxxx...(256 chars) -> reject 400 | "a2xxxxxxxxx...(101 chars) -> reject 400 |
| changed | `leads_partial_update.company_name.BVA.maxLength.at` | "a2xxxxxxxxx...(255 chars) -> accept 200 | "a2xxxxxxxxx...(100 chars) -> accept 200 |
| changed | `leads_partial_update.company_name.BVA.maxLength.below` | "a2xxxxxxxxx...(254 chars) -> accept 200 | "a2xxxxxxxxx...(99 chars) -> accept 200 |
| changed | `leads_partial_update.company_name.EP.too_long` | "a2xxxxxxxxx...(510 chars) -> reject 400 | "a2xxxxxxxxx...(200 chars) -> reject 400 |
| changed | `leads_partial_update.probability.BVA.maximum.above` | 101 -> reject 400 | 51 -> reject 400 |
| changed | `leads_partial_update.probability.BVA.maximum.at` | 100 -> accept 200 | 50 -> accept 200 |
| changed | `leads_partial_update.probability.BVA.maximum.below` | 99 -> accept 200 | 49 -> accept 200 |
| changed | `leads_partial_update.probability.EP.above_maximum` | 150 -> reject 400 | 100 -> reject 400 |
| changed | `leads_partial_update.probability.EP.non_integer` | 50.5 -> reject 400 | 25.5 -> reject 400 |
| changed | `leads_partial_update.probability.EP.valid` | 50 -> accept 200 | 25 -> accept 200 |
| changed | `leads_update.company_name.BVA.maxLength.above` | "a2xxxxxxxxx...(256 chars) -> reject 400 | "a2xxxxxxxxx...(101 chars) -> reject 400 |
| changed | `leads_update.company_name.BVA.maxLength.at` | "a2xxxxxxxxx...(255 chars) -> accept 200 | "a2xxxxxxxxx...(100 chars) -> accept 200 |
| changed | `leads_update.company_name.BVA.maxLength.below` | "a2xxxxxxxxx...(254 chars) -> accept 200 | "a2xxxxxxxxx...(99 chars) -> accept 200 |
| changed | `leads_update.company_name.EP.too_long` | "a2xxxxxxxxx...(510 chars) -> reject 400 | "a2xxxxxxxxx...(200 chars) -> reject 400 |
| changed | `leads_update.probability.BVA.maximum.above` | 101 -> reject 400 | 51 -> reject 400 |
| changed | `leads_update.probability.BVA.maximum.at` | 100 -> accept 200 | 50 -> accept 200 |
| changed | `leads_update.probability.BVA.maximum.below` | 99 -> accept 200 | 49 -> accept 200 |
| changed | `leads_update.probability.EP.above_maximum` | 150 -> reject 400 | 100 -> reject 400 |
| changed | `leads_update.probability.EP.non_integer` | 50.5 -> reject 400 | 25.5 -> reject 400 |
| changed | `leads_update.probability.EP.valid` | 50 -> accept 200 | 25 -> accept 200 |
