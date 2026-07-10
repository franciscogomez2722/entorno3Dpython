import pandas as pd
import matplotlib.pyplot as plt
import os

os.makedirs("logs/plots", exist_ok=True)

df = pd.read_csv("logs/thresholds_log.csv")

# ---------- Umbrales ----------
plt.figure()

plt.plot(df["time"], df["red"], 
         label="Red", color="red")

plt.plot(df["time"], df["green"], 
         label="Green", color="green")

plt.plot(df["time"], df["blue"], 
         label="Blue", color="blue")

plt.plot(df["time"], df["yellow"], 
         label="Yellow", color="gold")  # mejor que "yellow" puro

plt.plot(df["time"], df["pink"],
         label="Pink", color="magenta")



plt.xlabel("Time (s)")
plt.ylabel("Priority")
plt.title("Threshold dynamics over time")
plt.legend()
plt.grid(True)
plt.savefig("logs/plots/thresholds_vs_time.png")
plt.show()

# ---------- Energía ----------
plt.figure()
plt.plot(df["time"], df["energy"], color="black")
plt.xlabel("Time (s)")
plt.ylabel("Energy")
plt.title("Agent energy over time")
plt.grid(True)
plt.savefig("logs/plots/energy_vs_time.png")
plt.show()


# ---------- Urgencia: Agente débil vs Agente principal ----------

weak_df = pd.read_csv("logs/urgency_changes.csv")
main_df = pd.read_csv("logs/urgency_events.csv")

plt.figure(figsize=(10,5))

plt.step(
    weak_df["time"],
    weak_df["urgency"],
    where="post",
    label="Weak Agent",
    color="red",
    linewidth=2
)

plt.step(
    main_df["time"],
    main_df["urgency"],
    where="post",
    label="Main Agent Detection",
    color="blue",
    linewidth=2,
    linestyle="--"
)

plt.xlabel("Time (s)")
plt.ylabel("Urgency Level")
plt.title("Urgency Changes vs Agent Detection")
plt.yticks([0,1,2,3])
plt.legend()
plt.grid(True)

plt.savefig("logs/plots/urgency_comparison.png")
plt.show()