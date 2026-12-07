"""
Natural sleep-epoch detection -- Peleg's direction, 2026-11-29 (replacing
the window-size x threshold-%% matrix approach, see
[[project_cta_aversion_index_2026_11]]-adjacent discussion the same day):
instead of counting how many fixed-size windows clear an arbitrary %%
threshold, find the REAL contiguous sleep bouts directly -- each bout's own
exact start, end, and duration -- then classify "significant sleep" by a
single, direct minimum-duration cutoff on the bout itself, not by two
confounded arbitrary parameters (window size + per-window threshold).

Pipeline:
  1. Forward-fill `undefined` (state=0) seconds with the previous real
     state -- Peleg's rule, 2026-11-29: undefined simply inherits whatever
     was true one second before it. (An earlier version of this pipeline
     also binarized to whole minutes with a 30-45/60 threshold sweep --
     dropped per Peleg's own conclusion, 2026-11-29: binarizing to minutes
     only loses precision for no real benefit once we're detecting real
     contiguous bouts anyway.)
  2. Build `is_sleep` directly on the ~1Hz per-second grid -- no rounding
     to any minute/window grid.
  3. Run-length-encode `is_sleep` to find every contiguous sleep run --
     its real start/end timestamp and exact duration, not rounded to any
     grid.

Usage (np_analysis): python sleep_epoch_detection.py [rat]
"""
import sys
import os

import numpy as np

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'SleepAnalysis'))
from MS_buzcode_analysis import ANIMALS
from training_day_sleep_state_extraction import load_states
from metric_sleep_trajectory import SLEEP_CODES


def forward_fill_undefined(states):
    """undefined (0) seconds inherit the previous real state. Leading
    undefined seconds (no previous state exists) are left as 0 and flagged,
    not guessed."""
    states = np.asarray(states)
    valid = states != 0
    if not valid[0]:
        n_leading = np.argmax(valid) if valid.any() else len(states)
        print(f"[FLAG] first {n_leading} second(s) are undefined with no prior "
              f"state to inherit -- left as undefined (0), not guessed")
    idx = np.where(valid, np.arange(len(states)), 0)
    np.maximum.accumulate(idx, out=idx)
    filled = states[idx]
    filled[~valid & (idx == 0) & ~valid[0]] = 0  # leading run stays undefined
    return filled


def find_sleep_epochs(rat, time_range_s=None):
    """Returns a list of dicts, one per contiguous sleep epoch:
    {start_s, end_s, duration_s, duration_min} -- real bout boundaries,
    not rounded to any window grid.

    A wake-gap-merging variant (treat any interior wake gap shorter than
    some tolerance as a micro-arousal and merge across it) was tried and
    DROPPED, 2026-11-29: Peleg's own sanity check on MS25 found its
    "101.58min epoch" (tolerance=60s) was actually a 101.6min SPAN built by
    chaining 27 separate short wake gaps (11.4min of real wake in total),
    not one genuinely continuous bout -- transitive merging of many small
    gaps in a row manufactures misleadingly long "epochs" that don't
    represent real uninterrupted sleep. Don't resurrect merging without
    solving that chaining problem first (e.g. a cap on gaps merged per
    epoch, or reporting %% actually-asleep within the merged span)."""
    cfg = ANIMALS[rat]
    t, states, _bouts = load_states(cfg['mat_file'])
    if time_range_s is not None:
        start_s, end_s = time_range_s
        mask = (t >= start_s) & (t < end_s)
        t, states = t[mask], states[mask]

    states_filled = forward_fill_undefined(states)
    is_sleep = np.isin(states_filled, SLEEP_CODES)

    change = np.where(np.diff(is_sleep.astype(np.int8)) != 0)[0] + 1
    starts_idx = np.concatenate(([0], change))
    ends_idx = np.concatenate((change, [len(is_sleep)]))

    epochs = []
    for s, e in zip(starts_idx, ends_idx):
        if not is_sleep[s]:
            continue
        end_t = t[e] if e < len(t) else t[-1] + (t[-1] - t[-2])
        duration_s = end_t - t[s]
        epochs.append({'start_s': t[s], 'end_s': end_t, 'duration_s': duration_s,
                        'duration_min': duration_s / 60})
    return epochs


def main():
    rat = sys.argv[1] if len(sys.argv) > 1 else 'MS09'
    epochs = find_sleep_epochs(rat)
    durations = np.array([e['duration_min'] for e in epochs])

    print(f"{rat}: {len(epochs)} contiguous sleep epochs found")
    print(f"  total sleep time: {durations.sum()/60:.2f}h ({durations.sum():.1f} min)")
    print(f"  duration (min): mean={durations.mean():.2f}, median={np.median(durations):.2f}, "
          f"min={durations.min():.2f}, max={durations.max():.2f}")

    print(f"\n  longest 10 epochs (min):")
    for d in sorted(durations, reverse=True)[:10]:
        print(f"    {d:.2f}")

    print(f"\n  how many epochs are >= each duration cutoff:")
    for cutoff in [1, 2, 5, 10, 15, 20, 30, 45, 60]:
        n = int((durations >= cutoff).sum())
        total_min = durations[durations >= cutoff].sum()
        print(f"    >= {cutoff:>3} min: {n:>4} epochs, {total_min/60:.2f}h total")


if __name__ == '__main__':
    main()
