"""将指定版本的 Ultra-AV OpenACC 两地数据转换为统一前车轨迹。"""
import csv
from collections import defaultdict
from hashlib import sha256
from math import isfinite
from pathlib import Path
from uuid import uuid4


# 来源 https://doi.org/10.6084/m9.figshare.26339512
SOURCES = {
    "Casale": (59770070, "e2e095d6db0b713f1ce7b8c63102242289a6e24cebb4e081c17161e4fb50b5a4"),
    "Vicolungo": (59770088, "7437353e7afe072a3164c21787a689c28f5477d2b616cfc22c0496aa7cc738f1"),
}


def read_tracks(path):
    """保持源文件顺序，先验证采样网格，再归零时间。"""
    groups = defaultdict(list)
    pairs = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            track = int(row["Trajectory_ID"])
            pair = row["ID_LV"], row["ID_FAV"]
            if pairs.setdefault(track, pair) != pair:
                raise ValueError(f"{path.name} 轨迹 {track} 车辆编号变化")
            samples = groups[track]
            time = float(row["Time_Index"])
            speed = float(row["Speed_LV"])
            origin = samples[0][0] if samples else time
            if not isfinite(time) or abs(time - origin - len(samples) / 10) > 1e-6:
                raise ValueError(f"{path.name} 轨迹 {track} 时间戳异常，样本 {len(samples)}")
            if not isfinite(speed) or speed < 0:
                raise ValueError(f"{path.name} 轨迹 {track} 前车速度异常，时刻 {time}")
            samples.append((time, speed))
    for track, samples in sorted(groups.items()):
        yield track, pairs[track], samples[0][0], [speed for _, speed in samples]


def write_table(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def prepare(raw=Path("outputs/openacc_raw"), output=Path("outputs/openacc")):
    records = []
    sources = []
    seen = {}
    staging = output.parent / f".openacc-{uuid4().hex}"
    staging.mkdir(parents=True)
    try:
        for source, (file_id, expected) in SOURCES.items():
            path = raw / f"step3_{source}.csv"
            digest = sha256(path.read_bytes()).hexdigest()
            if digest != expected:
                raise ValueError(f"{path} 与指定版本的 SHA-256 不符")
            sources.append(dict(source=source, filename=path.name, sha256=digest,
                                url=f"https://api.figshare.com/v2/file/download/{file_id}"))
            for track, pair, origin, speeds in read_tracks(path):
                name = f"{source}_{track:03d}"
                filename = f"{name}.csv"
                duration = (len(speeds) - 1) / 10
                min_speed = min(speeds)
                rates = [(b - a) * 10 for a, b in zip(speeds, speeds[1:])]
                first = seen.setdefault(tuple(speeds), name)
                records.append(dict(
                    scenario_id=name, source=source, trajectory_id=track,
                    id_lv=pair[0], id_fav=pair[1], original_start=origin,
                    trajectory=filename, dt=0.1, samples=len(speeds), duration=duration,
                    min_speed=min_speed, max_speed=max(speeds),
                    min_delta_v_per_s=min(rates), max_delta_v_per_s=max(rates),
                    duplicate_of=first if first != name else "",
                    duration_ge_60s=duration >= 60, min_speed_ge_5=min_speed >= 5,
                ))
                with (staging / filename).open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["time", "lead_velocity"])
                    writer.writerows((k / 10, v) for k, v in enumerate(speeds))

        write_table(staging / "sources.csv", sources)
        write_table(staging / "manifest.csv", records)
        output.mkdir(exist_ok=True)
        for record in records:
            filename = record["trajectory"]
            (staging / filename).replace(output / filename)
        for filename in ("sources.csv", "manifest.csv"):
            (staging / filename).replace(output / filename)
    finally:
        for file in staging.glob("*.csv"):
            file.unlink()
        staging.rmdir()
    print(f"{output}: {len(records)} tracks, {sum(r['samples'] for r in records)} samples")


if __name__ == "__main__":
    prepare()
