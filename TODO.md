# TODO / Project Tracker

Living backlog for ProjectPeleg. See [README.md](README.md) for background and
terminology. Update this file as tasks are added, started, or finished — don't
let status live only in chat.

## Blocked / external

- [ ] **Full-recording Kilosort** for baseline (day 1) and extinction (day 3) —
      currently unavailable per Anan Moran. Unblocks: any within-unit
      before/after-CTA GC comparison. Re-check status periodically; this is the
      single biggest constraint on the project's scope right now.
- [x] ~~MS25: which Kilosort output is the real final one~~ — resolved
      2026-11-05 via Mai/Alina's own `sessions.py`: `kilosort4_1_23h_to_end_stock`
      (129 units) is the real one, not the 49-unit alternative. Mirrored to
      `Z:\Peleg\MS25\MS25_Spike_Sorted_Data\` and added to `ANIMALS` with
      PROVISIONAL `gc_bounds_um` (Mai's own file marks it `provisional=True`).
      See "Done" below (cross-rat Fano factor matrix effort).
- [ ] **MS23: Experiment/Control group assignment unknown** — found
      2026-11-29 while building the Aversion Index: `np_data.xlsx`'s own
      `group` column for MS23 reads "Group not assigned yet (per
      LAB_NOTES.md)". MS23 has full usable sleep/drinking/AI data otherwise
      (AI=0.556, sleep=53.3% of the common window) — only the group label is
      missing from the lab's own records. Every script touching MS23 must
      special-case it as Unassigned, never default it to 'Experiment'. Ask
      Mai/Anan. (Separate from MS23's older, still-open exclusion from the
      neural/Fano matrices for having no `gc_bounds_um`.)

## Data inventory & organization (MS08 / MS09 / MS11 only)

These are the three animals with a **full recording** and completed buzcode
sleep-scoring — the only ones in active discussion right now. (MS18, MS23, and
others exist on the lab share too, but are out of scope here: MS18 went through
a different, non-buzcode pipeline; the rest aren't organized yet.)

**Standing process (2026-09-17):** data-completeness/organization work is not
MS08-only by default. When a gap like the ones below gets fixed for one
animal (a stale `Z:\Peleg` copy, missing spike-sorted data, a new per-animal
analysis script/output), add a matching follow-up item for MS09 and MS11 (and
future animals) here rather than treating the MS08 fix as the end of it —
see the two "not yet checked" items below for the current instances of this.

Current state on `Z:\Peleg` (`smb://anannas/data/Peleg`), as of 2026-09-16 —
**all three now follow the exact same 3-folder pattern and naming**
(`MS_<NN>_Raw_Data` / `MS<NN>_Buzaki_results` / `MS<NN>_buzcode_analysis`):

| Animal | Session scored | Raw data folder | Buzcode results folder | Plots folder |
|---|---|---|---|---|
| MS08 | `hab3toExp`, ~73h (confirmed via video length) | `MS_08_Raw_Data\` | `MS08_Buzaki_results\` | `MS08_buzcode_analysis\` (74 plots) |
| MS09 | `hab3_ext`, ~73h | `MS_09_Raw_Data\` | `MS09_Buzaki_results\` | `MS09_buzcode_analysis\` (73 plots) |
| MS11 | `hab3`, ~73h — buzcode scoring is labeled "hab3" but actually spans the full hab3-to-extinction recording, same as MS08/MS09 (corrected 2026-09-22, see below) | `MS_11_Raw_Data\` | `MS11_Buzaki_results\` | `MS11_buzcode_analysis\` (74 plots) |

Concrete follow-ups:

- [x] ~~Copy MS08's buzcode results to `Z:\Peleg\MS08`~~ — done 2026-09-15:
      created `MS08_Buzaki_results\` with all 5 `.mat` files, the `.xml`, and
      `StateScoreFigures\`, copied from `diskh2`. Also moved MS08's raw files
      (already sitting flat in the folder) into the pre-existing
      `MS_08_Raw_Data\`.
- [ ] **Add a pointer note inside `MS08_Buzaki_results`** — the one thing that
      didn't copy over was the `.lfp` file itself, because on `diskh2` it's a
      Unix symlink to the raw `.lf.bin`, and SMB shares can't hold symlinks
      (`cp: cannot create symbolic link ... Operation not supported`). The raw
      data it pointed to now lives in `MS_08_Raw_Data\` instead — worth a short
      text note in `MS08_Buzaki_results\` saying so, so it's not a silent gap.
- [x] ~~Standardize the raw-data/results folder naming~~ — done 2026-09-16:
      renamed `MS09_Raw_Data`→`MS_09_Raw_Data`, `MS11_raw_data`→`MS_11_Raw_Data`,
      `MS11-buzaki_pipeline_results`→`MS11_Buzaki_results`, and
      `MS11_hab3_buzcode_analysis`→`MS11_buzcode_analysis`, matching MS08's
      pattern exactly. As a direct consequence, fixed 6 now-stale hardcoded
      paths in `SleepAnalysis/MS_buzcode_analysis.py` (`SYNC_FILE`,
      `TASTE_FILES`, `OUT_DIR`) that pointed at the old MS11 folder names.
      **Not yet fixed**: the separate copy at `Z:\Peleg\ImportantScripts\MS_buzcode_analysis.py`
      still has the old paths — another argument for resolving the
      source-of-truth item below.
- [x] ~~Reconcile MS11's shorter scored span~~ — resolved 2026-09-22: it
      wasn't shorter. The `SleepState.states.mat` itself already spans the
      full ~73h (confirmed independently via `sleep_sanity_check.py`'s
      73.03h recording-span readout, matching MS08/MS09); only the *session
      label* ("hab3") and the assumption built on it ("no Training day")
      were wrong — see the MS11-Training-day item above for the fix.
- [x] ~~Sync MS08's corrected (theta-channel-370) buzcode output to
      `Z:\Peleg`~~ — done 2026-09-17: `Z:\Peleg\MS08\MS08_Buzaki_results\` had
      gone stale after the 2026-09-16 theta-channel fix (it still held the
      channel-65 scoring from 2026-09-15's original sync). Re-synced all 5
      `.mat` files + the `SWTHChannels.jpg` figure from `diskh2`, verified
      byte-identical by size.
- [x] ~~Check MS09/MS11 for the same rerun-then-forgot-to-sync gap~~ —
      checked 2026-09-17: MS09 does **not** have a working alternate channel
      after all. Channel 295 (highest raw theta power, from
      `find_theta_channel.m`) turned out to be a licking/movement artifact
      (theta rose *with* EMG, `sleep_sanity_check.py` showed REM at an
      implausible 33% and video movement during "REM" nearly matching WAKE).
      Channel 107 (found via a follow-up theta-vs-EMG decoupling scan,
      correlation in the *correct* direction) gave a near-identical result —
      turned out its theta-ratio distribution isn't actually bimodal, so
      buzcode's threshold degenerated to 0 for both attempts. **MS09 is
      reverted to its original channel 65** (verified via `sleep_sanity_check.py`:
      back to REM 1.8%, matching the pre-fix baseline) — no channel tested so
      far gives it a clean theta split, unlike MS08. MS11's equivalent
      channel-81 test/revert happened later (see "Applied and tested MS11's
      channel-81 theta-channel candidate" below), same outcome, reverted to 65.
      **Resolved 2026-09-22 (Peleg's explicit call): `Z:\Peleg\MS09\MS09_Buzaki_results\`
      (July 5) and `Z:\Peleg\MS11\MS11_Buzaki_results\` (June 24) are
      deliberately left untouched, not re-synced from `diskh2`.** Both predate
      every one of the failed channel experiments above and already hold the
      channel-65 baseline scoring that both animals were ultimately reverted
      back to — Peleg considers these **the most accurate results for MS09
      and MS11**, not stale files needing a refresh. Don't overwrite them with
      a "fresher" `diskh2` copy; this is an intentional exception to the
      general "keep `Z:\Peleg` in sync with `diskh2`" rule, specific to these
      two files.
- [x] ~~Mirror MS08's raw spike-sorted data onto `Z:\Peleg`~~ — done
      2026-09-17: it previously lived only on `Z:\Mai\MS08\MS08_hab3toExp_g1\`
      (a different share). Added `Z:\Peleg\MS08\MS08_Spike_Sorted_Data\` with
      the minimal raw set Peleg's own PSTH analysis actually reads --
      `spike_times.npy`, `spike_clusters.npy`, the `cluster_*.tsv` label
      files, `good_units.csv`/`good_units_info.json`, both
      `blocks_by_day_*.json` block-timing files, and the `imec0.ap.meta`
      (AP sample rate) -- verified byte-identical by size. Deliberately
      **not** mirrored: Mai's derived analysis tables
      (`kilosort4_23_49h_mai/analysis/`) and ~50GB of extra Kilosort
      byproducts (`pc_features.npy` etc.) nobody here reads, and the raw
      video/AP-band binary (~80GB, `diskh2`-only) -- Peleg confirmed these
      aren't needed right now.
- [x] ~~Codify the real `SleepScoreMaster` invocation~~ — done 2026-09-15:
      copied `Z:\Peleg\MS11\run_sleep_score.m` into
      `SleepAnalysis/run_sleep_score.m` (git-tracked), with a header noting it's
      MS11-specific — channel 65 was **manually chosen** for SW/Theta detection
      (not buzcode's auto-default), so picking a good channel per animal is a
      required manual step before scoring a new rat.
- [x] ~~Decide the source of truth for the Python scripts~~ — decided
      2026-09-16, then **revised same day**: the git repo
      (`ProjectPeleg/SleepAnalysis`/`Registration`) is the **sole** source of
      truth. `Z:\Peleg\ImportantScripts\` is now considered obsolete/irrelevant
      — it is *not* maintained as a mirror going forward (the earlier plan to
      manually re-sync it is dropped). It was synced once on 2026-09-16 before
      this decision, so it isn't currently stale, but no future git changes
      will be propagated there. Leave the folder as-is on disk; don't delete it
      unless asked.

## Data inventory — all rats (as of 2026-09-29)

Goal set 2026-09-24: every rat with a folder in `Z:\Peleg` gets (a) its full
LF band on the **NPdata3** 10TB disk and (b) a `MS_<NN>_Raw_Data\` folder
matching the MS08/MS09/MS11 template. Which physical disk holds each rat's
raw recording is documented in `Z:\Mai\disk_contents.md` (by disk serial).

**`MS_<NN>_Raw_Data\` template** (learned from MS08/MS09/MS11):
`<run>_t0.imec0.lf.bin` + `.lf.meta`; `<run>_tcat.nidq.xd_0_{1,2,3,4}_0[_corr].txt`
(Water / Sucrose / NaCl / CA event times; `_corr` = TPrime-corrected onto the
probe clock); `<run>_tcat.nidq.xd_0_7_0[_corr].txt` (camera-frame sync);
the session `.mp4`; `<animal>_VideoMovement.npy`. Mai's source videos live in
`Z:\Mai\vids\<rat>\`; nidq files in `Z:\Mai\MS<NN>\<run>\`.

**MS16 and MS19 excluded and deleted from `Z:\Peleg` (2026-09-24)** — per
Mai's `track.txt`: MS16 never ran the protocol (head-fixer failures, one
~8.6h session, perfused); MS19's recording was stopped on Training day before
LiCl (bad signal, rat died under anesthesia). MS19's LF copy on NPdata3 was
deleted too; its original raw data is untouched on Mai's disk
WD-WX22A82N3LLN.

| Rat | nidq 1–4 | xd_0_7 | Video (on NPdata3) | VideoMovement (`Z:\Peleg`) | LF on NPdata3 | Training-day window* |
|---|---|---|---|---|---|---|
| MS08 | ✅ | ✅ corr | ✅ | ✅ | ✅ 73.2h | ✅ full |
| MS09 | ✅ | ✅ corr | ✅ `_clean` | ✅ | ✅ 72.9h | ✅ full |
| MS11 | ✅ | uncorrected only | ✅ | ⚠️ night 1 black | ✅ 73.0h | ✅ full |
| MS14 | ✅ | ⚠️ corr truncated → use uncorrected | ✅ `_clean` (repaired) | ✅ | ✅ 72.9h | ✅ full |
| MS15 | ✅ | ✅ corr | — none recorded | — n/a | ✅ 72.7h | ✅ full |
| MS18 (hab3toExt only) | ✅ | ✅ | ✅ | ✅ | ✅ 48.2h | ✅ full |
| MS20 | ✅ | ✅ recreated (see note) | ✅ | ✅ | ✅ 72.3h | ✅ full |
| MS21 | ✅ | ✅ | ✅ | ✅ | ✅ 72.8h | ✅ full |
| MS22 | ✅ | ✅ | ✅ | ✅ | ✅ 72.7h | ✅ full |
| MS23 | ✅ | ✅ | ✅ | ✅ | ✅ 72.8h (from `.lf.cbin`, SHA1-verified) | ✅ full |
| MS24 | ✅ hab3toExt + CTAtoExt | ✅ both | ✅ ×2 | ✅ ×2 (`MS24_hab3toExt_` / `MS24_CTAtoExt_VideoMovement.npy`) | ✅ 18.5h + 48.2h | ⚠️ first 57 min missing |
| MS25 (hab3toExt only) | ✅ | ✅ | ✅ | ✅ | ✅ 40.5h | ✅ full |

\*Peleg's key window (2026-09-29): **09:00 on Training day until 1h after the last
Training-day session ends** (~01:07 next day; 7 sessions, the last ~23:57–00:08).

**Where things live now (final layout, 2026-09-29):**
- **NPdata3** (10TB, serial JEH8AA4N): `MS<NN>\<run>_t0.imec0.lf.bin` + `.lf.meta` +
  the session `.mp4`. Every `lf.bin` checked = `.meta` `fileSizeBytes` (strip the
  CRLF `\r` first) and head/tail-1GiB md5 = source.
- **`Z:\Peleg\MS<NN>\MS_<NN>_Raw_Data\`**: nidq event files, `xd_0_7` sync,
  camera `.csv` where it exists, `<rat>_VideoMovement.npy`. **No videos and no LF
  here any more** — videos were *moved* to NPdata3 (each byte-verified before the
  `Z:\Peleg` copy was deleted, ~370 GB freed). MS08/09/11 still also keep their LF
  in `Z:\Peleg` (they did before this effort).
- **`diskh2`** local backups (keep, per Peleg): `/media/anan/diskh2/MS<NN>_video/`
  (MS18, MS20–MS25; MS24 as `MS24_hab3toExt_video` / `MS24_CTAtoExt_video`),
  `/media/anan/diskh2/MS14/` (repaired MS14 video), `/media/anan/diskh2/MS20_nidq/`
  (MS20 raw nidq.bin used to recreate line 7).
- Out of scope by Peleg's decision: anything after the extinction day (MS18
  `Ext2End_v3`, MS25 `ext2end1`); MS16/MS19 excluded; MS17 never in the protocol
  (moved to Oren's experiment).

Open follow-ups:

- [x] ~~MS18 lf.bin~~ — appeared on disk 72K0A087FWTG on 2026-09-29 (restored there
      after our 2026-09-27 search found only `ap.bin` + `lf.meta`; file date 28/11/2025
      10:00, size = `.meta` `fileSizeBytes`). Copied to NPdata3 and verified the same day.
- [ ] **MS21 LiCl time** — not written in `track.txt`; Block 1 is doubled (47
      sucrose / 24 each other: first session lost balloon pressure, repeated at
      rec 25:08), so the "5 min after Block 1's last tastant" rule gives a wrong
      ~10:59. **Ask Mai** for the real injection time before any MS21 LiCl-aligned
      analysis.
- [ ] **MS22 Hab3 taste delivery** — per `track.txt` the balloon pressure was zero
      and in some Hab3 sessions no taste was delivered, but nidq still logs every
      valve opening (10/block). **Ask Mai** which sessions, or detect from licking
      / GC responses, before using Hab3 responses as a baseline.
- [ ] **MS24 Hab3 night gap** — `hab3toExt` LF holds only 18.5h (its meta says
      24.4h with `fileSizeBytes=0`: recording cut off ~04:00 on 1/7, meta never
      finalised); `CTAtoExt` starts 09:57. So **no LF 1/7 04:00–09:57** (Hab3 night
      and the first 57 min of the Training-day window); video is continuous.
- [ ] **MS25 LF ends at 40.5h** (30/7 02:08) though its video runs 48.1h — the
      key Training-day window is fully covered; only the rest of that night is missing.
- [ ] **MS14 `xd_0_7_0_corr.txt` is truncated** (to 61,844 s of 262,452 s) — use the
      complete uncorrected `xd_0_7_0.txt` (frame k = pulse k for the `_clean` video).
- [ ] **MS11 `xd_0_7_0_corr.txt`** doesn't exist (Mai's TPrime run only did lines
      1–4) — keep using the uncorrected file; could be recreated the same way as
      MS20's if ever needed.
- [ ] **MS11 video is black for most of night 1** — `MS11_VideoMovement.npy` is ~0
      for recording hours 13–21 (frames are black; camera/IR off). Treat as
      *missing*, not rest, in movement-based checks — add a black-frame mask shared
      by all rats. All other rats checked: no black hours.
- [ ] **MS15 has no video** (confirmed by Mai) → movement-based checks use
      EMG-from-LFP only for MS15.
- [x] ~~Next step: buzcode sleep scoring on every rat~~ — **done 2026-09-29 → 2026-10-06,
      see the dedicated "Done in the buzcode-scoring effort" block below.** All 13
      rat-sessions (MS08, MS09, MS11, MS14, MS15, MS18, MS20, MS21, MS22, MS23,
      MS24×2, MS25) now have finalized WAKE/NREM/REM states and synced hypnograms.

Done in this data-collection effort (2026-09-24 → 2026-09-29):

- [x] **Final check 2026-09-29:** every `lf.bin` on NPdata3 re-checked against its
      `.meta` (all match; MS24 `hab3toExt` meta has `fileSizeBytes=0` by design of the
      04:01 cut-off), every rat's video present (MS15 has none), no partial/temp files
      left; all source disks unmounted.
- [x] LF collected on NPdata3 for all 12 rats, one at a time (parallel copies onto
      the same HDD dropped to ~13 MB/s). MS23's LF was mtscomp-compressed on Mai's
      disk Y190A1K8FWTG → decompressed onto NPdata3 (mtscomp installed privately in
      Claude's scratchpad) and **SHA1 = the original's** stored in Mai's `.lf.ch`.
- [x] Videos moved to NPdata3 for every rat with a video; `Z:\Peleg` copies deleted
      only after a full `cmp`. MS09's broken original stays only at Mai.
- [x] VideoMovement for MS11, MS14, MS18, MS20–MS25 (MS24 as two files), from local
      `diskh2` copies (faster than over the NAS); each output checked for zeros/NaN.
- [x] MS14 video repaired (camera ran 12 days, no `moov`) with
      `SleepAnalysis/repair_mp4_no_moov.py` (SPS/PPS from MS11's same-settings
      video, no re-encode; `-use_editlist 0` so no frames vanish), trimmed to
      6,526,137 frames (72.51h), frame k = sync pulse k.
- [x] MS20 `xd_0_7` recreated from its raw `nidq.bin` (Mai's CatGT skipped line 7);
      see `MS_20_Raw_Data\MS20_xd_0_7_NOTE.txt`.
- [x] MS24 `CTAtoExt` nidq (lines 1–4 + 7, `_corr`) copied into `MS_24_Raw_Data\`;
      MS21/MS22/MS23 camera `.csv` copied.
- [x] MS16/MS19 excluded and their `Z:\Peleg` folders deleted; the shared
      registration atlas moved to `Z:\Peleg\Atlas\` and the MS21 viewer fixed.

Done in the buzcode-scoring effort (2026-09-29 → 2026-10-04) — ran
`find_theta_channel.m` / `run_sleep_score.m` / `sleep_sanity_check.py` /
`MS_buzcode_analysis.py` (all already-shared, `ANIMALS`-config'd scripts,
extended with an entry per rat, not copied) on every rat with raw data ready:

- [x] **MS14, MS18, MS20, MS21, MS22, MS23, MS24 (both segments), MS25**
      scored. Of these, **MS08, MS09, MS11, MS22, MS23, MS24_hab3toExt
      ended up with a genuine, buzcode-validated theta split** (nonzero
      `THthresh`, a real bimodal dip found) — MS22 and MS24_hab3toExt only
      after their first-choice theta channel (found by `find_theta_channel.m`)
      failed and the SW-channel fallback (65) worked instead.
- [x] **Root-caused a real buzcode bug, not just "our channel picks are
      bad"**: `ClusterStates_GetMetrics.m` hard-codes `THthresh=0` whenever
      no bimodal split is found (even after retrying with NREM excluded),
      and the line that would recompute `REMtimes` for that fallback branch
      is commented out in buzcode's own source — so REM silently becomes
      "not moving and low SW power," no theta signal involved at all.
      Affected **7 of 13 rats checked**: MS14, MS15, MS18, MS20, MS21,
      MS23 (before its fix), MS24_CTAtoExt. Added an explicit
      `check_theta_threshold()` to `sleep_sanity_check.py` (now the first
      thing it reports) so this never goes unnoticed again.
- [x] Built **`manual_theta_threshold.m`** (forces a chosen `THthresh` by
      reusing already-computed metrics — seconds, not a 2h+ rescore) and
      **`video_correct_rem.py`** (vetoes any REM timepoint whose independent
      video-movement signal is too high, reclassifying it to WAKE). Standard
      combined method now: theta threshold = that rat's own thratio
      `mean + 1*SD`, then the video correction on top.
- [x] Applied the combined method to **MS14, MS21, MS23, MS25, MS24_CTAtoExt**
      (MS25 despite already having a real automatic threshold — Peleg wanted
      consistency). Result is a real, usable fix for MS23 (REM 6.3%, in
      range, passes every check); for MS14/MS21/MS25/MS24_CTAtoExt it leaves
      REM quantitatively flagged low/fragmented, which Peleg explicitly
      accepted anyway over the alternatives ("REM doesn't have to be high").
      **MS09/MS11's pre-existing sparse-REM caveat (probe placement) stands
      unchanged** — not re-touched this round.
- [x] All finalized rats' hypnogram+spectrogram+distribution plots
      (`MS_buzcode_analysis.py` output) synced to each rat's own
      `Z:\Peleg\<rat>\<rat>_buzcode_analysis\` (or `<segment>_buzcode_
      analysis\` for MS24's two segments) — same folder as the sanity-check
      summary PNG, matching the original MS08/09/11 convention.
- [x] **Found 2026-10-04**: `MS24_CTAtoExt` (not `MS24_hab3toExt`) is the
      segment that actually contains the real Training day / LiCl injection
      — its own block 1 (00:17:51 into the segment) is the baseline-IOC
      double-Sucrose block, LiCl at segment-time 1971.24s = wall-clock
      2026-07-01 10:30:02. `MS24_hab3toExt` ends ~04:00 the same morning,
      entirely before the Training day even starts. The Training-day window
      Peleg needs (1.7 09:00 → 2.7 ~01:07) is covered by `MS24_CTAtoExt`
      except the first 57 min (1.7 09:00–09:57, a real gap, in neither
      segment).
- [x] **MS24_CTAtoExt finalized 2026-10-06** — its search-found channel 254
      (mean+1SD+video-corr) had given REM=0.4% *and* a worse taste-alignment
      flag (88.2%) than every other rat. Switched to channel 65 (the same
      channel that gives a real threshold for MS24_hab3toExt): full rescore,
      then mean+1SD(0.4826)+video-corr. Final: REM 2.8% (flagged low, Peleg
      accepted), taste-in-WAKE 87.7% (still flagged). 49 hourly hypnograms
      regenerated and synced to `Z:\Peleg\MS24\MS24_CTAtoExt_buzcode_
      analysis\`.
- [x] **Taste-alignment flag (82–88% in WAKE) investigated and ruled out as
      a clock/timing bug, 2026-10-06** — `ct_offsets.txt` is all-zero (clean
      single gate) and `TPrime.log` shows one normal, error-free invocation;
      depth-into-sleep check on the "wrong-state" events shows none deep in
      sleep (max ~200s from nearest WAKE, most <60s) — not the narrow,
      uniform pattern a fixed clock offset would produce. Matches Mai's
      `track.txt`-documented IOC-manifold liquid-leakage problem specific to
      MS24 (one 4-event cluster lines up with it exactly). Conclusion: real
      behavior/delivery noise, not a timestamp bug — no further action.

- [x] **MS15, MS18, MS20 fixed 2026-10-06** — all three Control/Familiar-group
      rats had shown a severe WAKE-collapse (WAKE ~8-17%, REM ~35-43%),
      confirmed regardless of theta channel tried. Turned out to be the
      **same single root cause** as the THthresh=0 bug elsewhere, not a
      separate motion-threshold bug: with THthresh=0, buzcode's `hightheta`
      is true for ~100% of samples, which makes WAKE depend entirely on the
      motion-threshold split — and these three rats' auto motion threshold
      happened to be very strict (only 7-14% of time counted as "moving"),
      so WAKE collapsed to near-nothing and everything else fell into REM.
      Applying the standard mean+1SD theta-threshold fix alone (no separate
      motion fix needed) immediately restored normal WAKE/NREM proportions
      for all three:
      | Rat | WAKE | NREM | REM | taste-in-WAKE |
      |---|---|---|---|---|
      | MS15 | 47.0% | 44.5% | 2.3% | 95.4% |
      | MS18 | 45.9% | 43.3% | 7.9% | 95.2% |
      | MS20 | 46.1% | 45.9% | 6.6% | 70.1% (flagged, see below) |
      MS18's result needed no video-correction at all (REM already
      video-quiescent) — the cleanest result of the whole effort besides
      MS23. MS20's taste-alignment flag was investigated the same way as
      MS24_CTAtoExt's (depth-into-sleep check on the "wrong-state" events):
      median 11s from nearest WAKE, 92% within 60s, none deep in sleep —
      real short arousals around feeding, not a clock bug.
- [x] **`video_correct_rem.py` applied to every rat with video, 2026-10-06**
      — not just the 8 rats that needed the theta-threshold fix, but also
      MS08, MS09, MS11, MS22, MS24_hab3toExt (which already had a genuine
      automatic threshold), for consistency across the whole cohort per
      Peleg's instruction. MS11's `VideoMovement.npy` turned out to exist on
      the NAS after all (copied in the Sep data-collection effort, stale
      "missing" comment removed) and was wired in; MS15 remains the sole
      rat with no video at all (confirmed by Mai), so it only has the
      theta-threshold fix, EMG-only plausibility check.
- [x] **All 13 rat-sessions' hypnograms regenerated from final states and
      synced to `Z:\Peleg`, 2026-10-06** — `MS_buzcode_analysis.py` extended
      with a `mov_file=None` path (skips the video panel, shows a
      placeholder) so it can run on MS15 too. Batch job run as one
      `nohup`+`disown` shell loop over all 12 just-corrected animals
      (MS24_CTAtoExt was already current from earlier the same day);
      survived a mid-run Claude Code session restart with no data loss,
      confirmed via the log's `ALL DONE` marker and zero errors/warnings
      across all 12.

Still open from this effort:

- [ ] A recurring gvfs-SMB mount bug left stuck `??????????` ghost file/
      folder entries several times while overwriting a `<rat>_buzcode_
      analysis` folder in place (MS14, MS21, MS23, MS25) — not fixable from
      this machine, needs Peleg to delete from a Windows client (sometimes
      with a cache-clear delay after). Mitigation: write new output to a
      differently-named temp folder first, verify it, then swap names —
      don't `rm -rf` + `mkdir` + `cp` directly in place. **Still recurring**
      as of 2026-10-11 (hit twice more on `total_sleep_rat.py`'s output,
      both times on a filename being overwritten a 2nd time in-session).
- [x] **Fixed `Z:\Peleg\<rat>\<rat>_Buzaki_results\` staleness for MS14,
      MS21, MS22, MS23, MS24_CTAtoExt, MS25, 2026-10-11** — found 2026-10-08
      while fixing MS15/18/20's *empty* `Buzaki_results` folders: these six
      held an older `SleepState.states.mat` from before the mean+1SD/video-
      correction fix (matched the original automatic-threshold file's size
      exactly on `diskh2`), not each rat's current final scoring. Only
      `<rat>_buzcode_analysis\` (the plots) had gotten the final version
      synced on 2026-10-06 — the underlying `.mat` data never did. Synced
      each rat's final `SleepState.states.mat` (from its `_manualTH`/
      `_videocorr` folder, renamed to drop the variant suffix) plus the 4
      unchanged companion files (`EMGFromLFP.LFP.mat`, `sessionInfo.mat`,
      `SleepScoreLFP.LFP.mat`, `.xml`) from each rat's original basePath
      folder — all 30 files verified byte-identical by size. Each folder's
      pre-existing `SleepStateEpisodes.states.mat` is now stale (no
      regenerated episode-level table exists to replace it with, same as
      MS15/18/20) and was intentionally left in place — a file-removal
      safety check blocked deleting it from this session; Peleg can delete
      it manually if desired.

## Ready to start

- [ ] **GC unit analysis within the CTA day** — align spike-sorted GC units to
      (a) taste delivery events and (b) sleep state (WAKE/NREM/REM, and ideally
      UP/DOWN within NREM), comparing before vs. after the LiCl injection moment
      within that single day. Bin by the Arieli et al. (2022) phase timeline
      (0–3h acquisition / 3–6h intermediate / 6–12h consolidation / 12–18h
      postconsolidation) so results are directly comparable to that paper, and
      separate early-epoch (identity) vs. late-epoch (palatability) responses
      rather than pooling the whole post-taste window.
- [x] ~~Generalize `MS_buzcode_analysis.py`~~ — done: it now takes an
      `ANIMAL` argument and reads all paths/channel numbers/LiCl time from an
      `ANIMALS` config dict (MS08, MS09, MS11). Not one-copy-per-animal.
- [x] ~~Add MS09 to `MS_buzcode_analysis.py`'s and
      `training_day_sleep_state_extraction.py`'s shared `ANIMALS` config~~ —
      done 2026-09-17: found MS09's LiCl injection time the same way as
      MS08's (taste-event blocks, double-Sucrose CTA-induction block at hour
      ~24.66h). Training-day extraction now runs for MS09 too.

- [x] ~~Port the ad-hoc PSTH/ZETA/ANOVA scratch scripts into a real,
      git-tracked script~~ — done 2026-09-22: `NeuralAnalysis/cluster_responsiveness.py`,
      `ANIMALS`-config-based (imports `ANIMALS`/`TASTE_COLORS`/
      `copy_to_share_safely` from `MS_buzcode_analysis.py` rather than
      redefining them). Fixed two real bugs found while consolidating:
      (1) ZETA silently defaulting to `p=1.0` on too-few-spikes is now
      recorded as `zeta_p=None`/`responsive_zeta=None` instead; (2)
      `copy_to_share_safely`'s `os.replace` doesn't reliably overwrite an
      existing destination over this gvfs-SMB mount (`FileExistsError`) —
      added a remove-then-retry fallback.
- [x] **Found and fixed a wrong assumption: MS11 does have a real Training
      day** — `ANIMALS['MS11']['licl_time_s']` was `None` ("hab-day-only
      recording; no CTA/LiCl event"), based only on buzcode sleep-scoring
      having been done for Hab D3 alone, never checked against MS11's own
      Neuropixels/Kilosort recording. Peleg pushed back on this 2026-09-22
      when it surfaced as a reason MS11 was being skipped; checking the raw
      data directly showed MS11's Block 1 has the same double-Sucrose
      signature as MS08/MS09 (20 vs. 10, at t=88694.3-89292.2s) — a real
      Training day, just never organized/scored as one. Fixed: `licl_time_s`
      set (89592.2s, same 5-min-after-Block-1 rule), spike-sorted data
      mirrored to `Z:\Peleg\MS11\MS11_Spike_Sorted_Data\` (same minimal set
      as MS08/MS09) and taste-event files upgraded to the `_corr` (TPrime-
      corrected) versions in `Z:\Peleg\MS11\MS_11_Raw_Data\` (previously only
      uncorrected copies existed there). **Follow-up closed 2026-09-22**: ran
      `training_day_sleep_state_extraction.py MS11` and `sleep_char.py MS11`
      — `Z:\Peleg\MS11\MS11_Training_Day\` now exists, matching MS08/MS09's
      structure exactly. MS11's Training day: 50.1% asleep over the 24h
      window, REM rises from 5.9% pre-injection to a 6-12h Consolidation
      peak of 10.0% (25 REM bouts) — same qualitative post-LiCl REM-increase
      shape as MS08/MS09, on the (reverted-to-original) channel 65 scoring.
- [ ] **Curation-quality difference found across animals, worth checking
      with Mai/Anan**: MS08's `cluster_group.tsv` was manually curated from
      245 raw Kilosort clusters down to 41 "good" units (100% of survivors).
      MS09 (537 raw -> 225 survivors, 224 "good") and MS11 (256 "good" out of
      257) show a much blunter cut -- most of what survives an initial prune
      gets labeled "good" without MS08's apparent per-unit scrutiny. Numbers
      from `cluster_responsiveness.py` runs on MS09/MS11 should be treated
      with more caution than MS08's until this is confirmed one way or the
      other.
      `sleep_char.py` already use) — right now this analysis exists only as a
      sequence of one-off scratchpad scripts (`step1_explore.py` through
      `step11_make_xlsx.py`, in Claude's session scratchpad, not the repo).
      That's a real gap relative to this project's no-per-animal-duplication
      norm; needed before running it on MS09 or re-running it on MS08.
- [ ] **Statistically synthesize `fr_after_sleep_epoch` across rats** — the
      per-rat and combined (`fr_after_sleep_epoch_combined.py`) plots exist
      for all 10 rats (2026-12-01, see "Done" below) but haven't been
      reduced to an actual cross-rat verdict yet: is there a consistent
      direction/magnitude of FR change in the minute after waking from a
      real sleep epoch, does it differ Experiment vs. Control, does it scale
      with epoch duration or how early/late post-LiCl the epoch falls? This
      is currently the most direct existing test of the project's core
      hypothesis question — worth prioritizing.
- [ ] **Anan's meeting ask #5 (2026-11-08): align analysis by a required
      continuous-sleep duration, not a fixed pre-block window** — still not
      built as originally specified (see `project_anan_meeting_2026_11_08`
      memory). The 2026-11-29/12-01 ground-truth sleep-epoch work
      (`sleep_epoch_detection.py` + `fr_after_sleep_epoch.py`) answers the
      same underlying concern in a different, arguably cleaner way (real
      epochs, no window/threshold at all, aligned on epoch end rather than
      block start) — confirm with Peleg/Anan whether this counts as having
      addressed #5, or whether the literal block-aligned version is still
      wanted alongside it.

## Under consideration

- [ ] Cross-check buzcode's motion/EMG-proxy channel against an ICA-derived
      IC-EMG (Osanai et al. 2023 method) for sleep-state scoring accuracy,
      particularly REM false-positive rate.
- [ ] UP/DOWN-state-resolved analysis of GC activity during NREM (method basis:
      Saleem et al. 2010), once there's a specific question that needs
      sub-NREM-state resolution.
- [ ] Once full-recording Kilosort becomes available: unit-tracked (or at least
      population-level) comparison of GC taste responses baseline vs. extinction,
      and reactivation-style analysis of CTA-day GC ensembles during subsequent
      sleep (NREM/REM).

## Done

- [x] Read and summarized the 7 papers in `Articles/` (see README Literature section).
- [x] Set up README.md + TODO.md as project sync documents (2026-09-15).
- [x] Re-read updated `Articles/` folder (4 CTA/PSD behavioral papers removed, 2
      Moran-authored papers added), sharpened the Core hypothesis around the Arieli
      et al. (2022) consolidation-phase ensemble-quickening finding (2026-09-15).
- [x] Reviewed `SleepAnalysis/` + the lab's data disks directly; confirmed
      buzcode is already proven on MS08/MS09/MS11, found the real
      `SleepScoreMaster` invocation (`run_sleep_score.m`) and the `.meta`→`.xml`
      generation logic; wrote `SleepAnalysis/generate_buzcode_xml.py`; did a full
      data inventory (see "Data inventory & organization" above) (2026-09-15).
- [x] Reorganized MS08 on `Z:\Peleg` to match MS09/MS11's raw-data/results/
      analysis folder pattern — moved raw files into `MS_08_Raw_Data\`, copied
      buzcode `.mat`/`.xml`/`StateScoreFigures` output into a new
      `MS08_Buzaki_results\` (2026-09-15).
- [x] Committed and pushed all of today's changes to `origin/main`
      (`3d0ee2f..4da55ca`): README.md, TODO.md, Experiment Protocol and
      Procedure.md, the Articles swap, `generate_buzcode_xml.py`, and
      `run_sleep_score.m` (2026-09-15).
- [x] Found and fixed MS08's theta-channel problem (channel 65, reused
      from MS11, gave near-zero REM separation on MS08) via a full-384-channel
      search (`SleepAnalysis/find_theta_channel.m`) — channel 370 found and
      re-scored; wrote `SleepAnalysis/sleep_sanity_check.py` to catch this
      class of problem automatically for any animal/session going forward
      (2026-09-16).
- [x] Built `SleepAnalysis/training_day_sleep_state_extraction.py`
      (renamed 2026-09-17 from `training_day_sleep_classification.py`) — cuts
      an animal's buzcode WAKE/NREM/REM classification down to a 24h Training
      day window (9:00 AM on the day LiCl was injected through 9:00 AM the
      next day), reports WAKE/NREM/REM %s and REM bout counts per Arieli et
      al. (2022) phase (pre-injection / acquisition / intermediate /
      consolidation / postconsolidation), and saves the cut
      `.SleepState.states.mat` + a phase-breakdown CSV + a hypnogram plot to
      `Z:\Peleg\<animal>\<animal>_Training_Day\`. Shares the `ANIMALS` config
      with `MS_buzcode_analysis.py` (not a per-animal copy). Run for MS08
      2026-09-17; needs MS09 added to `ANIMALS` first to run for MS09 (see
      Ready to start, above); not applicable to MS11 (no Training day).
- [x] Mirrored MS08's minimal raw spike-sorted data and re-synced its
      corrected buzcode output to `Z:\Peleg\MS08\` (see "Data inventory &
      organization" above for both) (2026-09-17).
- [x] Mirrored the same minimal spike-sorted data set for MS09 — MS09 already
      had an equivalent Kilosort output (`kilosort4_23_49h_mai`) on
      `Z:\Mai\MS09\`, just not yet copied to `Z:\Peleg\MS09\MS09_Spike_Sorted_Data\`.
      Copied the same file set as MS08's (plus MS09's extra `cluster_depth.tsv`),
      verified byte-identical by size. Also ran `training_day_sleep_state_extraction.py`
      for MS09, creating `Z:\Peleg\MS09\MS09_Training_Day\` (2026-09-17).
- [x] Deleted all `StateScoreFigures\` folders (and their `_SWTHChannels.jpg`)
      for MS08, MS09, and MS11 — both the local `diskh2` copies and the one on
      `Z:\Peleg\MS08\MS08_Buzaki_results\`. Peleg confirmed the figure isn't
      useful (it's a coarse, single-session, all-channels-aggregated diagnostic
      that wouldn't have caught the MS09 channel-295 licking-artifact problem
      anyway); `sleep_sanity_check.py` is more diagnostic. Buzcode regenerates
      this figure automatically (best-effort, wrapped in try/catch) on any
      future `SleepScoreMaster` run, so nothing needs to reference it (2026-09-17).
- [x] **Fixed a real bug in the LiCl-injection-time formula** — it was computed
      as 7 minutes after Block 1's *first* tastant, which visibly placed the
      marker in the middle of the still-active taste-delivery block on the
      hourly plots. Peleg caught this by inspecting `Z:\Peleg\MS08\MS08_buzcode_analysis`
      directly. Correct rule (confirmed against `Experiment Protocol and
      Procedure.md`): LiCl is injected ~5 minutes after Block 1's *last*
      tastant. Fixed in `MS_buzcode_analysis.py`'s `ANIMALS` dict for both
      MS08 (t=90888.5s) and MS09 (t=89688.7s); regenerated and re-synced all
      hourly plots for both animals plus both `MS08_Training_Day`/
      `MS09_Training_Day` outputs, which depend on the same value (2026-09-17).
- [x] Consolidated the two MATLAB channel-search/scoring scripts the same way
      `MS_buzcode_analysis.py` was — `find_theta_channel.m` and
      `run_sleep_score.m` each now hold one `ANIMALS`-style struct (MS08/MS09/
      MS11) switched via an `ANIMAL` variable at the top, instead of a
      `_ms08`-suffixed copy per animal. Applies the same
      no-script-duplication standard used for the Python side (2026-09-17).
- [x] Built `SleepAnalysis/sleep_char.py` — sleep-bout-duration
      characterization for a single animal's Training-day cut. Bins sleep
      bouts (continuous NREM+REM stretches, merged across NREM<->REM
      transitions) into 0-2min / 2-5min / 5-10min / >10min (the last bin
      added so no bout is silently dropped from the accounting), and reports
      what % of the day's *total* sleep time fell in each of the 24 clock
      hours (a different question from "% of each hour spent asleep,"
      already covered by the Training-day hypnogram's phase-composition
      plot). Shares the `ANIMALS` config, not a per-animal copy. Run for MS08
      (287 sleep bouts, 61% under 2min, sleep concentrated overnight/
      post-consolidation) and MS09 (237 bouts, similar shape) 2026-09-17.
      Output saved into each animal's own `<animal>_Training_Day\` folder,
      alongside the Training-day extraction it reads.
- [x] **Found and fixed a real corruption bug in the NAS-copy pattern shared
      by `sleep_char.py` and `training_day_sleep_state_extraction.py`** — the
      original pattern (`shutil.copyfile` straight to the destination
      filename, then an immediate `assert` that its size matches) crashing on
      a mismatch appears to race with the gvfs-SMB mount's async write-flush,
      and reproducibly left one destination file (`MS08_sleep_char.png`)
      permanently corrupted server-side, twice in a row — `stat`/`rm`/
      overwrite all failed with `EINVAL` from this machine, recoverable only
      by deleting it from a Windows client directly (Peleg did this both
      times). Root-caused and fixed 2026-09-17: added
      `copy_to_share_safely()` to `MS_buzcode_analysis.py` (copy to a hidden
      temp filename, verify size via a short retry loop instead of an
      instant crash, then an atomic `os.replace` onto the real name) and
      switched both scripts to use it instead of duplicating the fix.
      **Unrelated self-inflicted complication during the same incident:**
      restarting the `gvfsd-smb` process to try to clear the first stuck
      file (assuming a client-cache issue, which was wrong — it was
      server-side) dropped this machine's entire `Z:\Peleg` connection until
      Peleg reconnected it manually. Lesson for next time: ask Peleg to clear
      a stuck file from a Windows client rather than restarting the SMB
      connection process again.
- [x] **Applied and tested MS11's channel-81 theta-channel candidate, then
      reverted — same outcome as MS09.** Copied the 506GB raw `.lf.bin` back
      to local `diskh2` (~3h over SMB at ~45MB/s, `/media/anan/diskh2/MS11/
      MS11_hab3_g0_t0.imec0.lf.bin`), repointed the `.lfp` symlink there, and
      rescored channel 81 at local-NVMe speed (2026-09-18). Result: passed
      the EMG-quiescence check (REM epochs are quiet, not WAKE-like — not an
      obvious movement artifact like MS09's channel 295), but hit the same
      degenerate-threshold failure that sank MS09's alternates — buzcode's
      bimodal-dip test failed *and* its "exclude NREM and retry" fallback
      also failed (channel 65 only fails the first test), so REM ballooned
      to 16.7%/789 bouts (outside the 3-15% typical range) vs. channel 65's
      6.7%/284 bouts (in range). Built `SleepAnalysis/compare_theta_channels.py`
      (reuses `sleep_sanity_check.py`'s loading/checking functions on two
      `.mat` files instead of duplicating them) to produce the side-by-side
      table + stacked hypnogram, saved to `Z:\Peleg\MS11\
      MS11_theta_channel_comparison\`. Peleg's call: revert to channel 65 as
      the trusted baseline (`run_sleep_score.m` updated back to
      `ThetaChannels=[65]`); the channel-81 result set is archived, not
      deleted, at `diskh2/MS11/MS11_hab3/channel81_explored_not_adopted_20260918/`
      and `Z:\Peleg\MS11\MS11_Buzaki_results_ch81\`, in case it's worth
      another look after MS11 gets an independent video-movement trace.
      Also fixed a real bug found along the way in `sleep_sanity_check.py`:
      the REM-plausibility check (section 5) was being skipped *entirely*
      for any animal missing a `video_file`, even though its EMG-only
      cross-check doesn't need video — meant MS11 was never getting that
      check run at all before today.
- [x] **Built a from-scratch PSTH + taste-responsiveness pipeline for MS08's
      Training day, using only raw spike-sorter output** — deliberately not
      Mai's derived analysis tables (`kilosort4_23_49h_mai/analysis/`), per
      Peleg's request to understand/own the method rather than consume her
      results. Built incrementally through this session (2026-09-16 to
      2026-09-22):
      - **PSTH construction** from raw `spike_times.npy` + `spike_clusters.npy`
        (Kilosort4, Phy-curated) + `cluster_group.tsv` (`good` units only) +
        the true AP-band sample rate from `*.imec0.ap.meta`'s `imSampRate`
        (~29999.56 Hz, not nominal 30000) + the raw TPrime-corrected
        taste-event `_corr.txt` files. Block boundaries (7 Training-day
        blocks) re-derived independently via gap-detection on the raw event
        timestamps, not copied from Mai's `blocks_by_day_*.json` — cross-
        validated as matching.
      - **Two independent responsiveness tests**, run per (cluster x taste x
        block), so results can be cross-checked against each other rather
        than trusted from one method alone:
        - **ZETA test** (`zetapy`, Montijn et al. 2021 — same package Mai
          already uses) — parameter-free, no bin-size choice, most sensitive
          to a real but temporally localized/jittery response.
        - **Repeated-measures ANOVA** (`statsmodels.stats.anova.AnovaRM`,
          main effect of 250ms time-bin, Piette et al. 2012-style binning) —
          same statistical family already used in this project's own
          literature (Piette 2012, Arieli 2022).
        - Across all 41 good units x 4 tastes x 7 blocks (1148 tests, pooled-
          taste rows since removed per Peleg's request): the two tests agree
          85% of the time (25.5% both-responsive, 59.5% both-not; 15%
          disagree) — a reasonable cross-check, not perfect concordance.
      - **Real finding worth following up (single-neuron, not yet
        generalized)**: cluster 19's Sucrose responsiveness (ZETA) was
        significant pre-LiCl (Block 1), lost in Blocks 2-3 (immediately
        post-LiCl), and regained from Block 4 onward — a responsive-to-non-
        responsive-to-responsive trajectory across the LiCl-pairing moment,
        for the one taste most directly relevant to CTA. NaCl showed close
        to the reverse (silent early, responsive from Block 4 on). Needs
        checking across more units before treating as a real population
        effect.
      - **Known limitation**: ZETA fails (defaults to `p=1.0`, not a real
        null result) when a unit has too few spikes in the test window —
        hit this in 198/1435 tests (mostly very low-firing-rate units, e.g.
        cluster 109 at 0.07 Hz overall). Don't read `responsive=False` at
        face value for a low-firing-rate unit without checking its overall
        rate first.
      - **Output**, all 41 good units, saved to
        `Z:\Peleg\MS08\Cluster_analysis\cluster_<ID>\`: 7 per-block PSTH
        PNGs (raster + PSTH, colored by taste) + one
        `cluster<ID>_responsiveness_by_taste_and_block.csv` (block x taste x
        n_trials x zeta_p/responsive_zeta x anova_p/responsive_anova) + a
        matching `.xlsx` with each block's rows shaded a distinct background
        color for fast visual scanning.
      - See the two "Ready to start" follow-ups above (extend to MS09;
        port scratch scripts into a real repo script) for what's left.
- [x] **Added per-hour sleep amount (minutes) and a 24h total to
      `sleep_char.py`** — it previously only reported each hour's % of the
      day's total sleep, with no absolute amount and no running total.
      Added a printed table + a `Total` row in `<animal>_hourly_sleep_pct.csv`,
      and switched the hourly plot panel from "% of total sleep" to "minutes
      asleep" (with a 60min reference line and the 24h total in the panel
      title). Regenerated and re-synced for MS08 (11.83h/24h total), MS09
      (10.82h/24h), and MS11 (12.02h/24h) (2026-09-22).
- [x] **Data-collection day (2026-09-24)** — learned the lab's hot-swap
      disk procedure (`sudo labdisk mount/umount`, see README "Data
      locations"); located every rat's raw disk via `Z:\Mai\disk_contents.md`;
      copied matching `lf.meta` files for MS08/MS09/MS11/MS14 and the full
      MS24 hab3toExt `lf.bin`+`meta` (from `diskh2`) onto NPdata3; audited
      every `MS_<NN>_Raw_Data\` against the MS08/MS09/MS11 template (table in
      "Data inventory — all rats" above); excluded and deleted MS16/MS19;
      moved the shared registration atlas to `Z:\Peleg\Atlas\` and fixed the
      MS21 viewer.
- [x] **Extended Training-day extraction + sleep_char.py to all 13 scored
      rat-sessions, 2026-10-08** — `training_day_sleep_state_extraction.py`
      and `sleep_char.py` had only ever run for MS08/09/11; ran both for the
      9 remaining rats (MS14, MS15, MS18, MS20, MS21, MS22, MS23,
      MS24_CTAtoExt, MS25), each using whichever `ANIMALS` key actually holds
      that rat's *final* accepted scoring (the plain key for MS08/09/11, the
      `_videocorr`/`_manualTH` variant key for the rest — confirmed against
      `diskh2` file mtimes, not assumed). `MS24_hab3toExt` excluded on
      purpose (no LiCl event in that segment). Found and fixed a real naming
      bug this surfaced: saving/looking up the cut `.mat` by the variant key
      or its `session` string (e.g. `MS14_hab3toExt_manualTH_videocorr`)
      would have scattered output under inconsistent filenames — added
      `plain_label()` to `MS_buzcode_analysis.py` (strips `_manualTH`/
      `_videocorr` suffixes) and used it for both the `<animal>_Training_Day`
      folder name and the saved `.mat` filename, so lookups stay consistent
      regardless of which key generated the file.
- [x] **Found MS15/MS18/MS20's `Z:\Peleg\<rat>\<rat>_Buzaki_results\` were
      completely empty, 2026-10-08** — the per-rat template folder existed
      (scaffolded 2026-09-23) but was never actually filled in with the
      scored `.mat` files, unlike every other rat. Synced each rat's final
      `SleepState.states.mat` (from its `_manualTH`/`_manualTH_videocorr`
      folder, renamed to drop the variant suffix) plus the 4 unchanged
      companion files (`EMGFromLFP.LFP.mat`, `sessionInfo.mat`,
      `SleepScoreLFP.LFP.mat`, `.xml`) from the original basePath folder —
      verified byte-identical by size. (The same staleness check on
      MS14/21/22/23/24_CTAtoExt/25 — whose `Buzaki_results` held an older
      pre-fix scoring, not empty but outdated — was fixed 2026-10-11, see
      below.)
- [x] **Investigated and fixed buzcode's "undefined" (state=0) gaps,
      2026-10-08** — found every one of the 13 rat-sessions has some
      undefined samples in its Training-day window (0.8%-6.3%), not an
      isolated issue. Checked the state immediately before/after every gap
      on MS08's full recording: **~80% are flanked by the identical real
      state on both sides** (e.g. NREM-undefined-NREM, median gap 15s) — a
      brief metric wobble near a classification threshold, not a real state
      change (confirmed: the gap's own SW-power values sit right at
      buzcode's own `swthresh`). The remaining ~20% genuinely span a
      WAKE/NREM/REM transition. Built `fill_same_state_gaps()` in
      `training_day_sleep_state_extraction.py`: fills only the same-state
      gaps (merges the surrounding state across them), leaves genuine-
      transition gaps as undefined rather than guessing where exactly the
      transition happened. Documented in the cut `.mat`'s own `note` field.
      Re-ran the Training-day extraction **for all 13 rat-sessions**
      (including re-doing MS08/09/11) with the fix, then re-ran `sleep_char.py`
      on the corrected data for all of them — bout counts dropped
      meaningfully where flicker had been artificially splitting real bouts
      (e.g. MS08: 287 → 175 sleep bouts). Verified the fix actually applied
      (zero same-state-flanked gaps remaining) across all 13 post-fix files.
- [x] **Added per-hour hypnogram plots to `sleep_char.py`, 2026-10-08** —
      24 separate PNGs per rat (`<animal>_hourly_hypnogram_01.png` ..
      `_24.png`, one per round hour of the Training day), styled like
      `MS_buzcode_analysis.py`'s own per-hour hypnogram panel (same
      WAKE/NREM/REM colors, 10-min HH:MM ticks, taste-event + LiCl markers) —
      reuses `load_taste_events`/`STATE_Y`/`STATE_COL`/`STATE_LBL` from the
      other two scripts rather than redefining them. (A first version made
      one combined 24-row grid image instead; Peleg asked for 24 separate
      files matching `MS_buzcode_analysis.py`'s actual convention, so that
      replaced it.) Run for all 13 rat-sessions, each `Z:\Peleg\<rat>\
      <rat>_Training_Day\` now has 4 output files + up to 24 hourly PNGs
      (18 for MS25, whose recording ends early).
- [x] **Built `SleepAnalysis/total_sleep_rat.py`, 2026-10-11** — cross-rat
      (not per-rat) cumulative-sleep comparison, all 12 rats on one figure,
      time-aligned to each rat's own LiCl injection (hour 0 = injection,
      not wall-clock) rather than the 9AM-anchored Training-day window the
      other scripts use. Iterated through several rounds of Peleg's
      feedback to reach the final design:
      - `total_sleep_rat.png` — full-resolution cumulative curve, windowed
        to 0-16h post-LiCl (not the full 24h), cumulative sum itself reset
        to 0 at the injection moment (excludes pre-injection sleep, not
        just scrolled off-screen). Bold black **Mean** line (all 12 rats
        resampled onto a common per-minute grid, then averaged) + a
        **Mean ± SD text box** (8.01h ± 0.56h, n=12) — a plain text/box
        annotation, not a shaded SD band, per Peleg's explicit preference.
      - `total_sleep_rat_hourly.png` — the same data sampled at round hour
        marks only (0-16), Y-axis in **minutes** (not hours).
      - `total_sleep_rat_hour_01.png` .. `_16.png` — 16 SEPARATE single-
        hour-window plots. Each **resets to y=0 at the start of its own
        hour** (an independent per-hour sleep amount, not a slice of the
        running total) — Peleg's explicit choice over the alternative
        (zooming into a slice of the real cumulative curve without
        resetting). Each also gets its own bold Mean line + Mean±SD text
        box (e.g. hour 8: 32.1 ± 11.2 min, n=12).
      - Tried and then removed (Peleg: "not that important") a pooled
        sleep-bout-duration histogram across all 12 rats.
      Reuses the per-rat `ANIMALS` key list already established for the
      other two scripts (`MS_buzcode_analysis.py`'s `plain_label`/
      `copy_to_share_safely`/`NAS_PELEG`), not redefined. Output goes to a
      new shared, not-per-rat folder: `Z:\Peleg\Cross_Rat_Sleep_Analysis\`.
      Hit the known recurring gvfs-SMB stuck-file bug twice more during
      this work (on `total_sleep_rat.png` and `total_sleep_rat_hour_01.png`,
      each the *second* write to that filename in the session) — resolved
      both times by asking Peleg to delete the stuck file from a Windows
      client, consistent with the existing documented mitigation.
- [x] **Investigated the pooled bout-histogram's spike of 1-second sleep
      bouts (272 of them) before removing the plot, 2026-10-11** — found
      **100% are REM** (zero NREM), almost all sandwiched exactly between
      WAKE on both sides. Root cause: `video_correct_rem.py` reclassifies
      individual REM *samples* to WAKE based on that instant's video
      movement, not whole bouts — perforating a longer REM bout can leave
      an isolated single-sample REM "island" between two newly-WAKE
      neighbors. Matches the fragmentation effect already documented
      2026-10-04 ("REM bouts fragment badly... shreds episodes into
      fragments"), just its most extreme case. Confirms a clean pattern:
      **zero 1-second bouts in MS08/MS09/MS11** (kept at their original
      scoring, video-correction deliberately not applied, per the earlier
      "intentionally not re-synced" decision) and **MS15** (no video at
      all, so `video_correct_rem.py` could never run) — nonzero in all 8
      other rats, which did get video-corrected. Not yet acted on (e.g. a
      merge-short-WAKE-gaps-between-REM-bouts fix, analogous to
      `fill_same_state_gaps`) — Peleg's call pending.
- [x] **Built `SleepAnalysis/nearest_sleep_bout.py` and
      `SleepAnalysis/sleep_between_taste_blocks.py`, 2026-10-11** (Peleg's
      two requests):
      - **`nearest_sleep_bout.py`** — give it a rat and a clock time
        (`HH:MM`, resolved to whichever of the Training day's two calendar
        dates matches since the window runs 9AM-9AM so every clock-of-day
        is unambiguous; or a full `YYYY-MM-DD HH:MM[:SS]`), it reports the
        nearest NREM or REM bout: its type, start/end, duration, and
        whether the rat is already asleep at that exact moment. Re-derives
        typed (NREM-only / REM-only, kept separate) bouts fresh from each
        rat's gap-filled Training-day point states rather than reading the
        saved `NREMstate`/`REMstate` interval tables, which predate
        `fill_same_state_gaps` and would occasionally report a bout gap-
        filling has since merged. Accepts a plain rat name (e.g. `MS14`),
        resolved to its final-scoring `ANIMALS` key via the same mapping
        `total_sleep_rat.py`'s `ANIMAL_KEYS` encodes. Tested against MS08
        for a query inside a bout, before a bout, and after a bout, plus
        bad-input handling (unknown rat, unparseable time) — all correct.
      - **`sleep_between_taste_blocks.py`** — cross-rat comparison of sleep
        in the 6 gaps between the Training day's 7 taste-delivery blocks
        (gap i = block i's last tastant to block i+1's first). Reports
        NREM/REM/total sleep time and % of each gap spent asleep (raw
        minutes alone isn't comparable since gap length varies by rat and
        by gap) to a CSV + grouped-bar PNG (minutes panel + %-of-gap panel),
        saved to the shared `Z:\Peleg\Cross_Rat_Sleep_Analysis\` folder
        alongside `total_sleep_rat.py`'s output. Ran successfully for all
        12 rats.
      - **Refactor enabling the second script without duplicating logic**:
        block-boundary detection (`derive_training_blocks`, gap-detection
        on raw taste-event timestamps anchored on `licl_time_s`) previously
        lived only in `NeuralAnalysis/cluster_responsiveness.py`, which
        requires the `np_analysis` conda env for `zetapy`/`statsmodels`/
        `openpyxl` — importing it from a sleep-only script would have
        forced that same heavy env on sleep analyses that don't need it.
        Moved `derive_training_blocks` (+ its `GAP_THRESH` constant) into
        `MS_buzcode_analysis.py` instead (reordered to
        `(all_events, licl_time_s, sorted_min=-inf, sorted_max=inf)` so
        sleep-only callers can omit the spike-coverage bounds entirely;
        `cluster_responsiveness.py`'s one call site updated to match, still
        passing real spike bounds). Verified `cluster_responsiveness.py`
        still imports and resolves `derive_training_blocks` correctly from
        the `np_analysis` env after the move.
- [x] **Full downstream pipeline rerun for all 12 rats, 2026-10-11** — Peleg
      asked to rerun `video_correct_rem.py`, `training_day_sleep_state_
      extraction.py`, and `sleep_char.py` across the board so every rat
      starts the next analysis phase from one consistent, freshly-verified
      baseline (not a mix of outputs generated at different points across
      this whole iterative effort). Ran as one sequential batch
      (`peleg_env` conda env):
      1. `video_correct_rem.py` on the 8 rats whose accepted final key
         actually uses video correction (MS14, MS18, MS20, MS21, MS22,
         MS23, MS24_CTAtoExt, MS25) — refreshes each rat's `_videocorr`
         `.mat` on `diskh2`.
      2. `training_day_sleep_state_extraction.py` for all 12 rats (their
         accepted `ANIMALS` keys), re-cutting the Training day window and
         re-applying `fill_same_state_gaps()`.
      3. `sleep_char.py` for all 12 rats — bout-duration bins, hourly sleep
         %, and the 24 per-hour hypnograms.
      **MS08, MS09, MS11 deliberately excluded from step 1** (standing
      decision: these three keep their ORIGINAL non-video-corrected scoring
      as final — the `_videocorr` variant exists on `diskh2` but has never
      been adopted) but still went through steps 2-3 on their plain key.
      **MS15 excluded from step 1 too** — no video exists for this rat at
      all. Zero failures across all 32 script invocations; verified by
      hourly-hypnogram file counts in every rat's `Z:\Peleg\<rat>\<rat>_
      Training_Day\` folder (24 each, 18 for MS25's shorter recording).
- [x] **Mirrored minimal spike-sorted data for 8 more study rats, 2026-10-20** —
      Peleg asked for the same `<rat>_Spike_Sorted_Data` folder (already on
      MS08/MS09/MS11) on every rat's `Z:\Peleg\<rat>\`. Mirrored MS14, MS15,
      MS18, MS20, MS21, MS22, MS23, MS24 from their Training-day Kilosort
      output on `Z:\Mai\<rat>\...`: each rat has 1-3 sibling Kilosort
      folders there, and exactly one per rat carried Mai's
      finalized-curation markers (`good_units.csv`/`good_units_info.json`/
      `taste_events_full.json`/`analysis/`) — MS14/MS15 →
      `kilosort4_23_49h_mai`, MS18 → `kilosort3_23_50h_mai`, MS20 →
      `kilosort4_26h_lowmem_23_49_mai`, MS21 →
      `kilosort4_26h_lowmem_23_49`, MS22 → `kilosort3_23_49`, MS23 →
      `kilosort3_0_end`, MS24 → `kilosort4_mai`. Copied the same minimal set
      as MS08/09/11 (`spike_times.npy`, `spike_clusters.npy`, the
      `cluster_*.tsv` label files, `good_units.csv`/`good_units_info.json`,
      `blocks_by_day*.json`, the session's `*_tcat.imec0.ap.meta`) via a
      hidden-temp-name + atomic-rename copy with a size-verify retry loop
      (same pattern as `copy_to_share_safely()` in `MS_buzcode_analysis.py`,
      reimplemented standalone to avoid that module's heavy deps). **MS21
      quirk**: its chosen folder has no unprefixed `cluster_group.tsv` at
      all, only an underscore-prefixed `_cluster_group.tsv` — confirmed via
      its own `good_units_info.json` (`"labels_file": "_cluster_group.tsv"`)
      that this is the real curated file, not a stray backup; copied it
      under the plain name so every rat's folder stays the same format.
      Verified by file count + byte-identical size vs. source for all 8
      rats. Script used (`mirror_spike_sorted_data.py`) was scratchpad-only,
      not committed — same one-off-copy-script convention as the original
      MS08/09/11 mirrors. **MS25 deliberately skipped** — see "Blocked /
      external" above. Not yet done as a follow-up: wiring
      `spike_sorted_dir` into `MS_buzcode_analysis.py`'s `ANIMALS` dict for
      these 8 rats (only MS08/09/11 have it set there today).
- [x] **Rest-category scripts switched to Block1-vs-Block7 comparisons;
      added CV of ISI as a 4th metric, 2026-11-03** — Peleg's explicit
      request, after walking through test choice live (z-score vs SD/SEM,
      why not a t-test, Mann-Whitney vs Student's/Welch's agreement
      checked empirically). All on MS09 only so far (n=224 good units):
      - **`rest_firing_rate.py`** rewritten: per-unit box plot (Block 1 vs
        Block 7, 600 one-second-bin samples per side) + Mann-Whitney U +
        population summary scatter + group-counts bar, replacing the old
        7-block-trend-with-population-mean version. Result: 98 increased,
        100 decreased, 26 no change.
      - **`pre_block_baseline_fano_factor.py`** rewritten the same way.
        Fano factor is a ratio (Var/Mean across many bins), not a per-bin
        sample, so each 30min window is split into 10 non-overlapping
        180s sub-windows to get a distribution for the test (n=10/side,
        much lower power than firing rate's n=600). Result: 48 increased,
        33 decreased, 143 no change.
      - **`burstiness.py`** (Burst Index = fraction of ISIs < 10ms) given
        the same treatment, same 180s-sub-window mechanics. This script
        had been built ahead of an actual go-ahead on 2026-10-22 (Peleg
        had only asked to open an empty folder) — now properly discussed
        and redone. Result: **109 increased, 101 no change, only 13
        decreased** — a much stronger, one-directional result than the
        other metrics.
      - **`coefficient_of_variation.py`** (new) — CV = SD(ISI)/Mean(ISI),
        CV=1 is the Poisson reference, no bin-width/threshold choice
        needed (cleaner than Fano/Burst Index in that sense). Same
        180s-sub-window Mann-Whitney test. New NAS folder `Analysis\single
        neuron\Coefficient of Variation\` (sibling to `Burstiness\`, not
        nested under `Rest\`). Result: 31 increased, 27 decreased, 164 no
        change.
      - **Cross-checked CV against Fano factor and Burst Index**
        (Spearman correlation + Block1-vs-Block7 verdict agreement, both
        on Block 1 values): CV vs Fano factor agree reasonably well
        (rho=0.47, p<0.001, 65% verdict agreement). **CV vs Burst Index
        show essentially no relationship at all** (rho=0.04, p=0.52, only
        39% verdict agreement). Since Burst Index's result was the
        standout finding of the day, **this non-replication with a
        threshold-free alternative measure is the single most important
        takeaway** — strongly suggests that result is an artifact of the
        specific 10ms cutoff, not a real population-wide effect.
      - **Of the 18 units where CV and Fano both agreed on a significant
        increase** (clusters 75, 108, 134, 154, 213, 239, 250, 291, 292,
        293, 306, 317, 329, 382, 430, 432, 491, 516): checked whether the
        ratio's numerator (variance/SD) or denominator (mean count/mean
        ISI) actually drove the change. Only ~half (12/18 for variance,
        11/18 for SD-of-ISI) show the numerator genuinely increasing — the
        rest show the ratio rising mainly because firing dropped. Caveat
        for any write-up: "FF/CV increased" doesn't reliably mean "more
        variable," it can mean "fired less."
      - **Peleg raised a pseudoreplication concern himself** (should
        neurons from all rats eventually get pooled into one sample, since
        the experiment ran on all of them?) — answered no: the rat is the
        true independent unit, not the neuron. When this suite extends
        past MS09, must either report per-rat, reduce each rat to one
        summary value before comparing across rats (n=8-12), or use a
        mixed-effects model with rat as a random effect. This governs how
        the eventual all-rats extension (still not started) should be
        analyzed, not just how it's run.
      - **gvfs-SMB stuck-ghost-file bug hit 4 times across this session**
        (on the Fano/Burstiness NAS syncs) — same known issue, cleared
        each time with a retry after a short delay; one new wrinkle found:
        a file already-deleted earlier in the SAME session can resurface
        on a later `ls`, so always re-verify with a fresh listing after
        any multi-file NAS operation, not just once.
      - Full detail, exact numbers, and the complete per-unit/per-script
        design rationale: see `project_neural_changes_training_day_2026_10`
        memory. Peleg presenting this work to Anan Moran 2026-11-04;
        expects follow-up questions. Not yet done: extend all four
        Rest-category scripts to the other 7 rats with the suite (MS08,
        MS11, MS14, MS15, MS20, MS21, MS23).
- [x] **Pivoted to a cross-rat Fano factor matrix, replacing the per-rat
      Rest-category suite above** (2026-11-05 through 2026-11-08).
  - Deleted the whole per-rat Rest/Burstiness/Entropy/Coefficient-of-
    Variation folder structure across all 8 rats that had it, at Peleg's
    explicit request, in favor of one simple cross-rat table/plot per
    metric. Built `NeuralAnalysis/fano_factor_total.py`: Fano factor
    (Var/Mean, 1s bins) in the 4min immediately before each of the 7
    Training-day blocks, one row per unit, written to
    `Z:\Peleg\CrossRatAnalysis\FanoFactorTotal.xlsx` with "Experiment"/
    "Control" sheets (per README's Animals & groups table), each sorted by
    rat then region (GC/S1/undefined) then cluster, with a bold gold
    population-mean row under each (rat, region) group.
  - **Found and fixed a real data bug along the way**: MS18 and MS22 both
    appeared to have spike data for Training-day Block 1 only (blocks 2-7
    looked empty). Root cause: both rats' `spike_times.npy` is 0-based from
    their own sorted-segment start, not the recording's true t=0 — the
    correct fix (`spike_time_offset_s=23*3600`, 23h) was found in Peleg's
    labmate Alina's own copy of the lab's analysis package
    (`Z:\Alina\mai_moranlab_package_repo\notebooks\sessions.py`), not
    derivable reliably from the `.ap.meta` `firstSample` field (tried
    first, wrong exact value, and didn't generalize to MS22 as assumed).
    Fixed generically in `load_spike_sorted_data()`
    (`SleepAnalysis/MS_buzcode_analysis.py`) via a new optional
    `spike_time_offset_s` `ANIMALS` field. Verified empirically (real spike
    counts appear in every block's window once applied) before trusting
    it. MS18's Block 8 is still genuinely absent (confirmed via its own
    nidq taste-event file — no event past ~38.6h at all — independently
    corroborated by Alina).
  - **Filled 3 of 5 missing `gc_bounds_um` gaps** (MS20, MS21, MS22) from a
    lab-wide status dashboard Peleg confirmed is authoritative, later
    independently corroborated against Mai/Alina's own
    `config/gc_boundaries.csv` (exact number match) found in that same
    Alina folder. MS08 and MS23 still have no boundary data anywhere and
    were dropped from the matrix entirely (100% undefined otherwise).
  - **Added MS24 and MS25** after resolving two previously-open questions
    via Mai/Alina's `sessions.py`: MS24 uses the `MS24_CTAtoExt_g0`
    recording (not `MS24_hab3toExt_g0`, which has no real Training day) with
    sorter `kilosort3_0_26`; MS25 uses `kilosort4_1_23h_to_end_stock` (129
    units, not the 49-unit alternative). Both mirrored to
    `Z:\Peleg\<rat>\<rat>_Spike_Sorted_Data\` (replacing a wrong-segment
    MS24 mirror from 2026-10-20) and added to `ANIMALS` with PROVISIONAL
    `gc_bounds_um` (Mai's own file marks both `provisional=True`).
  - **Final matrix: 10 rats** (MS09, MS11, MS14, MS15, MS18, MS20, MS21,
    MS22, MS24, MS25), each with real per-block Fano data in at least one
    region. 3 companion plots, all in `Z:\Peleg\CrossRatAnalysis\`:
    `FanoFactor_GC_AllRats_Block1to7.png`, `FanoFactor_S1_AllRats_Block1to7.png`
    (one line per rat, solid=Experimental/dashed=Control), and
    `FanoFactor_PerRat_GCvsS1_Block1to7.png` (one small-multiples panel per
    rat, GC vs S1).
  - Full detail: see `project_cross_rat_fano_matrix_2026_11`,
    `reference_mai_sessions_py`, `reference_lab_dashboard_artifact`, and
    `project_spike_sorted_data_mirror_2026_10` memories.
- [x] **New direction: sleep-state-aware Fano windowing** (2026-11-08,
      same session). Idea: instead of a fixed pre-block window, pick a
      5min sub-window (within the 30min before each block) that's actually
      asleep, so Fano is compared across a consistent brain state rather
      than whatever activity happens to precede the block.
  - `NeuralAnalysis/sleep_before_block.py` — per rat, % time asleep
    (NREM+REM) in the 30min before each block (reuses
    `training_day_sleep_state_extraction.py`'s `load_states()`).
  - `NeuralAnalysis/fano_in_sleep_window.py` — slides a 5min window across
    that 30min period, picks the one with the highest sleep fraction
    (keeps it only if ≥75% asleep by default), computes Fano there instead
    of the fixed 4min window.
  - `NeuralAnalysis/fano_window_compare.py` — one PNG per rat (GC + S1
    subplots), fixed-4min vs. sleep-selected-5min lines side by side.
    Block 1 (never has enough sleep to clear 75%) is still shown, not left
    blank, using its best available window regardless of threshold
    (flagged with a hollow marker + its actual sleep %) — Peleg's explicit
    call. Each subplot also prints a paired Wilcoxon signed-rank result.
    Run for all 10 rats; files in `Z:\Peleg\CrossRatAnalysis\`.
  - `NeuralAnalysis/fano_sleep_window_to_xlsx.py` — adds the sleep-window
    Fano values to `FanoFactorTotal.xlsx` as two more sheets, "Sleep
    Experiment" / "Sleep Control" (same schema/formatting as the main two).
  - `NeuralAnalysis/fano_window_wilcoxon.py` — the statistical test itself:
    one paired Wilcoxon signed-rank test per rat × region (GC, S1) — not
    per block — pooling every (unit, block) pair where both windows gave a
    real Fano value. **Result across all 10 rats: 8/10 show a significant
    (p<0.05), consistent direction** (fixed 4min window gives higher Fano
    than the sleep-selected window). **MS11 (both regions) and MS24 (GC)
    are the exceptions** — no significant difference. Saved as a new
    "Window Compare Wilcoxon" sheet in `FanoFactorTotal.xlsx`.
  - Full detail and the complete results table: see
    `project_cross_rat_fano_matrix_2026_11` memory.
- [x] **Anan Moran's 2026-11-08 meeting follow-ups, done 2026-11-09/10**
      (items 1-4 of 5; see "Under consideration" above for item 5's status):
  - **#1 Firing rate** and **#2 Coefficient of Variation**: new
    `firing_rate_total.py` / `coefficient_of_variation_total.py`, built by
    mirroring `fano_factor_total.py`'s structure. `FiringRateTotal.xlsx` /
    `CoefficientOfVariationTotal.xlsx` now exist with the same 802
    Experiment + 277 Control rows as the Fano matrix.
  - **#3 Drop low-neuron rats from plots**: refined from a static
    "<=12 units" exclusion list to a dynamic **>=15 units per region**
    threshold (`MIN_UNITS_TO_DISPLAY` in `plot_metric_block_trend.py`) — a
    rat can be excluded from a GC plot but still shown in S1 if it clears
    15 there.
  - **#4 Normalize to a common baseline**: `--normalize` flag added
    (% of each rat's own Block 1 mean) to the block-trend plots, with a
    dashed y=100 reference line.
  - **Folder reorg**: `Z:\Peleg\CrossRatAnalysis\` split into
    `Fano Factor\` / `Firing Rate\` / `Coefficient of Variation\`
    subfolders, each metric script using its own `CROSS_RAT_<METRIC>_DIR`
    constant.
  - **#5 (align by continuous-sleep duration) still not built as asked** —
    see the "Under consideration" item above; the 2026-11-29/12-01
    sleep-epoch work addresses the same concern differently.
- [x] **2026-11-17 session — x-axis fix, FR/CV sleep-sheet parity, Window
      Diff Trajectory, slide deck.** Fixed a left-margin gap on the 11
      currently-active cross-rat plots (`ax.margins(x=0)`). Gave
      `FiringRateTotal.xlsx`/`CoefficientOfVariationTotal.xlsx` the same
      "Sleep Experiment"/"Sleep Control" sheets Fano already had, via a new
      `metric_sleep_window_to_xlsx.py` that preserves other sheets instead
      of rebuilding the workbook from scratch. New standing rule adopted:
      **always save underlying calc data, not just the plot** (see
      `feedback_save_underlying_data` memory) — `metric_sleep_trajectory.py`
      now exports a "Sleep Trajectory" sheet. **MS14 sleep-fragmentation
      finding**: MS14's total sleep (10.66h/47%) is nearly identical to
      MS09's, but its *fragmented* sleep means far fewer 30min windows
      clear the 25min-asleep threshold (2.9% of slid positions vs MS09's
      10.3%) — window count reflects fragmentation, not sleep amount. Built
      **Window Diff Trajectory** (`metric_window_diff_trajectory.py`,
      real-time x-axis, one line per rat = fixed-minus-sleep-window value
      per block) to address a time-confound Peleg flagged in the plain
      Sleep Trajectory plot. `<Metric>Total.xlsx` now has 7 sheets across
      all 3 metrics. Built a 7-slide English deck for presenting to Anan —
      see `reference_cross_rat_slide_deck` memory for the link.
- [x] **2026-11-19 session — GC/S1 split extended, window-sleep-fraction
      plot, sleep-vs-neural correlations, two real plotting bugs fixed.**
      Extended the GC/S1-population-separation rule (`feedback_gc_s1_separation`)
      to every per-rat single-neuron Analysis script. Clarified a real
      naming trap: two unrelated "sleep window" concepts coexist in this
      codebase (per-block best-5min window vs. block-independent
      30min/>25%-asleep qualifying window) — don't assume which one Peleg
      means without checking. New `window_sleep_fraction_plot.py` (window
      *count* varies 5-17 across rats; within-window sleep fraction barely
      varies, 83-99%) and `sleep_experiment_vs_control.py` (no detectable
      Experiment-vs-Control difference in total sleep/window count/
      fragmentation, p=0.57-0.83 on all three). New
      `sleep_neural_correlation.py` (4 mode combinations × GC/S1, Spearman,
      exploratory given n<=9 and no multiple-comparisons correction) found
      a few p<0.05 hits that don't agree across metrics (Fano: window_diff
      vs n_windows significant in GC only; FR: block1-to-7 vs total_sleep
      significant in S1 only) — treat as exploratory, not yet a consistent
      story. **Two real bugs found and fixed**, now standing patterns: (1)
      positional `zip(RAT_COLORS, filtered_rat_list)` silently mislabels
      colors once any rat is filtered — always build
      `dict(zip(RAT_KEYS, RAT_COLORS))` once and index by name (see
      `feedback_positional_zip_colors` memory); (2) a legend built from only
      one panel's handles silently drops a rat present only in the other
      panel — always take the union of both panels' legend handles.
- [x] **2026-11-25 session — Experiment vs Control group-trend plot,
      Anan's normality-gated ANOVA/Kruskal-Wallis, a real Block-1 bug,
      folder cleanup, common-window sleep %.** New
      `plot_metric_group_trend.py` (one line per group, mean±SEM across
      that group's rats, not per rat — includes every rat regardless of
      unit count via a new `min_units=1` option on `load_region_rows()`).
      New `group_trend_stats.py` implementing Anan's exact instruction:
      Shapiro-Wilk gate on pooled model residuals → proper two-way
      **repeated-measures (mixed) ANOVA** via `pingouin` if normal (newly
      `pip install`ed into `np_analysis`), else per-block Kruskal-Wallis.
      With all 10 rats included, normality failed for both regions on all 3
      metrics, so Kruskal-Wallis is the test actually used everywhere.
      **Real bug found and fixed: Block 1 is always exactly 100% by
      construction** (it's the normalization anchor) — comparing groups
      there is structurally meaningless and crashed Kruskal-Wallis outright
      for CV ("All numbers are identical"); fixed by starting every
      per-block group-comparison test at Block 2, not Block 1 — **never
      include Block 1 in a group-comparison test again** (see
      `feedback_block1_baseline_trivial` memory). Cleaned up all 3 metric
      folders back to one PNG each (`<Metric>_GroupTrend_Normalized.png`) +
      the xlsx — nothing lost, just decluttered. New
      `sleep_pct_common_window.py`: found MS24's scored data starts 0.95h
      after 9AM and MS25's ends at 17.15h instead of 24h (its continuation
      segment was never buzcode-scored and its raw data isn't currently
      reachable on disk) — **common 16.20h window (hours 0.95-17.15 since
      each rat's own 9AM) is now the standing cross-rat sleep-comparison
      window**, used by every sleep script built afterward. Result: 50.5%
      asleep (Experiment, n=7) vs 48.4% (Control, n=3), not tested (n too
      small) — MS24/MS25 are the two rats pulling the Experiment mean up.
- [x] **CTA Aversion Index, 2026-11-25 to 2026-11-29** (see
      `project_cta_aversion_index_2026_11` memory for full detail). Started
      from a request for raw drinking volumes (`drinking_volumes.py`, all
      11 rats, Hab3/Training/Test-Ext/Final days). Found the lab's own
      **published Aversion Index formula** (Gerbi, Rahamim, Arieli, Worcel &
      Moran 2026, *Frontiers in Behavioral Neuroscience*, Eq. 2):
      **AI = 1 - (PostCTA/PreCTA)**, PreCTA = Day 4 pre-LiCl sucrose,
      PostCTA = Day 5 post-LiCl test — implemented in
      `sucrose_before_after_licl.py`. All 11 rats drank less sucrose
      immediately post-LiCl than pre-LiCl, no exceptions (~14%-99%
      reduction). **Found MS23's Experiment/Control group is genuinely
      unassigned in the lab's own records** — added to "Blocked/external"
      above. **Sleep-vs-AI correlation (`plot_sleep_vs_aversion.py`): null
      in both groups** (Experiment n=7: r=-0.08, p=0.86; Control n=3:
      r=-0.68, p=0.53, too small to mean much).
- [x] **Ground-truth sleep-epoch detection, 2026-11-29** (replaces the
      window-size × threshold-% approach entirely; see
      `project_sleep_epoch_detection_2026_11` and
      `feedback_prefer_ground_truth_over_proxy` memories). New
      `sleep_epoch_detection.py`: forward-fills `undefined` seconds, then
      run-length-encodes the per-second is_sleep series into real
      contiguous sleep epochs (exact start/end/duration, no window or
      threshold choice at all). MS09's whole recording: 658 epochs, mean
      3.25min, **longest single epoch only 28.48min** — confirms rodent
      sleep here is genuinely this fragmented, not a data-quality artifact.
      `sleep_epochs_all_rats.py` ran this over all 10 rats on the common
      16.20h window — **MS24 stood out as a clear outlier** (61.5% of
      window asleep, max epoch 37.32min, 2 epochs ≥30min, nobody else has
      any) — this is what led directly to finding the MS24/MS25 bug below.
      `plot_sleep_epoch_distribution.py` (per-rat epoch-duration
      histograms, fraction-of-that-rat's-own-epochs so counts are
      comparable) showed MS20/MS18/MS21 as most peaked (short epochs
      dominate) and MS22/MS24 as flattest (genuinely less fragmented, not
      just more total sleep). Deleted mid-thread (not explicitly asked, flagged
      to Peleg, not yet restored): `sleep_window_matrix.py`.
- [x] **Shared sleep-timing pattern, 2026-11-29** (see
      `project_sleep_timing_pattern_2026_11` memory). New
      `sleep_timing_common_pattern.py`: re-expresses each rat's per-second
      sleep series on an "hours since LiCl" axis (LiCl lands 1.25-1.98h
      since 9AM per rat, confirmed empirically — not a shared wall-clock
      moment), bins into 15min, averages across rats. **Result: a real,
      shared ~2-3h oscillating (ultradian-like) pattern** in fraction-asleep,
      rising from ~0 right after LiCl to repeated peaks/troughs out to
      14-16h — but **Experiment and Control group means track each other
      almost exactly** throughout. Clean negative/clarifying result: sleep
      *timing* is a shared physiological rhythm, not CTA/LiCl-driven —
      whatever distinguishes the groups (if anything) has to be in sleep
      amount or fragmentation instead, not timing.
- [x] **MS24/MS25 sleep-scoring bug found and fixed, 2026-12-01** (found
      while investigating why MS24 was such a sleep outlier above; see
      `project_ms24_ms25_sleep_scoring_bug_2026_12` memory). Root cause:
      `ANIMALS['MS24_CTAtoExt']` and `ANIMALS['MS25']` in
      `MS_buzcode_analysis.py` were still pointing at the **stale,
      pre-video-correction** `.SleepState.states.mat` files, not this
      project's own already-documented final/accepted result — unlike
      every other video-corrected rat, these two never got a dedicated
      `_videocorr` key. Fixed both paths (now with an inline comment
      documenting the bug). Effect: REM was "stealing" time from WAKE —
      MS24's measured total sleep dropped from 60.6% to the correct 51.0%,
      MS25's from 54.6% to 47.5% (NREM identical either way, confirming the
      bug was pure REM misclassification, not a broader scoring problem).
      MS24 is no longer a dramatic outlier after the fix (still a bit
      elevated: 55.3% of the common window, 0 epochs ≥30min). **Full
      cascading recompute done, same session**: every sleep-dependent
      output in the project (`sleep_pct_common_window.py`,
      `plot_sleep_vs_aversion.py`, `sleep_epochs_all_rats.py`,
      `plot_sleep_epoch_distribution.py`, `sleep_timing_common_pattern.py`,
      `sleep_experiment_vs_control.py`, `window_sleep_fraction_plot.py`,
      the "Sleep Experiment"/"Sleep Control" sheets and Window-Compare
      Wilcoxon/Pairs sheets in all 3 `<Metric>Total.xlsx` files, and every
      Window Diff Trajectory) was rerun and resaved. **Not affected and
      deliberately not touched**: the main `<Metric>_GroupTrend_Normalized.png`
      plots/sheets, which use a fixed pre-block window with no sleep-state
      dependency at all. Lesson for next time a `<Metric>Total.xlsx`-writing
      script is run on a rat subset for speed: its rat-list argument
      subsets which rats get *computed*, not which rats' rows get
      *preserved* in a rebuilt sheet — run the full cohort for a targeted
      fix unless the goal is actually to shrink the sheet.
- [x] **Firing rate after waking from a real sleep epoch, 2026-12-01** —
      the most direct existing test of this project's core hypothesis
      question so far. New `fr_after_sleep_epoch.py`: for each rat, takes
      every qualifying sleep epoch (`find_sleep_epochs()`, default
      threshold configurable via `--epoch-min`) and measures GC/S1 firing
      rate in the 1 minute immediately after its end (the wake-up moment),
      as % change from that region's Block 1 baseline. Split into
      `compute()` (only part touching raw spike arrays) and
      `plot_from_saved()` (reads back the saved per-epoch xlsx) — see
      `feedback_never_reload_spikes_for_presentation` memory for why this
      split matters. New `fr_after_sleep_epoch_combined.py`: one line per
      rat per region, x-axis = epoch index (0 = Block 1 baseline, 1/2/3...
      = that rat's chronological qualifying epochs — not real time, since
      epochs land at different real hours per rat). **Run for all 10 rats**,
      per-rat + combined PNGs and xlsx saved to
      `Z:\Peleg\CrossRatAnalysis\`. **Not yet done: an actual cross-rat
      statistical read of the result** — see "Ready to start" above.
- [x] **2026-12-07: committed and pushed the whole 2026-11-09 → 2026-12-01
      backlog above** (14 files: the MS24/MS25 fix plus every new script
      listed in the entries above) — it had accumulated uncommitted/
      untracked across several sessions. `main` is caught up with the
      working tree as of this update.
