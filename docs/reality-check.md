# Reality check of CSIRO's assumptions

Checked 16 December 2026; batch R's measured effects added 17 December 2026. On the site at /reality-check, linked from the menu since 17 December 2026, with published results only. Data, with every source and link: [`data/assumptions/reality-check.json`](../data/assumptions/reality-check.json); kept honest by [`tests/test_reality_check.py`](../tests/test_reality_check.py).

Isaac, 16 December 2026: "Point out where CSIRO's assumptions don't align with reality, regardless of which way that swings the renewables or costing numbers."

## In short

Of the 20 assumptions the site tests, **8 are in line with the real-world record**. **6 differ from it**: 4 make CSIRO's 2050 cost look lower than the record suggests (renewable zone transmission, no network limits inside regions, unlimited gas, and pumped hydro costs, which don't touch Renewable 70%) and 2 make it look higher (finance for transmission, and how long plants are paid off over). **1 differs in a way not yet measured** (time steps), and **5 have no record to compare** because they are forecasts for 2050 or accounting choices.

The three biggest differences, by their effect on Renewable 70%'s 2050 cost:

| | Assumption | CSIRO | The record | Effect on the 2050 cost |
|---|---|---|---|---|
| 1 | Renewable zone transmission (C11) | $574 per kW of zone network in central NSW, charged as $287 per kW of new wind or solar | The core network of the first contracted zone, Central-West Orana, cost about 2.0 times as much per kW of network, like for like (1.6 to 2.1 times) | **Looks lower** than the record suggests: +5.0% at the record, with zone lines 2.0 times and interconnectors 12% dearer (published); +5.6% with both doubled (published). Zone lines alone across the range: at most +3.1% to +5.4% (estimate) |
| 2 | Finance for transmission (C05) | 7% a year after inflation | The regulator allows Transgrid 5.88% a year *before* inflation is taken off | **Looks higher** than the record suggests: 1.8% cheaper at 5% after inflation, 2.9% cheaper at 4% (published) |
| 3 | How long plants are paid off over (C04) | Coal 30 years, gas 25, nuclear 30, pumped hydro 40 | Coal and gas plants retire at 36 to 40 years on average; US nuclear is licensed for 60 to 80; the Snowy scheme is past 50 | **Looks higher** than the record suggests: 2.0% cheaper with coal and gas over 40 years and nuclear and pumped hydro over 60 (published); nuclear over 60 years, 2.1% cheaper on top of the first plants (published) |

So the biggest difference makes the renewables-heavy answer look cheaper than the record suggests, and the next two make it look dearer. Next in size: unlimited gas (+0.8%, looks lower).

Two in-line assumptions still move the answer a lot, because the record itself is wide: nuclear build costs (recent Western builds would add 20.3% on top of the first plants; the UAE's would save 4.4%), and the weather year (2011 is the costliest of 15 observed years; a typical year is 2.8% cheaper).

## How we judged

- **Same test both ways.** A value inside the range the record shows is *in line*, and we say where in the range it sits. A value outside it *differs*, and the verdict says which way that moves the 2050 cost. A 2050 cost below today's record is a forecast of falling costs, which no record can check yet; a 2050 cost above today's record would assume costs rise, and would count as differing.
- **The record** is built projects, measured plant output, contract and outturn costs, observed weather and demand, and regulators' decisions. Primary sources (project owners, regulators, AEMO, the IEA) are preferred; news reports are marked as such in the data.
- **The effect** is the change in Renewable 70%'s total annual cost (32,149 $m a year) from the published, checked case nearest the record. Where there is no such case, we give a same-build estimate: Renewable 70%'s published build priced at the record's cost. Because only costs change, the model could always pick that same build, so a dearer input adds *at most* the estimate and a cheaper one saves *at least* it. Estimates are not model runs and are not for the site; each one has a case listed below that would test it properly.
- Costs are in the money of the year each source gives, converted at the Reserve Bank's rates of 16 December 2026, with no inflation adjustment. Project totals that include financing overstate an overnight cost.

## Every assumption

| | Assumption | Verdict | Where CSIRO sits | Effect nearest the record |
|---|---|---|---|---|
| C01 | Extra cost of the first nuclear plants | In line | Middle of recent Western first builds; three times or more the UAE's | +11.4% at CSIRO's premiums; +3.0% to +14.2% across the record |
| C02 | Nuclear build cost | In line, low end | Recent Western builds cost 1.4 to 2.5 times CSIRO's figure; the UAE's cost 0.6 to 0.7 times | +20.3% at the US record, -4.4% at the UAE's (on top of the first plants) |
| C03 | How much nuclear runs | In line, high end | 90%, between the world average (83%) and the US (92%) | +0.3% at the world average (on top of the first plants) |
| C04 | How long plants are paid off over | Looks higher | Coal, gas, nuclear and pumped hydro paid off well short of their record lives; wind in line | See table above |
| C05 | Cost of finance | Looks higher (transmission); no record (power stations) | 7% after inflation, above the regulated return for transmission | See table above |
| C06 | Time steps | Differs; not yet measured | 2-hour steps; the grid runs every 5 minutes | Not yet measured against the record. Averaging each 2 hours instead of a snapshot: -1.1% (published), but no closer to 5-minute steps |
| C07 | Grid stability cost | No record in the same terms | $60.5 per kW; projects are priced per project, not per kW | -1.1% to +1.1% |
| C08 | Weather year | In line, costly end | 2011, the costliest of 15 observed years | Other years -0.7% to -5.4%, median -2.8% |
| C09 | Coal and gas limits | In line | Coal at most 64%; the fleet has averaged 62% | Nil |
| C10 | Number of regions | Looks lower (small) | No network limits inside regions; real wind and solar lose 1% to 5% to them | Not measured |
| C11 | Transmission costs | Looks lower | Zone lines about half the contracted record, like for like | See table above |
| C12 | Technology costs in 2050 | No record (forecast) | — | -3.3% to +3.5% |
| C13 | Gas price and supply | Price in line; supply looks lower | $13.39 per GJ against $12 to $15 contracts; unlimited supply against tight winters | +0.8% with gas power capped at the 2022 level |
| C14 | Demand in 2050 | No record (forecast) | — | Not run yet |
| C15 | Rooftop solar and home batteries | No record for 2050 | Few home batteries are in virtual power plants yet; car batteries barely feed the grid | -2.4% to +1.1% |
| C16 | Storage costs | Batteries in line; pumped hydro looks lower | Borumba costs twice CSIRO's 24-hour figure; Kidston is in line | Nil: Renewable 70% builds no new pumped hydro |
| C17 | Hydrogen backup | No record (forecast) | Cheapest renewable hydrogen today is 1.5 to 1.7 times CSIRO's 2050 price | Nil: Renewable 70% uses none |
| C18 | Reliability | In line | All demand met; the grid has met almost all demand | Nil |
| C19 | How fast we can build | In line overall; wind slower | Needs 2.6 GW a year of wind and solar (3.3 GW built in 2025), but 1.8 GW of wind (at most 1.3 GW built in 2025) | Wind and solar together: nil with a cap at 2025's pace. Wind alone at 2025's pace: +1.5%; at 1.5 GW a year: +0.6% (published) |
| C20 | Targets or a carbon price | In line | Australia uses targets; the carbon price was repealed in 2014 | Nil (-0.1% without a target) |

## Which way the differences lean

The differences don't all lean one way:

- **Make renewables-heavy systems look cheaper:** zone transmission (C11), no limits inside regions (C10).
- **Make renewables-heavy systems look dearer:** finance for transmission (C05); the costliest weather year (C08, in line with the record's worst year but dearer than a typical one).
- **Make coal, gas, nuclear and pumped hydro look dearer:** short paying-off periods (C04).
- **Make gas-firmed systems look cheaper:** unlimited gas (C13).
- **Make systems that build new pumped hydro look cheaper:** pumped hydro costs (C16).
- **Sit inside a very wide record:** nuclear build cost and first-plant premium (C01, C02), where the record runs from the UAE's cost to roughly three times it.

## How the zone transmission figure is made like for like

CSIRO's $287 per kW of wind or solar in central NSW is its $574 per kW of zone network (the average of AEMO's zone options for the region) times its assumption of 0.5 kW of network per kW of wind or solar. Connections from each project and system strength are priced separately.

Documents used: the AER's summary report on the Central-West Orana network determination (August 2025), the AER's August 2026 adjustment (payments only; scope unchanged), EnergyCo's Infrastructure Planner recommendation report (May 2024) and access scheme page, and GHD's 2025 update of AEMO's Transmission Cost Database.

- **Same scope already.** The AER's $5,526.1 million is the part NSW electricity customers pay. It leaves out what generators pay through access fees: the lines from each energy hub to the projects and the synchronous condensers for system strength, which CSIRO also leaves out of this figure. It leaves out interest during construction and finance fees, as CSIRO's figure does. It includes land and biodiversity, as AEMO's cost database does.
- **Per kW of network, not of generation.** Every source gives 4.5 GW of network. The generation it supports is 7.7 GW in the AER's determination and EnergyCo's access scheme and 8.8 GW on one AER news page, so per kW of generation the published figure is 2.2 to 2.5 times CSIRO's. Per kW of network avoids that question.
- **Adjusted.** In 2024-25 dollars (1.7% lower), and without EnergyCo's overhead recovery and social licence spending ($277 million), which a database estimate would not contain: about $1,150 per kW, **2.0 times** CSIRO's $574. Taking out all of EnergyCo's fees ($1,227 million), although some are development and land costs, gives 1.6 times; the published figure gives 2.1 times.
- **Not fully like for like.** The AER doesn't publish the split of EnergyCo's fees or how much the access fees contribute to the core network. That contribution would raise the figure, so 2.0 leans low. Batch R's zone case uses 2.0.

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
| Wind, solar and new lines can't be built that fast, or communities won't accept them | those who say CSIRO's answer favours renewables | C19 (wind-only caps on Renewable 70%, published); land and community acceptance only through build caps |
| Existing coal could be life-extended | those who say CSIRO's answer favours renewables | C09 life extension (on hold since 13 Dec) |
| A 2050 snapshot ignores the path and stranded assets | both sides | C19 pathway (needs a multi-year model) |
| Nuclear overruns and delays | those who say CSIRO's answer favours nuclear or gas | C01, C02 |
| No nuclear before about 2040 | those who say CSIRO's answer favours nuclear or gas | Not covered: needs C19's pathway model or an earliest-start date |
| Nuclear waste and decommissioning costs | those who say CSIRO's answer favours nuclear or gas | Not covered: first check how GenCost counts them |
| Gas supply and price risk | those who say CSIRO's answer favours nuclear or gas | C13 (a winter limit is a gap) |
| Batteries and solar keep getting cheaper | those who say CSIRO's answer favours nuclear or gas | C12, C16 |
| Home batteries, virtual power plants and car batteries | those who say CSIRO's answer favours nuclear or gas | C15 |
| A price on emissions | those who say CSIRO's answer favours nuclear or gas | C20 |
| The weather year is the worst one | those who say CSIRO's answer favours nuclear or gas | C08 |
| Demand, regions, time steps, finance | neither in particular | C14 (not run), C10, C06, C05 |

**Not covered, two from each side:** from those who say CSIRO's answer favours nuclear or gas, no nuclear before about 2040, and nuclear waste and decommissioning costs; from those who say CSIRO's answer favours renewables, coal life extension, and limits on building wind and transmission beyond a total cap. Recommendation: add a wind-only build cap now (it runs on the current model; done in batch R, published 17 December 2026), and check how GenCost counts waste and decommissioning before deciding on a test; leave the pathway model and coal life extension parked.

## Gaps: cases that would test the record directly

| Case | Why |
|---|---|
| C08 several weather years in one run | What it costs to cope with bad years while paying for typical ones |
| C06 hourly and half-hourly | Which way the 2-hour steps move the cost |
| C19 build caps on Renewable 90% to 97% | Wind is the slow part of the record (the wind-only caps on Renewable 70% are published) |
| C16 pumped hydro at twice CSIRO's cost, C17 hydrogen, on Renewable 90% to 97% | Only those systems build them |
| C13 a winter gas limit; C10 limits inside regions; C07 a stability limit | Need model changes |
| C14 AEMO's other demand forecasts | Need AEMO's traces loaded |
| C02 $15,000 per kW | Run for the sliders, not yet a published result |
