from pathlib import Path

root = Path("/sys/class/power_supply")

for battery in sorted(root.glob("BAT*")):
    try:
        capacity = (battery / "capacity").read_text().strip()
        status = (battery / "status").read_text().strip()

        if status == "Charging":
            print(f"{capacity}%  ·  Charging")
        elif status == "Full":
            print(f"{capacity}%  ·  Charged")
        else:
            print(f"{capacity}%")

        break
    except OSError:
        continue
