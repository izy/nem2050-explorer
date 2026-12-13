# Split formulation: exactness checks

`scripts/check_split.py` on Renewable 70%, block 60 periods, threshold 1000 entries, with this change and the speed thread's `speed_variants.py` (run with its branch commit d5727e7; PR 28 brought it to main with `split_dense` and `label_period` unchanged, and C19 build_cap was checked again after the merge). Each check builds the case's linopy LP, splits it as `run_sem.py --split-dense 60` does, undoes the split and compares the result with the linopy LP: every matrix entry, cost, column bound, row bound and the objective offset must be identical, and every added column and row must be a block copy with its link row (x - x_k = 0) or a partial sum with its defining row. All pass. No solve.

| case | result | rows | rows, split | columns | columns, split | blocks | dense columns | dense rows | largest row, before → after | largest column, before → after | seconds | peak MB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|
| base | pass | 4,993,628 | 5,024,580 | 3,351,210 | 3,382,162 | 73 | 287 | 137 | 394,200 → 5,401 | 13,142 → 181 | 32.5 | 4,730 |
| C19 build_cap | pass | 4,993,629 | 5,024,581 | 3,351,210 | 3,382,162 | 73 | 287 | 137 | 394,200 → 5,401 | 13,142 → 181 | 30.9 | 4,729 |
| C20 no_target | pass | 4,993,626 | 5,024,432 | 3,351,210 | 3,382,016 | 73 | 287 | 135 | 4,381 → 74 | 13,142 → 181 | 33.8 | 4,613 |
| C06 mean_2h | pass | 4,993,628 | 5,024,580 | 3,351,210 | 3,382,162 | 73 | 287 | 137 | 394,200 → 5,401 | 13,142 → 181 | 33.6 | 4,751 |
| C10 low | pass | 4,835,948 | 4,865,440 | 3,351,210 | 3,380,702 | 73 | 267 | 137 | 394,200 → 5,401 | 13,142 → 181 | 34.1 | 4,686 |
| C13 supply_cap | pass | 4,993,629 | 5,024,654 | 3,351,210 | 3,382,235 | 73 | 287 | 138 | 394,200 → 5,401 | 13,142 → 181 | 34.0 | 4,778 |
| C17 phes159 | pass | 4,993,627 | 5,024,579 | 3,351,210 | 3,382,162 | 73 | 287 | 137 | 394,200 → 5,401 | 13,141 → 181 | 33.8 | 4,731 |
| C18 unserved_energy | pass | 4,993,633 | 5,024,950 | 3,416,910 | 3,448,227 | 73 | 287 | 142 | 394,200 → 5,401 | 13,142 → 181 | 34.6 | 4,804 |
| C06 low | pass | 9,986,828 | 10,048,732 | 6,701,910 | 6,763,814 | 146 | 287 | 137 | 788,400 → 5,401 | 26,282 → 181 | 60.6 | 8,281 |

C06 low has hourly steps, so its 146 blocks are 60 hours each. C20 no_target drops the two fossil-share rows (394,200 entries each), so its largest row before the split is a fuel cap (4,381). C08 multi_year (15.0 million rows) and C06 high (20.0 million) are not checked here (this machine has 15 GB); they are held in the sweep until the NUC's memory headroom is checked.
