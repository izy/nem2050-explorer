# Reality check of CSIRO's assumptions

Checked 16 December 2026; batch R's measured effects added 17 December 2026; C19 judged on five years of wind building, 17 December 2026. On the site at /reality-check, linked from the menu since 17 December 2026, with published results only. Data, with every source and link: [`data/assumptions/reality-check.json`](../data/assumptions/reality-check.json); kept honest by [`tests/test_reality_check.py`](../tests/test_reality_check.py).

The aim: point out where CSIRO's assumptions don't align with reality, whichever way that swings the renewables or costing numbers.

## In short

Of the 20 assumptions the site tests, **7 are in line with the real-world record**. **8 differ from it**: 6 make CSIRO's 2050 cost look lower than the record suggests (renewable zone transmission, how fast wind is built, no network limits inside regions, unlimited gas, two-hour time steps, and pumped hydro costs, which don't touch Renewable 70%) and 2 make it look higher (finance for transmission, and how long plants are paid off over). **0 differs in a way not yet measured** (time steps now has its hourly result), and **5 have no record to compare** because they are forecasts for 2050 or accounting choices.

The three biggest differences, by their effect on Renewable 70%'s 2050 cost:

| | Assumption | CSIRO | The record | Effect on the 2050 cost |
|---|---|---|---|---|
| 1 | Renewable zone transmission (C11) | $574 per kW of zone network in central NSW, charged as $287 per kW of new wind or solar | The core network of the first contracted zone, Central-West Orana, cost about 2.0 times as much per kW of network, like for like (1.6 to 2.1 times) | **Looks lower** than the record suggests: +5.0% at the record, with zone lines 2.0 times and interconnectors 12% dearer (published); +5.6% with both doubled (published). Zone lines alone across the range: at most +3.1% to +5.4% (estimate) |
| 2 | Finance for transmission (C05) | 7% a year after inflation | The regulator allows Transgrid 5.88% a year *before* inflation is taken off | **Looks higher** than the record suggests: 1.8% cheaper at 5% after inflation, 2.9% cheaper at 4% (published) |
| 3 | How long plants are paid off over (C04) | Coal 30 years, gas 25, nuclear 30, pumped hydro 40 | Coal and gas plants retire at 36 to 40 years on average; US nuclear is licensed for 60 to 80; the Snowy scheme is past 50 | **Looks higher** than the record suggests: 2.0% cheaper with coal and gas over 40 years and nuclear and pumped hydro over 60 (published); nuclear over 60 years, 2.1% cheaper on top of the first plants (published) |

So the biggest difference makes the renewables-heavy answer look cheaper than the record suggests, and the next two make it look dearer. Next in size: how fast wind is built (+1.5% with wind held to about its pace of the last five years, looks lower), then unlimited gas (+0.8%, looks lower).

Two in-line assumptions still move the answer a lot, because the record itself is wide: nuclear build costs (in 2026 money, building the first plants at about Vogtle's overnight cost would add about 14%, and at Hinkley Point C's owner's estimate about 19%; CSIRO's figure is about 1.06 times the UAE's overnight cost), and the weather year (2011 is the costliest of 15 observed years; a typical year is 2.8% cheaper).

## How we judged

- **Same test both ways.** A value inside the range the record shows is *in line*, and we say where in the range it sits. A value outside it *differs*, and the verdict says which way that moves the 2050 cost. A 2050 cost below today's record is a forecast of falling costs, which no record can check yet; a 2050 cost above today's record would assume costs rise, and would count as differing.
- **The record** is built projects, measured plant output, contract and outturn costs, observed weather and demand, and regulators' decisions. Primary sources (project owners, regulators, AEMO, the IEA) are preferred; news reports are marked as such in the data.
- **The effect** is the change in Renewable 70%'s total annual cost (32,149 $m a year) from the published, checked case nearest the record. Where there is no such case, we give a same-build estimate: Renewable 70%'s published build priced at the record's cost. Because only costs change, the model could always pick that same build, so a dearer input adds *at most* the estimate and a cheaper one saves *at least* it. Estimates are not model runs and are not for the site; each one has a case listed below that would test it properly.
- Costs are in the money of the year each source gives, converted at the Reserve Bank's rates of 16 December 2026, with no inflation adjustment. Project totals that include financing overstate an overnight cost.

## Every assumption

| | Assumption | Verdict | Where CSIRO sits | Effect nearest the record |
|---|---|---|---|---|
| C01 | Extra cost of the first nuclear plants | In line | In 2026 money, inside recent Western first builds ($16,700 to $31,000 per kW; the top is Hinkley Point C, the owner's estimate during construction); a little over twice the UAE's | +11.4% at CSIRO's premiums; +3.4% (no premium, about the UAE) to +14.9% (160%, about Vogtle's overnight cost) |
| C02 | Nuclear build cost | In line, low end | In 2026 money, recent Western builds cost 1.7 to 3.2 times CSIRO's figure; CSIRO's is about 1.06 times the UAE's overnight cost | With every large plant, the first ones included, at the cost tested: +3.0% at the UAE's overnight cost; +14.0% at $24,000, a little below Vogtle's overnight cost; +19.2% at Hinkley Point C's figure, the owner's estimate during construction, quoted but not used for the size |
| C03 | How much nuclear runs | In line, high end | 90%, between the world average (83%) and the US (92%) | +0.3% at the world average (on top of the first plants) |
| C04 | How long plants are paid off over | Looks higher | Coal, gas, nuclear and pumped hydro paid off well short of their record lives; wind in line | See table above |
| C05 | Cost of finance | Looks higher (transmission); no record (power stations) | 7% after inflation, above the regulated return for transmission | See table above |
| C06 | Time steps | Looks lower | 2-hour steps; the grid runs every 5 minutes | +0.5% with hourly steps (published), the finest we could run; half-hourly needs more memory than our computer has. Averaging each 2 hours instead of a snapshot: -1.1% (published), but no closer to 5-minute steps |
| C07 | Grid stability cost | No record in the same terms | $60.5 per kW; projects are priced per project, not per kW | -1.1% to +1.1% |
| C08 | Weather year | In line, costly end | 2011, the costliest of 15 observed years | Other years -0.7% to -5.4%, median -2.8% |
| C09 | Coal and gas limits | In line | Coal at most 64%; the fleet has averaged 60% to 62% | Nil |
| C10 | Number of regions | Looks lower (small) | No network limits inside regions; real wind and solar lose 1% to 5% to them | +0.8% to +0.9% with 2024's network curtailment taken off the model's wind and solar farms (published); one region per state: -6.4% (published), away from the record |
| C11 | Transmission costs | Looks lower | Zone lines about half the contracted record, like for like | See table above |
| C12 | Technology costs in 2050 | No record (forecast) | — | -3.3% to +3.5% |
| C13 | Gas price and supply | Price in line; supply looks lower | $13.39 per GJ against $12 to $15 contracts; unlimited supply against tight winters | +0.8% with gas power capped at the 2022 level |
| C14 | Demand in 2050 | No record (forecast) | — | -3.8% to +2.5% across AEMO's other forecasts (published) |
| C15 | Rooftop solar and home batteries | No record for 2050 | Few home batteries are in virtual power plants yet; car batteries barely feed the grid | -2.4% to +1.1% |
| C16 | Storage costs | Batteries in line; pumped hydro looks lower | Borumba costs twice CSIRO's 24-hour figure; Kidston, close at the time, is about a fifth above it in 2026 money | Nil: Renewable 70% builds no new pumped hydro |
| C17 | Hydrogen backup | No record (forecast) | Cheapest renewable hydrogen today is 1.5 to 1.7 times CSIRO's 2050 price | Nil: Renewable 70% uses none |
| C18 | Reliability | In line | All demand met; the grid has met almost all demand | Nil |
| C19 | How fast we can build | Looks lower (wind); large solar faster than needed | Needs 1.77 GW of wind a year (1.16 to 1.27 GW a year built on average, 2021 to 2025, by AEMO's records and the Clean Energy Council's counts) and 0.87 GW of large solar (1.39 to 1.66 GW a year built) | Wind held to 1.3 GW a year: +1.5%; to 1.5 GW: +0.6% (published). Wind and solar together at 2025's pace: nil |
| C20 | Targets or a carbon price | In line | Australia uses targets; the carbon price was repealed in 2014 | Nil (-0.1% without a target) |

## Which way the differences lean

The differences don't all lean one way:

- **Make renewables-heavy systems look cheaper:** zone transmission (C11), how fast wind is built (C19), no limits inside regions (C10).
- **Make renewables-heavy systems look dearer:** finance for transmission (C05); the costliest weather year (C08, in line with the record's worst year but dearer than a typical one).
- **Make coal, gas, nuclear and pumped hydro look dearer:** short paying-off periods (C04).
- **Make gas-firmed systems look cheaper:** unlimited gas (C13).
- **Make systems that build new pumped hydro look cheaper:** pumped hydro costs (C16).
- **Sit inside a very wide record:** nuclear build cost and first-plant premium (C01, C02), where the record in 2026 money runs from the UAE's overnight cost, a little under CSIRO's figure, to roughly three times it.

## How the zone transmission figure is made like for like

CSIRO's $287 per kW of wind or solar in central NSW is its $574 per kW of zone network (the average of AEMO's zone options for the region) times its assumption of 0.5 kW of network per kW of wind or solar. Connections from each project and system strength are priced separately.

Documents used: the AER's summary report on the Central-West Orana network determination (August 2025), the AER's August 2026 adjustment (payments only; scope unchanged), EnergyCo's Infrastructure Planner recommendation report (May 2024) and access scheme page, and GHD's 2025 update of AEMO's Transmission Cost Database.

- **Same scope already.** The AER's $5,526.1 million is the part NSW electricity customers pay. It leaves out what generators pay through access fees: the lines from each energy hub to the projects and the synchronous condensers for system strength, which CSIRO also leaves out of this figure. It leaves out interest during construction and finance fees, as CSIRO's figure does. It includes land and biodiversity, as AEMO's cost database does.
- **Per kW of network, not of generation.** Every source gives 4.5 GW of network. The generation it supports is 7.7 GW in the AER's determination and EnergyCo's access scheme and 8.8 GW on one AER news page, so per kW of generation the published figure is 2.2 to 2.5 times CSIRO's. Per kW of network avoids that question.
- **Adjusted.** In 2024-25 dollars (1.7% lower), and without EnergyCo's overhead recovery and social licence spending ($277 million), which a database estimate would not contain: about $1,150 per kW, **2.0 times** CSIRO's $574. Taking out all of EnergyCo's fees ($1,227 million), although some are development and land costs, gives 1.6 times; the published figure gives 2.1 times.
- **Not fully like for like.** The AER doesn't publish the split of EnergyCo's fees or how much the access fees contribute to the core network. That contribution would raise the figure, so 2.0 leans low. Batch R's zone case uses 2.0.

## How fast wind and solar are built (C19)

C19 is judged on wind, over more than one year, from both of the Clean Energy Council's counts where they differ.

Renewable 70% needs 42.5 GW of wind and 20.9 GW of large solar by 2050: over 24 years, 1.77 GW of wind and 0.87 GW of large solar a year (2.64 GW together). What was built, in MW, from every figure the Council has published (for 2025's wind, the key findings' 1.4 GW):

| Year | Wind | Large solar | Wind and solar together, quarterly count |
|---|---|---|---|
| 2021 | 1,746 (1,745.5 in one chart) | 1,209 | 3,834 |
| 2022 | 1,410 to 1,414 | 841 to 860 | 1,705 |
| 2023 | 942 to 946 | 1,900 to 2,100 | 2,463 |
| 2024 | 775 to 836 | 1,000 to 1,300 | 1,321 |
| 2025 | 1,400 (the report's chart: 1,323) | 2,000 | 3,279 |
| Average | 1,255 to 1,268 | 1,390 to 1,494 | 2,520 |

- **Wind is below the pace needed in every year of the Council's counts**, at about 70% of it on average. The closest year is 2021, at 1.75 GW. 2025's figure is 1.4 GW (the key findings; the report's chart gives 1,323 MW).
- **The Council describes 2025's 5.9 GW both ways.** The main text of its [announcement](https://cleanenergycouncil.org.au/news-resources/2025-a-record-breaking-year-for-australian-clean-energy) calls it large-scale wind and solar commissioned in 2025; its key findings, like the report's key-metrics page, split it into 1.4 GW of onshore wind, 2 GW of utility-scale solar and 2.6 GW of rooftop solar. We use the key findings' 1.4 GW for wind. The quarterly report's 3.3 GW of large wind and solar has no split between wind and solar, so the wind figures all come from the annual reports, whose editions differ slightly.
- **Large solar is going up faster than needed**, in four of the five years and on average. 2024's figure differs between editions: Clean Energy Australia 2025 gives 1.3 GW in its summary (another page prints 238 MW, which does not fit its 2 GW of large wind and solar for 2024), and Clean Energy Australia 2026's "+100%" on 2.0 GW implies about 1.0 GW.
- **Together**, 2.5 GW a year on the quarterly count and 2.6 to 2.8 GW on the annual reports': about the pace needed.
- **AEMO's own records** give a primary count (ours, from AEMO's registration and each unit's measured output; on the data site at [nemdata.gencost2050.au/record](https://nemdata.gencost2050.au/record#built)). Counting each unit in the year it first sent power to the grid, wind went up by 1,091, 841, 721, 2,559 and 603 MW in 2021 to 2025, 1,163 MW a year on average, and large solar by 1,092, 1,828, 1,137, 1,762 and 2,462 MW, 1,656 MW a year. On average this agrees with the Council that wind is slower than needed and solar faster. The years differ because a farm counts when it starts: 2024 includes the 922 MW MacIntyre wind farm, which first sent power in August 2024, so by this count 2024 was above the pace needed.
- So C19 is judged on wind, the part the record says is slow: **looks lower**. The published wind cap at 1.3 GW a year, about the five-year average, adds 1.5% to Renewable 70%'s 2050 cost; at 1.5 GW a year, 0.6%.

Sources: Clean Energy Council, [announcement of Clean Energy Australia 2026](https://cleanenergycouncil.org.au/news-resources/2025-a-record-breaking-year-for-australian-clean-energy), [Clean Energy Australia 2026](https://cleanenergycouncil.org.au/getmedia/f1cb75ef-dfb4-4978-af60-79da65651e19/clean-energy-australia-report-2026.pdf), [quarterly investment report Q4 2025](https://cleanenergycouncil.org.au/getmedia/7d84560f-0ff5-4def-bc4c-366df119497b/renewable-projects-quarterly-investment-report_q4_2025_final.pdf), and Clean Energy Australia [2025](https://cleanenergycouncil.org.au/getmedia/f40cd064-1427-4b87-afb0-7e89f4e1b3b4/clean-energy-australia-report-2025.pdf), [2024](https://cleanenergycouncil.org.au/getmedia/0cb12425-37ab-479e-9a4b-529622cc9c02/clean-energy-australia-2024.pdf), [2023](https://cleanenergycouncil.org.au/cec/media/background/resources/clean-energy-australia-report-2023_1.pdf) and [2022](https://cleanenergycouncil.org.au/cec/media/background/resources/clean-energy-australia-report-2022.pdf). The Council is an industry body, not a primary source; the primary count is our own, from AEMO's registration and unit output.

## Two findings in CSIRO's files

- **Renewable zone costs drop the dear options.** CSIRO's workbook averages AEMO's zone options in each region after removing any above $1,000 per kW (or below $100) as outliers; the sheet's note says 700, the formula uses 1,000. The options removed as dear outliers, in several NSW, Queensland and South Australian zones, cost about $1,100 to $3,600 per kW. Proposed for the assumptions register as item A9.
- **Existing and committed assets carry no cost, all of them.** CSIRO's model charges capital and fixed running costs only on new build. Existing hydro, all existing and committed pumped hydro (Snowy 2.0, Kidston, Wivenhoe and the rest), the transmission links already in its data, and home batteries carry neither. So Snowy 2.0 at no cost is a consistent accounting choice, not a judgement about Snowy, and it is not counted as a difference from the record. Renewable 70% builds no new pumped hydro, so pumped hydro's overruns don't move this answer. The C17 week-long pumped hydro case used Snowy 2.0's 2023 cost ($34 per kWh); Snowy's October 2026 target is $63.

## Coverage: do the tests cover what each side argues?

A one-off check (STATUS.md step 4) that the 20 tests cover the arguments made most often about CSIRO's answer, in both directions.

| Argument | Usually made by | Covered by |
|---|---|---|
| Nuclear lasts 60 to 80 years, not 30 | those who say CSIRO's answer favours renewables | C04 (nuclear 60 and 80 years) |
| Nuclear runs more than 90% of the time | those who say CSIRO's answer favours renewables | C03 |
| Wind and solar's transmission, storage and stability costs are understated | those who say CSIRO's answer favours renewables | C11, C16, C07 |
| Long wind droughts and reliability | those who say CSIRO's answer favours renewables | C08 (several years in one run is a gap), C18 |
| Wind, solar and new lines can't be built that fast, or communities won't accept them | those who say CSIRO's answer favours renewables | C19 (total wind caps on Renewable 70%, published); land and community acceptance only through build caps; a looser limit is not yet tested (below) |
| Existing coal could be life-extended | those who say CSIRO's answer favours renewables | C09 life extension (on hold since 13 Dec) |
| A 2050 snapshot ignores the path and stranded assets | both sides | C19 pathway (needs a multi-year model) |
| Nuclear overruns and delays | those who say CSIRO's answer favours nuclear or gas | C01, C02 |
| No nuclear before about 2040 | those who say CSIRO's answer favours nuclear or gas | C02 low_start_2040, with C02 low_start_frontier the other way (built, not yet run) |
| Nuclear waste and decommissioning costs | those who say CSIRO's answer favours nuclear or gas | Checked: CSIRO's model counts neither (below); not yet run |
| Gas supply and price risk | those who say CSIRO's answer favours nuclear or gas | C13 (a winter limit is a gap) |
| Batteries and solar keep getting cheaper | those who say CSIRO's answer favours nuclear or gas | C12, C16 |
| Home batteries, virtual power plants and car batteries | those who say CSIRO's answer favours nuclear or gas | C15 |
| A price on emissions | those who say CSIRO's answer favours nuclear or gas | C20 |
| The weather year is the worst one | those who say CSIRO's answer favours nuclear or gas | C08 |
| Demand, regions, time steps, finance | neither in particular | C14, C10, C06, C05 |

**Not covered, two from each side (first check):** from those who say CSIRO's answer favours nuclear or gas, no nuclear before about 2040, and nuclear waste and decommissioning costs; from those who say CSIRO's answer favours renewables, coal life extension, and limits on building wind and transmission beyond a total cap. A wind-only build cap was added (batch R, published 17 December 2026).

**Where each stands (18 December 2026):**

- *No nuclear before about 2040.* Built as two cases on C02 low, the only case in the record range where the model builds nuclear beyond CSIRO's first plants (4.2 GW against 2.6 GW). At CSIRO's own cost and at the UAE's, it builds only the first plants, so a start date cannot change those answers. One case allows no nuclear beyond the first plants by 2050: GenCost 2023-24 put the earliest deployment at 2040, CSIRO's construction times are 4.4 to 5.75 years, and its first projects are built one after the other. The other allows up to 13.3 GW by 2050, the programme Frontier Economics modelled in December 2024 (about 1 GW in 2035-36); no run so far builds more than 4.9 GW, so it is expected to change nothing. CSIRO's setting: no limit.
- *Nuclear waste and decommissioning.* CSIRO's model costs nuclear with its construction cost, a fixed running cost ($200 per kW a year), a variable running cost ($5.33 per MWh) and fuel ($0.60 per GJ in 2050, the middle of GenCost's range). None of these is labelled as waste or decommissioning, and the sources read do not say whether the running costs include a waste fee. GenCost's report lists plant decommissioning and recycling among the costs its estimates leave out, and does not mention nuclear waste. Two published fees could be added to nuclear's variable running cost: the US Nuclear Waste Fund fee, 1.0 mill per kWh (US$1 per MWh) set by law in 1982 for waste disposal only, about $1.56 per MWh in Australian dollars; and the fee Sweden's National Debt Office set in February 2025 for a new 2,500 MW programme, 12.5 öre per kWh, covering waste storage, transport, repositories and decommissioning, about $18.76 per MWh in 2026 Australian dollars. Because CSIRO counts none of this, both figures raise nuclear's cost: there is no published figure that would lower it, so this test can only run one way. Not yet run.
- *A total cap on wind.* CSIRO's 2050 grid has no wind from today, so C19's caps (31.2 GW and 36 GW) already cap total wind, in the tighter direction. In the looser direction, CSIRO's zone limits (from AEMO's input workbook) bind in the base run only in Central NSW and South-East Victoria, so a looser limit can only matter there. AEMO's workbook also allows building past a zone's limit at an extra land-use cost, up to a higher limit; a run at those settings would be the looser direction. Not yet built.
- *Coal life extension* stays on hold (since 13 December). *The pathway* (C19) needs a multi-year model.

## Costs in 2026 money

CSIRO's figures are in 2026 dollars, so a record cost from an earlier year is understated against them, whichever way that cuts. Every record cost is now restated in 2026 money beside the figure as published: in its own currency, from its money year to the latest 2026 reading of that country's consumer price index (ABS, BLS CPI-U, ONS CPI, INSEE), then converted at the Reserve Bank's rates of 16 December 2026. The indexes and their sources are in [`data/assumptions/price-indices.json`](../data/assumptions/price-indices.json); each restated figure is in its entry's `in_2026_money`, and a test recomputes them all. Figures already in as-spent dollars that include escalation (Canada's first small reactor) are not restated. Hinkley Point C's figure is the owner's estimate during construction, not a final cost.

What moved: no verdict. C02's size: on the overnight basis CSIRO's figure uses (no interest during construction), the UAE's cost in 2026 money is about $9,100, about 5% below CSIRO's $9,606; that end is the run at $9,060 (C02 cost_9060); $6,700 is below every record now; the dear end stays $24,000, a little below Vogtle's overnight cost in 2026 money, with Hinkley Point C's figure (about $31,000) above it. Until 23 December 2026 these runs also scaled CSIRO's premium onto the first plants, though Vogtle's and Hinkley Point C's costs are already those of first builds and the UAE's covers its four plants, the first ones included. The first two large plants are now at the stated cost and the first small reactor at CSIRO's own cost, and the size is given against the 70% grid: +3.0% to +14.0%. C01's range still runs from the UAE's case to Vogtle's, with Hinkley Point C's figure above it. Kidston, close to CSIRO's pumped hydro figure at the time, is about a fifth above it.

**Transmission against CSIRO's model.** CSIRO's ParameterData2050.xlsx copies AEMO's flow path and zone costs (2024-25 dollars) into TxCost_working and REZTxCost_working with no price adjustment, and LoadData2050.gms reads them as they are (the 2050 column, zone costs × 1,000), so the model uses them unchanged among its 2026-dollar costs. Against the model, the record is therefore restated to 2026 money and CSIRO's figure is not: Central-West Orana is about 2.1 times CSIRO's figure like for like (1.7 to 2.2 times), not 2.0, and VNI West is 19% above CSIRO's figure, not 12%. The published case (zone lines 2.0 times, interconnectors 12% dearer) is the record in 2024-25 dollars, +5.0%; at the record in 2026 money (2.13 and 1.19 times) the slider estimator gave about +5.7%, and the run (C11 rez_record_2026) gives +5.6%. That keeps C11 at the top of the main list, ahead of the weather year (5.4%).

Every ratio quoted in the text is listed with the figures it comes from (`ratios` on each entry), and a test rebuilds them all.

## Gaps: cases that would test the record directly

| Case | Why |
|---|---|
| C08 several weather years in one run | What it costs to cope with bad years while paying for typical ones |
| C06 half-hourly | Needs more memory than our computer has (hourly is published) |
| C19 build caps on Renewable 90% to 97%, and a pathway model | Wind is the slow part of the record; the wind caps are measured on Renewable 70% only |
| C16 pumped hydro at twice CSIRO's cost, C17 hydrogen, on Renewable 90% to 97% | Only those systems build them |
| C13 a winter gas limit; C10 limits inside regions; C07 a stability limit | Need model changes |
| C02 $15,000 per kW | Run for the sliders, not yet a published result |
