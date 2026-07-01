# Amex Campus Challenge 2026 — Round 1

This is my solution for Round 1 of the American Express Campus Challenge 2026, hosted on Unstop. The challenge is to rank Premier Card holders by estimated issuer profitability and identify the top 20% most profitable customers from a dataset of 500K records.

## The Problem

Given 23 masked cardmember attributes across four categories — spend & balance, benefit usage, engagement, and profile — build a framework that quantifies profitability and rank-orders customers. No target variable is provided; you have to construct the profitability signal yourself from first principles.

Accuracy is measured as the overlap between your predicted top 20% and the actual top 20% (held out by Amex).

## My Approach

I went with an explicit **Profit = Revenue − Cost** equation rather than a black-box model, because the problem explicitly asks for a "framework or equation" and the card economics from the brief give enough anchors to work with.

**Revenue:**
- Annual fee ($625 mid-point of stated $500–750 band)
- Interchange on total spend (~1.7%)
- Finance charge income on revolving balance (24% APR)

**Cost:**
- Rewards redemption (redeemed points × $0.012/point)
- Benefit/credit utilization (lounge visits, cab credits, entertainment and airline credits — directly from provided features)
- Expected credit loss (risk score × combined revolve + lend exposure × 70% LGD)
- Servicing cost (cancellation and collections call flags)

Each cardmember gets a dollar-denominated profitability score. Top 20% by score = predicted most profitable.

## Results (Public Leaderboard)

| Submission | Score |
|------------|-------|
| v1 | 0.494 |
| v2 | 0.527 |

v2 improvement came from two things: fixing the risk-cost term (f11 was being multiplied only by f17, which is missing for 58% of members and negatively correlated with risk — so risky members with no lend line were getting zero risk cost) and dropping engagement/multi-card revenue terms that weren't grounded in the brief's stated profitability categories.

## Files

```
build_profitability_score.py   — main scoring script
feature_description.csv        — feature name to description mapping
```

Raw data and submission files are not included (proprietary / too large).

## How to Run

You'll need the competition dataset (`campus_challenge_r1_data.csv`) placed in the same folder.

```bash
pip install pandas openpyxl numpy
python build_profitability_score.py
```

Outputs `campus_challenge_r1_submission_vX.xlsx` ready for upload.

## Status

Round 1 is ongoing — still have submissions left and plan to keep iterating on the coefficients and feature selection.
