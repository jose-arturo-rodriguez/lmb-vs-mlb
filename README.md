# Could the Mexican League's best hitters handle MLB's best pitchers?

**A data analytics project: Python · SQL (SQLite) · pandas · matplotlib · Monte Carlo simulation**

The Liga Mexicana de Béisbol (LMB) is a hitter-friendly league. Its best hitters post OPS numbers
around **1.000**, which would be MVP level in the majors. This project asks what those numbers would
be worth against real elite pitching:

> If the **top 10 LMB hitters (2022-2026)** faced the **top 10 MLB starting pitchers (2022-2026)**,
> what batting line should we expect?

*New to the stats? See the [Glossary](#glossary). Want the big picture first? See the [Project pipeline](#project-pipeline).*

![Projected OPS heatmap](figures/heatmap_ops.png)

## Key findings

1. **Every hitter loses about 30% of his OPS just by changing leagues.** Against an *average* MLB starter,
   the group projects to a .697-.770 OPS, roughly an average MLB regular (MLB OPS is about .710-.720).
2. **Against the top 10 MLB starters, nobody reaches .700.** Projected OPS ranges from **.558 to .663**.
   The best matchup is Nicholas Torres vs Logan Webb (.719); the worst is Art Charles vs Tarik Skubal (.510).
3. **Strikeout rate in the LMB is the best predictor of who survives the jump.** Contact hitters
   (Julián Ornelas, Rainel Rosario, 17-18% K in LMB) move *up* the ranking, while high-strikeout power
   hitters fall. Art Charles had the 3rd-best OPS in the LMB (1.015) and projects **last** (.558) with a
   **44% strikeout rate**.
4. **Not all aces are equally tough.** Skubal and Snell are the hardest matchups. Webb and Sánchez are the
   "easiest" because they strike out fewer batters, and Cease and Luzardo give up more walks and home runs
   respectively.
5. **Small samples are noisy.** In 100 simulated plate appearances, Torres vs Webb ranges from a .200 to a
   .351 batting average (90% interval). A projection is the center of a range, not a guarantee.

| Hitter | OPS in LMB | OPS vs avg MLB SP | OPS vs top-10 SP | K% in LMB | K% vs top-10 SP |
|---|---|---|---|---|---|
| Nicholas Torres | 1.036 | .770 | .663 | 22.2 | 34.5 |
| Yurisbel Gracial | 1.038 | .766 | .655 | 19.1 | 30.2 |
| Julián Ornelas | .999 | .743 | .644 | 17.5 | 28.0 |
| Franklin Barreto | 1.005 | .744 | .637 | 24.1 | 37.1 |
| Rainel Rosario | .996 | .727 | .624 | 17.0 | 27.3 |
| Ángel Reyes | .990 | .730 | .623 | 19.5 | 30.8 |
| Sandber Pimentel | 1.010 | .718 | .600 | 27.6 | 42.0 |
| Peter O'Brien | .987 | .714 | .591 | 28.1 | 42.5 |
| Kyle Martin | 1.000 | .703 | .571 | 26.1 | 40.0 |
| Art Charles | 1.015 | .697 | .558 | 29.0 | 44.1 |

![Strikeout rate jump](figures/k_rate_jump.png)
![OPS drop](figures/ops_drop.png)

## Data

- **Source:** MLB Stats API (`statsapi.mlb.com`), free and public. The LMB is part of Minor League Baseball,
  so both leagues share the same format and the same `player_id`.
  LMB = `sportId 23`, `leagueId 125` (sportId 23 also contains the Arizona-Mexico League, so we always filter by leagueId).
- **Seasons:** 2022-2026 for both leagues (both are summer leagues).
- **Storage:** SQLite database with season-level `batting` and `pitching` tables.

### Data validation
| Check | Result |
|---|---|
| MLB plate appearances per season | ~183,000 (expected: 30 teams × 162 games × ~38 PA) ✅ |
| Duplicate player-seasons (mid-season trades) | None: the API returns one row per player and season ✅ |
| MLB league wOBA | .308-.319, in line with published league averages ✅ |
| LMB league wOBA | .336-.374, a clearly higher-offense league that varies a lot by season |

## Project pipeline

```mermaid
flowchart TD
    A["MLB Stats API<br/>LMB + MLB, 2022-2026"] -->|"Notebook 01<br/>Python + requests"| B[("SQLite database<br/>batting · pitching")]
    B --> C{"Data validation<br/>PA totals · duplicates · league wOBA"}
    C -->|"Notebook 02<br/>SQL"| D["Top 10 LMB hitters<br/>≥ 600 PA, ranked by wOBA+"]
    C -->|"Notebook 02<br/>SQL"| E["Top 10 MLB starters<br/>≥ 500 IP, ranked by FIP"]
    B -->|"Notebook 03"| F["Translation factors LMB → MLB<br/>players with PA in both leagues"]
    D --> G["Hitters at MLB level<br/>LMB rates × factors"]
    F --> G
    G --> H["Matchup model (log5)<br/>100 hitter × pitcher pairs"]
    E --> H
    H --> I["Monte Carlo simulation<br/>10,000 × 100 PA per matchup"]
    H --> J["Charts · matplotlib<br/>heatmap · OPS drop · K% jump"]
    I --> K["Conclusions"]
    J --> K
```

## Method

1. **Top 10 selection (SQL).**
   - Hitters: ≥ 600 PA and ≥ 3 LMB seasons, ranked by **wOBA+** (wOBA relative to that season's league average),
     because LMB offense changes a lot from year to year.
   - Pitchers: MLB starters with ≥ 500 IP and ≥ 80 starts, ranked by **FIP**, which only uses what the pitcher
     controls (K, BB, HBP, HR).
   ![Top 10 selections](figures/top10.png)

   - Thresholds follow the logic of qualifying rules (3.1 PA / 1 IP per team game) and stat stabilization
     (wOBA needs ~500 PA to be reliable).
2. **Outcome rates.** Every plate appearance ends in one of 7 outcomes: K, BB+HBP, 1B, 2B, 3B, HR, out in play.
3. **League translation (LMB → MLB).** Factors are estimated from players with ≥ 50 PA in *both* leagues in
   2022-2026, weighted by the smaller of their two PA totals: `factor = Σ w·rate_MLB / Σ w·rate_LMB`.

   | K | BB | 1B | 2B | 3B | HR |
   |---|---|---|---|---|---|
   | 1.31 | 0.68 | 0.83 | 0.81 | 0.87 | 0.65 |

   Moving up to MLB means 31% more strikeouts, 32% fewer walks and 35% fewer home runs.

   <details>
   <summary><b>How the factors are calculated, with a worked example</b> (click to expand)</summary>

   **How each factor is calculated.**
   1. Find the "bridge" players: hitters with at least 50 PA in the LMB **and** at least 50 PA in MLB during 2022-2026.
   2. For each bridge player, compute his rate of the outcome (e.g. strikeouts ÷ PA) in each league.
   3. Give each player a weight `w` = the **smaller** of his two PA totals (his weakest sample limits how much we trust him).
   4. Multiply each rate by its weight, add them up **across all bridge players** for each league, and divide:
      `factor = Σ (w × rate in MLB) / Σ (w × rate in LMB)`

      `Σ` means "sum over every bridge player". The formula is applied **once to the whole group**, not once per
      player, so there is no extra averaging step: the result is already one factor per outcome.

   *Simplified illustration with two players (strikeouts):*

   | Player | PA LMB | PA MLB | Weight `w` | K% LMB | K% MLB |
   |---|---|---|---|---|---|
   | Player A | 800 | 300 | 300 | 20% | 26% |
   | Player B | 400 | 50 | 50 | 15% | 24% |

   - Top (MLB), summing Player A + Player B: 300 × 0.26 + 50 × 0.24 = 90.0
   - Bottom (LMB), summing Player A + Player B: 300 × 0.20 + 50 × 0.15 = 67.5
   - **K factor = 90.0 / 67.5 = 1.33**: strikeouts go up 33% in MLB.

   A simple average of the two players' own ratios (1.30 and 1.60) would give 1.45, letting Player B's tiny
   50-PA MLB sample count as much as Player A's 300 PA. The weighted version avoids that. The project applies
   this to every bridge player and to all 7 outcomes, which produces the factors in the table above.

   **Worked example: applying the factors to a real hitter (Yurisbel Gracial).**

   | Outcome | Gracial in LMB | × factor | Gracial at MLB level |
   |---|---|---|---|
   | Strikeout | 19.1% | × 1.31 | **25.0%** |
   | Home run | 6.5% (63 HR in 973 PA) | × 0.65 | **4.2%** |

   The same multiplication is done for all 7 outcomes. "Out in play" then takes whatever is left so that the
   7 probabilities add up to 100%.

   </details>
4. **Matchup model (odds ratio / log5).** For each outcome:
   `odds(matchup) = odds(hitter) × odds(pitcher) / odds(MLB league)`, then the 7 probabilities are rescaled to sum to 1.
5. **Monte Carlo simulation.** 10,000 simulated samples of 100 PA per matchup to measure the range of outcomes.

## Limitations

- **Bridge players are not a random sample.** Players who move between the LMB and MLB are often fringe major
  leaguers or veterans past their peak, and their two samples come from different seasons.
- **No park / altitude adjustment.** Several LMB parks are at high altitude (Mexico City, Puebla,
  Aguascalientes, Saltillo, etc.). The translation factors absorb the *average* LMB park effect, but not differences
  between parks. Doing that properly needs home/away splits.
- **Quality of contact is ignored.** The model counts outcomes, not exit velocity. Pitchers like Webb and Sánchez,
  who succeed by inducing weak contact, are probably *underrated* as opponents.
- **The 3B factor is noisy** because triples are rare.
- **Selection rules are choices.** Different thresholds or metrics (e.g. WAR instead of FIP) would change some names.

## Next steps
- Sensitivity analysis: change the PA / IP thresholds and check that the top 10 is stable.
- Re-estimate the translation factors with 2017-2021 data and compare.
- Park factors from home/away splits.
- Add Statcast contact-quality data (via `pybaseball`) for the MLB pitchers.

## Project structure
```
notebooks/01_extract_data.ipynb     download LMB + MLB data into SQLite (Google Colab)
notebooks/02_top10_selection.ipynb  metrics (wOBA+, FIP) and top-10 selection in SQL
notebooks/03_matchup_model.ipynb    translation factors, log5 matchups, simulation, charts
src/01_extract_data.py              script version of step 1
sql/schema.sql                      table definitions
figures/                            charts used in this README
```

## How to run
Open the notebooks in Google Colab in order (01 → 02 → 03). Each one saves its results in
`MyDrive/lmb-vs-mlb/baseball.db`. Run the last "close and save" cell before opening the next notebook.

## Glossary

New to sabermetrics? These are the terms used in this project. The rating scales are **rules of thumb for
MLB**, adapted from the [FanGraphs Sabermetrics Library](https://library.fangraphs.com/offense/woba) to the
2022-2026 offensive environment. They are approximate guides, not official cut-offs.

### Basic terms
| Term | Meaning |
|---|---|
| **PA** (plate appearance) | Every time a hitter completes a turn at the plate, including walks and hit-by-pitches. |
| **AB** (at-bat) | A plate appearance that is *not* a walk, hit-by-pitch or sacrifice. Used for AVG and SLG. |
| **IP** (innings pitched) | Outs recorded by a pitcher ÷ 3. 6.1 IP means 6 innings and 1 out. |
| **SP** (starting pitcher) | The pitcher who starts the game. Here: ≥ 80 starts over 2022-2026. |
| **K% / BB% / HR%** | Strikeouts, walks or home runs per plate appearance (for pitchers: per batter faced). |

### Hitting metrics
| Metric | What it measures | How it is calculated |
|---|---|---|
| **AVG** (batting average) | How often a hitter gets a hit. | Hits ÷ AB |
| **OBP** (on-base percentage) | How often he reaches base. | (H + BB + HBP) ÷ (AB + BB + HBP + SF) |
| **SLG** (slugging) | Power: bases per at-bat. | (1B + 2×2B + 3×3B + 4×HR) ÷ AB |
| **OPS** | Quick overall offense. | OBP + SLG |
| **wOBA** (weighted on-base average) | Overall offense, giving each outcome its true run value (a HR is worth more than a walk). Same scale as OBP. | Weighted sum of BB, HBP, 1B, 2B, 3B, HR ÷ PA |
| **wOBA+** | wOBA compared with the league average **of the same season**. 100 = league average. Lets us compare years and leagues with different offensive levels. | 100 × player wOBA ÷ league wOBA |

### Pitching metrics
| Metric | What it measures | How it is calculated |
|---|---|---|
| **ERA** (earned run average) | Earned runs allowed per 9 innings. Depends on defense and luck. | 9 × ER ÷ IP |
| **FIP** (fielding independent pitching) | What ERA "should" be, using only what the pitcher controls. Same scale as ERA. | (13×HR + 3×(BB+HBP) − 2×K) ÷ IP + league constant |

### How good is good? (MLB rules of thumb)
| Rating | AVG | OBP | OPS | wOBA | wOBA+ | Hitter K% | FIP / ERA | Pitcher K% |
|---|---|---|---|---|---|---|---|---|
| **Excellent / MVP or Cy Young caliber** | .300+ | .390+ | .900+ | .400+ | 140+ | ≤ 12% | ≤ 2.90 | 30%+ |
| **Great (All-Star)** | .285 | .365 | .830 | .370 | 125 | 15% | 3.20 | 27% |
| **Above average** | .265 | .335 | .760 | .340 | 110 | 19% | 3.60 | 24% |
| **Average** | .245 | .315 | .715 | .315 | 100 | 22% | 4.00 | 22% |
| **Below average** | .230 | .300 | .670 | .300 | 90 | 25% | 4.40 | 19% |
| **Poor (bench / replacement level)** | ≤ .215 | ≤ .285 | ≤ .620 | ≤ .285 | ≤ 80 | 28%+ | 4.80+ | ≤ 17% |

**How to use it with this project:**
- Our top-10 LMB hitters have a ~1.000 OPS **in the LMB** (MVP caliber there), but project to a **.700-.770 OPS vs an
  average MLB starter** (average MLB regular) and **.558-.663 vs the top 10** (poor to below average).
- The LMB scale is different: league wOBA was .336-.374 (vs .308-.319 in MLB). That is why we rank LMB hitters by
  **wOBA+** instead of raw wOBA. Their wOBA+ of 118-125 means "great" relative to their own league.
- All 10 selected pitchers have a FIP between 2.51 and 3.21: Cy Young to All-Star caliber.
