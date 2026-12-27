"""通过 python -m simulation.datasets 导出场景清单及轨迹。"""
import argparse
import csv
from dataclasses import asdict
from pathlib import Path

from . import development_set, test_matrix


def export(cases, folder, seed=None):
    folder.mkdir(parents=True, exist_ok=True)
    trajectories = {}
    records = []
    for case in cases:
        filename = "S1.csv" if case.family == "S1" else f"{case.scenario_id}.csv"
        if filename not in trajectories:
            speeds = case.lead_speeds()
            with (folder / filename).open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["time", "lead_velocity"])
                writer.writerows((k / 10, speed) for k, speed in enumerate(speeds))
            trajectories[filename] = len(speeds)
        start, end = case.evaluation_window
        records.append(dict(
            **asdict(case), seed=seed, trajectory=filename, dt=0.1,
            samples=trajectories[filename], evaluation_start=start, evaluation_end=end,
        ))
    with (folder / "manifest.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f"{folder}: {len(records)} scenarios, {len(trajectories)} trajectories")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--count", type=int, default=20)
    args = parser.parse_args()
    if args.count <= 0:
        parser.error("--count 必须为正整数")
    root = Path("outputs/synthetic")
    export(test_matrix(), root / "fixed")
    export(development_set(args.count, args.seed), root / f"dev_{args.seed}_{args.count}", args.seed)
