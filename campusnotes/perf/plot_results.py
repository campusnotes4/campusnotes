"""Draw 'response time vs users' from Locust's *_stats_history.csv files.

Run after the two load tests:   python perf/plot_results.py
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def load(path):
    seconds, users, p95 = [], [], []
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    start = int(rows[0]["Timestamp"])
    for r in rows:
        if r["95%"] == "N/A":
            continue
        seconds.append(int(r["Timestamp"]) - start)
        users.append(int(r["User Count"]))
        p95.append(float(r["95%"]))
    return seconds, users, p95


s1, u1, before = load("perf/results/run1_before/campusnotes_stats_history.csv")
s2, u2, after = load("perf/results/run2_after/campusnotes_stats_history.csv")

fig, ax = plt.subplots(figsize=(9, 4.5))
ax.plot(s1, before, color="#9a9a9a", label="Before fix (run 1)")
ax.plot(s2, after, color="#2463eb", label="After fix (run 2)")
ax.axhline(2000, color="#c0392b", linestyle="--", linewidth=1)
ax.text(1, 2030, "NFR-2 limit: 2,000 ms", color="#c0392b", fontsize=9)
ax.set_xlabel("Seconds since start")
ax.set_ylabel("95th percentile response time,\nall requests (ms)")
ax.set_ylim(0, 2300)
ax2 = ax.twinx()
ax2.plot(s2, u2, color="black", linewidth=0.8, linestyle=":", label="Virtual users")
ax2.set_ylabel("Virtual users")
ax2.set_ylim(0, 60)
lines = ax.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
labels = ax.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
ax.legend(lines, labels, loc="upper left", bbox_to_anchor=(0.0, 0.84), frameon=False)
ax.set_title("CampusNotes load test: response time vs users (Locust, 50 users)")
fig.tight_layout()
fig.savefig("perf/results/response_time_vs_users.png", dpi=150)
print("saved perf/results/response_time_vs_users.png")
