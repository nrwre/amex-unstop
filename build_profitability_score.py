"""
American Express Campus Challenge 2026 - Round 1
Customer Profitability Framework for the Premier Card

Builds an explicit Profit = Revenue - Cost equation per cardmember from the
23 provided attributes, ranks all 500K members by estimated profitability,
and writes the filled submission template.
"""

import numpy as np
import pandas as pd

DATA_PATH = "6a3eb196bc7a3_campus_challenge_r1_data.csv"
TEMPLATE_PATH = "6a3cb64c7cae4_campus_challenge_r1_submission_template.xlsx"
OUTPUT_PATH = "campus_challenge_r1_submission_v2.xlsx"

# ---------------------------------------------------------------------------
# 1. Load data
# ---------------------------------------------------------------------------
df = pd.read_csv(DATA_PATH)

# ---------------------------------------------------------------------------
# 2. Missing value treatment
#    Missingness in this dataset is concentrated and structural (e.g. f6-f10
#    are missing together, f17/f18 missing for >50% of members) -> it reflects
#    "product/feature not used / not applicable", not random noise.
#    -> Impute usage, spend, points and credit fields with 0 (no activity).
#    -> Impute the risk score (f11) with the population median, since an
#       unknown risk score should not be treated as "zero risk".
# ---------------------------------------------------------------------------
zero_fill = ["f4", "f5", "f6", "f7", "f8", "f9", "f10", "f12", "f13", "f14",
             "f15", "f16", "f17", "f18", "f19", "f20", "f21", "f22", "f23"]
for c in zero_fill:
    df[c] = df[c].fillna(0)
df["f11"] = df["f11"].fillna(df["f11"].median())

# ---------------------------------------------------------------------------
# 3. Revenue components
# ---------------------------------------------------------------------------
ANNUAL_FEE = 625.0                 # mid-point of $500-750 fee band
INTERCHANGE_RATE = 0.017           # blended merchant interchange on spend
REVOLVE_APR = 0.24                 # annualized finance-charge rate on revolve balance

annual_fee_revenue = pd.Series(ANNUAL_FEE, index=df.index)
interchange_revenue = df["f5"] * INTERCHANGE_RATE
interest_revenue = df["f1"] * REVOLVE_APR

revenue = annual_fee_revenue + interchange_revenue + interest_revenue

# ---------------------------------------------------------------------------
# 4. Cost components
# ---------------------------------------------------------------------------
POINT_COST = 0.012                 # issuer cost per rewards point redeemed
LOUNGE_COST = 40.0                 # cost per lounge visit
CAB_CREDIT = 15.0                  # monthly cab credit cost
CALL_COST = 25.0                   # cost per routine cancellation call (binary flag)
COLLECTIONS_CALL_COST = 250.0      # cost + distress/default-risk loading per collections call (binary flag)
LGD = 0.70                         # loss given default on lending/revolve exposure

rewards_redemption_cost = df["f21"] * POINT_COST
benefit_cost = LOUNGE_COST * df["f13"] + CAB_CREDIT * df["f15"] + df["f16"] + df["f14"]
# f11 (risk score) is negatively correlated with f17 (issuer already limits lend
# exposure for risky members), so use f1 + f17 as combined exposure -> risk shows
# up even for members whose lend-line product is absent (f17 missing -> 0).
risk_cost = df["f11"] * (df["f1"] + df["f17"]) * LGD
servicing_cost = CALL_COST * df["f2"] + COLLECTIONS_CALL_COST * df["f3"]

cost = rewards_redemption_cost + benefit_cost + risk_cost + servicing_cost

# ---------------------------------------------------------------------------
# 5. Profitability score and ranking
# ---------------------------------------------------------------------------
df["profitability_score"] = revenue - cost
df["profitability_rank"] = df["profitability_score"].rank(ascending=False, method="first")

n = len(df)
top20_cutoff = int(np.ceil(0.20 * n))
df["top20_flag"] = (df["profitability_rank"] <= top20_cutoff).astype(int)

print("Score stats:\n", df["profitability_score"].describe())
print("\nTop 20% threshold score:", df.loc[df["top20_flag"] == 1, "profitability_score"].min())
print("Top 20% count:", df["top20_flag"].sum(), "/", n)

# ---------------------------------------------------------------------------
# 6. Write submission file from the official template
# ---------------------------------------------------------------------------
predictions = df[["id", "profitability_score"]].rename(columns={"id": "ID", "profitability_score": "Prediction"})

framework_rows = {
    "Variables Used": "f1 (avg revolve balance), f2/f3 (cancellation & collections call flags), f5 (total spend), "
        "f11 (risk score), f13-f16 (lounge/cab/entertainment/airline benefit usage), f17 (lend line exposure), "
        "f21 (points redeemed). These directly drive the equation, matching the four categories called out in the "
        "brief (spend behavior, revolving patterns, riskiness, benefit utilization). The remaining attributes "
        "(f4, f6-f10, f12, f18-f20, f22-f23) were evaluated but dropped from v2 (see Additional Notes) since they "
        "are either redundant with the included drivers or introduce assumptions not grounded in the stated card "
        "economics. id is excluded throughout.",
    "Profitability Equation": "Profitability = Revenue - Cost, where:\n"
        "Revenue = AnnualFee(625) + f5*0.017 (interchange) + f1*0.24 (revolve interest)\n"
        "Cost = f21*0.012 (rewards redemption) + 40*f13 + 15*f15 + f16 + f14 (benefit/credit cost) "
        "+ f11*(f1+f17)*0.70 (expected credit loss) + 25*f2 + 250*f3 (servicing & collections cost)",
    "Prediction Logic": "Each cardmember is scored with the equation above. Members are ranked descending by score; "
        "the top 20% by rank are flagged as the most profitable cardmembers. The submitted Prediction column is the "
        "continuous profitability score (used for ranking); the implied top-20% set is the prediction.",
    "Variable Selection Logic": "Variables map directly to the four categories named in the brief: spend behavior "
        "and revolving patterns drive revenue (interchange on f5, finance-charge income on f1); benefit utilization "
        "(f13-f16) and riskiness (f11) drive cost. Cancellation/collections call flags (f2/f3) are added as a "
        "servicing-cost and attrition-risk signal, and redeemed points (f21) as the realized rewards-funding cost. "
        "v1 also included engagement (f12/f22/f23) and multi-card (f19/f20) revenue proxies; these were dropped in "
        "v2 because they are not part of the brief's four named profitability drivers and likely added noise to "
        "the ranking versus the held-out ground truth.",
    "Coefficient/Weight Derivation": "Coefficients are anchored to the published Premier Card economics in the brief: "
        "$500-750 annual fee (mid-point used), $150-350 benefit credit bands, industry-standard interchange (~1.5-2%), "
        "card revolve APR (~24%), and a point value of ~1-1.2 cents (per the 1 point = 1-2 cents transfer-partner "
        "guidance, issuer-side cost taken near the low end). Risk loss-given-default (70%) and per-event servicing "
        "costs ($25 routine call / $250 collections call) follow standard card-issuer cost benchmarks.",
    "Feature Transformations": "Missing values in usage/spend/points/credit fields are imputed with 0 (missingness "
        "is structural - product/benefit not used). f11 (risk score) is imputed with the population median. "
        "f11 is multiplied by (f1+f17) rather than f17 alone: f11 and f17 are negatively correlated (issuers cap "
        "lend exposure for risky members), so f17 alone mutes the true risk signal for the riskiest members and is "
        "also missing for >50% of members; f1 (revolve balance, complete for all members) restores a usable "
        "exposure base for everyone. No outlier capping or scaling is applied so the score stays interpretable.",
    "Business Logic": "A cardmember is profitable when the revenue they generate for the issuer (annual fee, "
        "interchange on spend, finance-charge income on revolving balances) exceeds the cost of serving them "
        "(rewards funding, benefit/credit redemption, expected credit loss on revolve/lend exposure, and "
        "servicing/attrition cost signaled by cancellation and collections calls). High spenders with moderate, "
        "well-priced revolve, low benefit drain, low risk, and no collections calls rank highest; low-spend, "
        "high-risk, high-benefit-utilization, collections-flagged members rank lowest.",
    "Assumptions": "Flat $625 annual fee for all members; uniform interchange rate of 1.7% on total spend; 24% "
        "annualized APR on revolving balances; point cost of 1.2 cents per point redeemed; combined revolve + lend "
        "exposure (f1+f17) times risk score (f11) times a 70% loss-given-default approximates expected credit loss; "
        "a cancellation-call flag costs $25 and a collections-call flag costs $250 (routine servicing cost plus a "
        "default-risk loading).",
    "Validation Approach": "Internal checks: score distribution and top-20% cutoff were inspected for reasonableness; "
        "sign and direction of every coefficient were checked against the stated business logic (e.g. higher risk "
        "score and a collections-call flag strictly reduce the score); correlations between candidate drivers were "
        "checked (e.g. f11 vs f17) to avoid a term being muted or double-counted; the equation uses only the provided "
        "attributes, excludes id, and is run on all 500,000 unique identifiers without altering the underlying data. "
        "v1 of this framework (which additionally included engagement and multi-card revenue proxies) scored 0.494 "
        "on the public leaderboard; v2 narrows the equation to the four categories explicitly named in the brief and "
        "fixes the risk-exposure term, intended to reduce noise versus the held-out ground truth.",
    "Additional Notes (Optional)": "The framework is intentionally a transparent, auditable equation (rather than a "
        "black-box model) so each driver of profitability is traceable to a specific Premier Card economic lever, "
        "and the weights can be re-calibrated directly if Amex shares true cost/revenue benchmarks in later rounds. "
        "f4 (rewards points balance), f6-f10 (spend sub-categories), f12 (logins), f18 (a near-duplicate of f17, "
        "corr=0.90), f19/f20 (account/card counts) and f22/f23 (email engagement) were tested in v1 but removed in "
        "v2 as they are either redundant with included drivers or speculative revenue proxies outside the brief's "
        "four stated categories.",
}

with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
    predictions.to_excel(writer, sheet_name="Predictions", index=False)
    framework_df = pd.DataFrame(
        {"Section": list(framework_rows.keys()), "Response": list(framework_rows.values())}
    )
    framework_df.to_excel(writer, sheet_name="Profitability Framework", index=False)

print("\nWrote", OUTPUT_PATH)
