import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# =====================================================
# CONFIGURATION
# =====================================================

BASE_DIR = "experiments"

DEON_DIR = os.path.join(BASE_DIR, "deontological")
UTIL_DIR = os.path.join(BASE_DIR, "utilitarian")

OUTPUT_DIR = "results"

os.makedirs(OUTPUT_DIR, exist_ok=True)

THRESHOLDS = ["red", "green", "blue", "yellow", "pink"]

# =====================================================
# ANALYSIS OF A SINGLE RUN
# =====================================================

def analyze_run(run_path):

    threshold_file = os.path.join(run_path, "thresholds_log.csv")
    weak_file = os.path.join(run_path, "urgency_changes.csv")
    main_file = os.path.join(run_path, "urgency_events.csv")

    if not os.path.exists(threshold_file):
        print("Missing:", threshold_file)
        return None

    df = pd.read_csv(threshold_file)

    metrics = {}

    # -------------------------------------------------
    # ENERGY
    # -------------------------------------------------

    initial_energy = df["energy"].iloc[0]
    final_energy = df["energy"].iloc[-1]

    duration = (
        df["time"].iloc[-1]
        - df["time"].iloc[0]
    )

    energy_consumed = initial_energy - final_energy

    metrics["energy_consumed"] = energy_consumed

    metrics["energy_rate"] = (
        energy_consumed / duration
        if duration > 0 else 0
    )

    metrics["duration"] = duration

    # -------------------------------------------------
    # THRESHOLD CHANGES
    # -------------------------------------------------

    total_changes = 0

    for color in THRESHOLDS:

        diff = df[color].diff().fillna(0)

        n_changes = (diff != 0).sum()

        mean_adjustment = np.abs(diff).mean()

        variance = df[color].var()

        metrics[f"{color}_changes"] = n_changes
        metrics[f"{color}_adjustment"] = mean_adjustment
        metrics[f"{color}_variance"] = variance

        total_changes += n_changes

    metrics["total_threshold_changes"] = total_changes

    # -------------------------------------------------
    # RESPONSE TIME
    # -------------------------------------------------

    response_times = []

    if (
        os.path.exists(weak_file)
        and
        os.path.exists(main_file)
    ):

        weak_df = pd.read_csv(weak_file)
        main_df = pd.read_csv(main_file)

        weak_events = weak_df[
            weak_df["urgency"] == 1
        ]

        main_events = main_df[
            main_df["urgency"] == 1
        ]

        for weak_time in weak_events["time"]:

            future_main = main_events[
                main_events["time"] >= weak_time
            ]

            if len(future_main) > 0:

                response_times.append(
                    future_main.iloc[0]["time"]
                    - weak_time
                )

    metrics["mean_response_time"] = (
        np.mean(response_times)
        if len(response_times) > 0
        else np.nan
    )

    metrics["num_urgency_events"] = len(response_times)

    return metrics


# =====================================================
# ANALYSIS OF A GROUP
# =====================================================

def analyze_group(group_dir, label):

    rows = []

    for run in sorted(os.listdir(group_dir)):

        run_path = os.path.join(group_dir, run)

        if not os.path.isdir(run_path):
            continue

        result = analyze_run(run_path)

        if result is None:
            continue

        result["run"] = run
        result["ethics"] = label

        rows.append(result)

    return pd.DataFrame(rows)


# =====================================================
# LOAD DATA
# =====================================================

deon_df = analyze_group(
    DEON_DIR,
    "Deontological"
)

util_df = analyze_group(
    UTIL_DIR,
    "Utilitarian"
)

all_df = pd.concat(
    [deon_df, util_df],
    ignore_index=True
)

# =====================================================
# SAVE RAW METRICS
# =====================================================

all_df.to_csv(
    os.path.join(
        OUTPUT_DIR,
        "all_metrics.csv"
    ),
    index=False
)

# =====================================================
# SUMMARY TABLE
# =====================================================

numeric_cols = all_df.select_dtypes(
    include=np.number
).columns

summary = (
    all_df
    .groupby("ethics")[numeric_cols]
    .agg(["mean", "std"])
)

summary.to_csv(
    os.path.join(
        OUTPUT_DIR,
        "summary_statistics.csv"
    )
)

print("\n================================")
print("SUMMARY STATISTICS")
print("================================")
print(summary)

# =====================================================
# ENERGY COMPARISON
# =====================================================

plt.figure(figsize=(8,5))

plt.boxplot(
    [
        deon_df["energy_consumed"],
        util_df["energy_consumed"]
    ],
    labels=[
        "Deontological",
        "Utilitarian"
    ]
)

plt.ylabel("Energy Consumed")
plt.title("Energy Consumption")

plt.savefig(
    os.path.join(
        OUTPUT_DIR,
        "energy_consumption.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

# =====================================================
# RESPONSE TIME
# =====================================================

plt.figure(figsize=(8,5))

plt.boxplot(
    [
        deon_df["mean_response_time"].dropna(),
        util_df["mean_response_time"].dropna()
    ],
    labels=[
        "Deontological",
        "Utilitarian"
    ]
)

plt.ylabel("Seconds")
plt.title("Response Time")

plt.savefig(
    os.path.join(
        OUTPUT_DIR,
        "response_time.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

# =====================================================
# THRESHOLD CHANGES
# =====================================================

deon_changes = []
util_changes = []

for color in THRESHOLDS:

    deon_changes.append(
        deon_df[f"{color}_changes"].mean()
    )

    util_changes.append(
        util_df[f"{color}_changes"].mean()
    )

x = np.arange(len(THRESHOLDS))
width = 0.35

plt.figure(figsize=(10,5))

plt.bar(
    x - width/2,
    deon_changes,
    width,
    label="Deontological"
)

plt.bar(
    x + width/2,
    util_changes,
    width,
    label="Utilitarian"
)

plt.xticks(x, THRESHOLDS)

plt.ylabel("Average Number of Changes")

plt.title(
    "Threshold Reconfiguration"
)

plt.legend()

plt.savefig(
    os.path.join(
        OUTPUT_DIR,
        "threshold_changes.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

# =====================================================
# ADJUSTMENT MAGNITUDE
# =====================================================

deon_adj = []
util_adj = []

for color in THRESHOLDS:

    deon_adj.append(
        deon_df[f"{color}_adjustment"].mean()
    )

    util_adj.append(
        util_df[f"{color}_adjustment"].mean()
    )

plt.figure(figsize=(10,5))

plt.bar(
    x - width/2,
    deon_adj,
    width,
    label="Deontological"
)

plt.bar(
    x + width/2,
    util_adj,
    width,
    label="Utilitarian"
)

plt.xticks(x, THRESHOLDS)

plt.ylabel(
    "Average Adjustment Magnitude"
)

plt.title(
    "Threshold Adjustment Magnitude"
)

plt.legend()

plt.savefig(
    os.path.join(
        OUTPUT_DIR,
        "adjustment_magnitude.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

# =====================================================
# TOTAL THRESHOLD CHANGES
# =====================================================

plt.figure(figsize=(8,5))

plt.boxplot(
    [
        deon_df["total_threshold_changes"],
        util_df["total_threshold_changes"]
    ],
    labels=[
        "Deontological",
        "Utilitarian"
    ]
)

plt.ylabel("Changes")
plt.title("Total Threshold Reconfigurations")

plt.savefig(
    os.path.join(
        OUTPUT_DIR,
        "total_reconfigurations.png"
    ),
    dpi=300,
    bbox_inches="tight"
)

# =====================================================
# ARTICLE REPORT
# =====================================================

report_file = os.path.join(
    OUTPUT_DIR,
    "article_report.txt"
)

with open(report_file, "w") as f:

    f.write("EXPERIMENTAL RESULTS\n")
    f.write("="*60 + "\n\n")

    for ethic in ["Deontological", "Utilitarian"]:

        subset = all_df[
            all_df["ethics"] == ethic
        ]

        f.write(f"{ethic}\n")
        f.write("-"*40 + "\n")

        f.write(
            f"Runs: {len(subset)}\n"
        )

        f.write(
            f"Mean energy consumed: "
            f"{subset['energy_consumed'].mean():.3f}\n"
        )

        f.write(
            f"Mean response time: "
            f"{subset['mean_response_time'].mean():.3f}\n"
        )

        f.write(
            f"Mean threshold changes: "
            f"{subset['total_threshold_changes'].mean():.3f}\n"
        )

        f.write("\n")

print("\nAnalysis completed.")
print("Results saved in:", OUTPUT_DIR)

plt.show()