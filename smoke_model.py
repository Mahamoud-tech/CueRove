"""Optional real-model plumbing test. Downloads weights on first run."""
import tempfile
from pathlib import Path
import time
import cv2
import numpy as np
from search_engine import SearchModel, VideoCache, select_matches


def main():
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "fixture.avi"
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
        if not writer.isOpened():
            raise RuntimeError("Fixture video encoder is unavailable.")
        for i in range(40):
            frame = np.zeros((240,320,3), dtype=np.uint8)
            cv2.rectangle(frame, (i*5,80), (i*5+30,120), (255,255,255), -1)
            writer.write(frame)
        writer.release()
        cache = VideoCache(Path(folder) / "cache")
        _, (frames, ranges) = cache.prepare(path.read_bytes(), ".avi", 2)
        model = SearchModel("cpu")
        result = model.search(frames, ranges, "a white shape moving across a dark background")
        assert len(result) == len(ranges)
        assert all(np.isfinite(item.score) for item in result)
        assert select_matches(result)
        for query in ("", "word " * 200):
            try:
                model.search(frames, ranges, query)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid query was accepted")
        print(f"PASS: decode, cache, actual model scoring and query validation ({time.perf_counter()-started:.1f}s)")
        print("This synthetic fixture does not measure semantic or action accuracy.")


if __name__ == "__main__":
    main()
