import multiprocessing as mp

from logger import Logger
from routeoptimizer import RouteOptimizer
from utils import print_time

import gpxpy
import os
from math import radians, sin, cos, atan2, sqrt


@print_time
def process_tracks(logger: Logger, input_directories: list, output_file: str, min_distance: float=10.0, min_angle: float=1.0, save_as_tracks=True):
    route_optimizer = RouteOptimizer(logger)
    route_optimizer.load(input_directories)

    total_distance = route_optimizer.get_total_distance() / 1000.0
    logger.info(f'Total distance: {total_distance:.2f} km')

    route_optimizer.optimize(min_distance, min_angle)

    if save_as_tracks:
        route_optimizer.save_as_tracks(output_file)
    else:
        route_optimizer.save_as_segments(output_file)


def haversine_meters(a, b):
    """Return Haversine distance between two gpxpy point-like objects in meters."""
    lat1, lon1 = map(radians, (a.latitude, a.longitude))
    lat2, lon2 = map(radians, (b.latitude, b.longitude))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 6371000.0 * (2 * atan2(sqrt(h), sqrt(1 - h)))


def merge_test(f1: str, f2: str, f3: str, chunk_len: float = 10.0, coord_round: int = 5):
    """Open each input GPX file, split every original segment into non-overlapping
    chunks no longer than chunk_len meters, compare chunks and remove duplicates,
    then save unique chunks as separate GPXTrackSegment entries into the output file f3.

    - Process files in order (f1 then f2). First occurrence of a chunk is kept.
    - Deduplication is direction-agnostic and uses rounded coordinates (coord_round decimals).
    - Output groups segments by input filename (one GPXTrack per input file).
    """
    gpx_out = gpxpy.gpx.GPX()

    def make_out_track(name):
        return gpxpy.gpx.GPXTrack(name=name)

    def segment_key(chunk):
        coords = [f"{p.latitude:.{coord_round}f},{p.longitude:.{coord_round}f}" for p in chunk]
        fwd = "|".join(coords)
        rev = "|".join(reversed(coords))
        return fwd if fwd < rev else rev

    seen = set()

    for f in (f1, f2):
        with open(f, 'r', encoding='utf-8') as fh:
            g = gpxpy.parse(fh)

        out_track = make_out_track(os.path.basename(f))

        for tr in g.tracks:
            for seg in tr.segments:
                pts = seg.points
                if len(pts) < 2:
                    continue

                i = 0
                n = len(pts)
                while i < n - 1:
                    chunk = [pts[i]]
                    dist_acc = 0.0
                    j = i
                    # accumulate until reaching or exceeding chunk_len or until the segment ends
                    while j < n - 1 and dist_acc < chunk_len:
                        d = haversine_meters(pts[j], pts[j + 1])
                        dist_acc += d
                        j += 1
                        chunk.append(pts[j])
                    # advance without overlap
                    i = j

                    if len(chunk) < 2:
                        continue

                    key = segment_key(chunk)
                    if key in seen:
                        # duplicate chunk -> skip
                        continue

                    seen.add(key)

                    out_seg = gpxpy.gpx.GPXTrackSegment()
                    for p in chunk:
                        out_seg.points.append(gpxpy.gpx.GPXTrackPoint(
                            p.latitude, p.longitude,
                            elevation=getattr(p, 'elevation', None),
                            time=getattr(p, 'time', None)
                        ))
                    out_track.segments.append(out_seg)

        if out_track.segments:
            gpx_out.tracks.append(out_track)

    # write output GPX containing unique chunks as separate segments grouped by input file
    with open(f3, 'w', encoding='utf-8') as out_fh:
        out_fh.write(gpx_out.to_xml())




def main():
    logger = Logger(__name__)
    logger.info(f'Using {mp.cpu_count()} CPUs')

    merge_test(
        r'D:\Projects\travel\1.gpx',
        r'D:\Projects\travel\2.gpx',
        r'D:\Projects\travel\r.gpx'
    )

    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Bicycle'], r'D:\Projects\travel\data\GPX\Visited\Bicycle.gpx')
    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Car'], r'D:\Projects\travel\data\GPX\Visited\Car.gpx')
    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Motorcycle'], r'D:\Projects\travel\data\GPX\Visited\Motorcycle.gpx')

    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Bałkany'], r'D:\Projects\travel\data\GPX\Visited\Balkans.gpx')
    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Czechy'], r'D:\Projects\travel\data\GPX\Visited\Czech.gpx')
    # process_tracks(logger, [r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Słowenia'], r'D:\Projects\travel\data\GPX\Visited\Slovenia.gpx')

    paths = [
        r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Słowacja 1',
        r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Słowacja 2',
        r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Słowacja 3',
        r'D:\Projects\travel\data\GPX\Recorded\Motorcycle\BMW F 800 GS\Słowacja 4',
    ]

    # process_tracks(logger, paths, r'D:\Projects\travel\data\GPX\Visited\Slovakia.gpx')


if __name__ == '__main__':
    main()
