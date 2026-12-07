"""
Per-hour buzcode sleep-scoring visualization: loads buzcode sleep-state
output + LFP + video movement + taste-event timestamps for one animal/
session and plots hourly hypnogram/spectrogram panels, plus 3 metric-
distribution summary plots.

One script, parameterized by animal (ANIMALS dict below) -- not a separate
copy per animal. See feedback_no_script_duplication memory / TODO.md's
"Generalize MS_buzcode_analysis.py" item for why: a prior version of this
took the mirror-a-new-copy-per-animal shortcut (MS_buzcode_analysis_ms08.py)
and that's exactly the debt this consolidation pays down.

Usage: python MS_buzcode_analysis.py [ANIMAL]   (default: MS08)

Writes all output locally first (to /tmp/<animal>_buzcode_analysis_hourly),
then prints a `cp` command to copy the batch onto the NAS -- writing
matplotlib figures directly to the Z:\\Peleg SMB share has corrupted files
before (see plot_full_hypnogram.py's notes).
"""
import sys
import os
import re
import csv
import glob
import shutil
import time
from datetime import datetime, timedelta

import h5py
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mpl_lines
import scipy.io as sio
from scipy import signal
from scipy.stats import gaussian_kde
from scipy.signal import find_peaks
from lspopt import spectrogram_lspopt

# ── Per-animal config ─────────────────────────────────────────────────────────
NAS_MAI   = '/run/user/1005/gvfs/smb-share:server=anannas,share=data/Mai'
NAS_PELEG = '/run/user/1005/gvfs/smb-share:server=anannas,share=data/Peleg'

ANIMALS = {
    'MS25_manualTH_videocorr': dict(
        session   = 'MS25_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS25/MS25_hab3toExt_manualTH/MS25_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS25/MS25_hab3toExt/MS25_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS25/MS25_buzcode_analysis',
        lfp_ch    = 264,
        rec_start = datetime(2026, 7, 28, 9, 39, 59),
        licl_time_s = 87724.1 + 15 * 60,
    ),
    'MS25_videocorr': dict(
        session   = 'MS25_hab3toExt_videocorr',
        mat_file  = '/media/anan/diskh2/MS25/MS25_hab3toExt/MS25_hab3toExt_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS25/MS25_hab3toExt/MS25_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS25/MS25_buzcode_analysis',
        lfp_ch    = 264,
        rec_start = datetime(2026, 7, 28, 9, 39, 59),
        licl_time_s = 87724.1 + 15 * 60,
    ),
    'MS23_videocorr': dict(
        session   = 'MS23_hab3toExt_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS23/MS23_hab3toExt_manualTH/MS23_hab3toExt_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS23/MS23_hab3toExt/MS23_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS23/MS23_buzcode_analysis',
        lfp_ch    = 73,
        rec_start = datetime(2026, 5, 12, 9, 29, 0),
        licl_time_s = 88265.0 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory.
        spike_sorted_dir = f'{NAS_PELEG}/MS23/MS23_Spike_Sorted_Data',
    ),
    'MS21_videocorr': dict(
        session   = 'MS21_hab3toExt_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS21/MS21_hab3toExt_manualTH/MS21_hab3toExt_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS21/MS21_hab3toExt/MS21_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS21/MS21_buzcode_analysis',
        lfp_ch    = 214,
        rec_start = datetime(2026, 3, 1, 9, 36, 13),
        licl_time_s = 90469 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory
        # (that folder's cluster_group.tsv was copied from this rat's
        # underscore-prefixed `_cluster_group.tsv` on Z:\Mai -- see that
        # memory's "MS21 quirk" note).
        spike_sorted_dir = f'{NAS_PELEG}/MS21/MS21_Spike_Sorted_Data',
        # GC/S1 depth boundary -- NOT from electrode_track_boundaries_GC_somato.xlsx
        # (no entry there yet), but from a lab-wide status dashboard Peleg
        # confirmed is the most up-to-date source (2026-11-05, see
        # reference_lab_dashboard_artifact memory): single "GC boundary"
        # value 1300.0, marked "upper only" there. Interpreted as
        # gc_upper_um with gc_lower_um=0 (no excluded/AIV zone for this
        # rat), confirmed with Peleg 2026-11-05 ("everything below is GC").
        # Caveat: this dashboard's numbers for rats we CAN cross-check
        # (MS09/11/14/15/18) don't match our own confirmed gc_bounds_um at
        # all -- different convention or processing stage, not verified
        # against Mai's own file for MS21 specifically.
        gc_bounds_um = (0, 1300.0),
    ),
    'MS14_videocorr': dict(
        session   = 'MS14_hab3toExt_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS14/MS14_hab3toExt_manualTH/MS14_hab3toExt_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS14/MS14_hab3toExt/MS14_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_7_0.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS14/MS14_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 7, 22, 9, 34, 25),
        licl_time_s = 88116.5 + 15 * 60,
        # Mirrored 2026-10-20 from Z:\Mai\MS14\MS14_hab3toExt_g0\kilosort4_23_49h_mai\,
        # see project_spike_sorted_data_mirror_2026_10 memory. This is MS14's
        # *accepted* sleep-scoring key (videocorr), so spike_sorted_dir goes here.
        spike_sorted_dir = f'{NAS_PELEG}/MS14/MS14_Spike_Sorted_Data',
        # GC/S1 depth boundary (um from probe tip), from
        # Z:\Mai\electrode_track_boundaries_GC_somato.xlsx -- see
        # feedback_gc_s1_separation memory.
        gc_bounds_um = (0, 1301),
    ),
    'MS21_manualTH': dict(
        session   = 'MS21_hab3toExt_manualTH',
        mat_file  = '/media/anan/diskh2/MS21/MS21_hab3toExt_manualTH/MS21_hab3toExt_manualTH.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS21/MS21_hab3toExt/MS21_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS21/MS21_manualTH_buzcode_analysis',
        lfp_ch    = 214,
        rec_start = datetime(2026, 3, 1, 9, 36, 13),
        licl_time_s = 90469 + 15 * 60,
    ),
    'MS14_manualTH': dict(
        session   = 'MS14_hab3toExt_manualTH',
        mat_file  = '/media/anan/diskh2/MS14/MS14_hab3toExt_manualTH/MS14_hab3toExt_manualTH.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS14/MS14_hab3toExt/MS14_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_7_0.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS14/MS14_manualTH_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 7, 22, 9, 34, 25),
        licl_time_s = 88116.5 + 15 * 60,
    ),
    'MS14': dict(
        session   = 'MS14_hab3toExt',
        mat_file  = '/media/anan/diskh2/MS14/MS14_hab3toExt/MS14_hab3toExt.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS14/MS14_hab3toExt/MS14_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_VideoMovement.npy',
        # xd_0_7_0_corr.txt is truncated (61,844s of 262,452s) -- use the
        # complete uncorrected file instead, per project_data_collection_2026_09 memory.
        sync_file = f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_7_0.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS14/MS_14_Raw_Data/MS14_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS14/MS14_buzcode_analysis',
        lfp_ch    = 65,  # ch9 rejected (REM unreliable either way), see run_sleep_score.m
        rec_start = datetime(2025, 7, 22, 9, 34, 25),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-02 (detect_blocks.py, same method as
        # Z:\Mai\session_blocks.md): clean canonical pattern, blk8 =
        # baseline-IOC (20 Suc:10:10:10) at rec 88116.5s. LiCl = blk8 start + 15min.
        licl_time_s = 88116.5 + 15 * 60,
    ),
    'MS21': dict(
        session   = 'MS21_hab3toExt',
        mat_file  = '/media/anan/diskh2/MS21/MS21_hab3toExt/MS21_hab3toExt.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS21/MS21_hab3toExt/MS21_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS21/MS_21_Raw_Data/MS21_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS21/MS21_buzcode_analysis',
        lfp_ch    = 214,
        rec_start = datetime(2026, 3, 1, 9, 36, 13),  # from .lf.meta fileCreateTime
        # From Z:\Mai\session_blocks.md (ground truth, resolved there already --
        # blk8 was an anomalous retry [26 Suc:13:13:13, discarded], blk10 the
        # real baseline-IOC at rec 90469s [25:07:49]). LiCl = blk10 start + 15min.
        licl_time_s = 90469 + 15 * 60,
    ),
    'MS22': dict(
        session   = 'MS22_hab3toExt',
        mat_file  = '/media/anan/diskh2/MS22/MS22_hab3toExt/MS22_hab3toExt.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS22/MS22_hab3toExt/MS22_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS22/MS22_buzcode_analysis',
        lfp_ch    = 65,  # ch201 rejected (REM collapsed), see run_sleep_score.m
        rec_start = datetime(2026, 4, 21, 9, 29, 15),  # from .lf.meta fileCreateTime
        # From Z:\Mai\session_blocks.md: clean, single blk8 baseline-IOC
        # (20 Suc:10:10:10) at rec 88248s [24:30:48]. LiCl = blk8 start + 15min.
        licl_time_s = 88248 + 15 * 60,
    ),
    'MS22_videocorr': dict(
        session   = 'MS22_hab3toExt_videocorr',
        mat_file  = '/media/anan/diskh2/MS22/MS22_hab3toExt/MS22_hab3toExt_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS22/MS22_hab3toExt/MS22_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS22/MS_22_Raw_Data/MS22_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS22/MS22_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2026, 4, 21, 9, 29, 15),
        licl_time_s = 88248 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory.
        spike_sorted_dir = f'{NAS_PELEG}/MS22/MS22_Spike_Sorted_Data',
        # spike_times.npy is 0-based from this tcat segment's own start, not
        # the recording's true t=0 -- same bug family as MS18_videocorr
        # above. CORRECTED 2026-11-05: previously thought unfixable for
        # MS22 (this folder's own .ap.meta firstSample/imSampRate gives a
        # negligible ~478.5s, nothing like MS18's offset, so that method
        # genuinely doesn't generalize) -- but Mai/Alina's own
        # `sessions.py` hardcodes spike_time_offset_s=23*3600 for this
        # exact rat+sorter regardless, confirmed empirically (real spike
        # counts, hundreds of thousands, now appear in every Block 1-7
        # window). See reference_mai_sessions_py memory.
        spike_time_offset_s = 23 * 3600,
        # GC/S1 depth boundary from the lab-wide status dashboard (not
        # electrode_track_boundaries_GC_somato.xlsx, no entry there yet) --
        # see MS21_videocorr's comment above for the full interpretation
        # note and caveat (reference_lab_dashboard_artifact memory,
        # confirmed with Peleg 2026-11-05). Independently confirmed
        # 2026-11-05 against Mai/Alina's own `config/gc_boundaries.csv`
        # (gc_upper_um=1721.0 for MS22, exact match).
        gc_bounds_um = (0, 1721.0),
    ),
    'MS23': dict(
        session   = 'MS23_hab3toExt',
        mat_file  = '/media/anan/diskh2/MS23/MS23_hab3toExt/MS23_hab3toExt.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS23/MS23_hab3toExt/MS23_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS23/MS_23_Raw_Data/MS23_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS23/MS23_buzcode_analysis',
        lfp_ch    = 73,
        rec_start = datetime(2026, 5, 12, 9, 29, 0),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-02 (detect_blocks.py): clean canonical
        # pattern, blk8 = baseline-IOC (20 Suc:10:10:10) at rec 88265.0s.
        licl_time_s = 88265.0 + 15 * 60,
    ),
    'MS24_hab3toExt': dict(
        session   = 'MS24_hab3toExt',
        mat_file  = '/media/anan/diskh2/MS24/MS24_hab3toExt/MS24_hab3toExt.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS24/MS24_hab3toExt/MS24_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS24/MS24_hab3toExt_buzcode_analysis',
        lfp_ch    = 65,  # ch243 rejected (REM collapsed either way), see run_sleep_score.m
        rec_start = datetime(2026, 6, 30, 9, 28, 0),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-02: only 7 hab-day blocks (0 Sucrose) -- this
        # segment's recording was cut off (known LF gap, see
        # project_data_collection_2026_09 memory) BEFORE the baseline-IOC/LiCl
        # moment, which shows up instead at the start of MS24_CTAtoExt below.
        licl_time_s = None,
    ),
    'MS24_hab3toExt_videocorr': dict(
        session   = 'MS24_hab3toExt_videocorr',
        mat_file  = '/media/anan/diskh2/MS24/MS24_hab3toExt/MS24_hab3toExt_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS24/MS24_hab3toExt/MS24_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS24/MS24_hab3toExt_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2026, 6, 30, 9, 28, 0),
        licl_time_s = None,
    ),
    'MS24_CTAtoExt': dict(
        session   = 'MS24_CTAtoExt',
        # FIXED 2026-12-01: was pointing at the stale auto-threshold,
        # pre-video-correction file (REM 12.4%, WAKE 37.0%) -- this project's
        # own documented final decision (project_buzcode_all_rats_2026_09
        # memory, "MS24_CTAtoExt finalized 2026-10-06") is the mean+1SD
        # (THthresh=0.4826) + video-corrected result (REM 2.8%, WAKE 46.6%,
        # NREM identical at 48.2% either way), confirmed to exactly match
        # both this file and its NAS mirror at
        # Z:\Peleg\MS24\MS24_CTAtoExt_Buzaki_results\. The stale version was
        # silently inflating MS24's measured total sleep (NREM+REM) by ~9.6
        # percentage points (60.6% vs the correct 51.0%) purely from
        # movement mislabeled as REM -- this is what made MS24 look like
        # such an extreme sleep outlier in the 2026-11-29/12-01 epoch
        # analyses (see project_sleep_epoch_detection_2026_11 memory).
        mat_file  = '/media/anan/diskh2/MS24/MS24_CTAtoExt_manualTH/MS24_CTAtoExt_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS24/MS24_CTAtoExt/MS24_CTAtoExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS24/MS24_CTAtoExt_buzcode_analysis',
        lfp_ch    = 65,  # ch254 rejected 2026-10-04, see run_sleep_score.m
        rec_start = datetime(2026, 7, 1, 9, 57, 11),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-02: blk1 (00:17:51-00:27:47, 20 Suc:10:10:10)
        # is itself the baseline-IOC/CTA-induction block -- this segment's
        # recording restart happened to begin right around the injection
        # moment (corrects the earlier assumption that this segment has no
        # Training day at all). LiCl = blk1 start + 15min.
        licl_time_s = 1071.24 + 15 * 60,
        # Spike-sorted data mirrored 2026-11-05 from Z:\Mai\MS24\MS24_CTAtoExt_g0\
        # kilosort3_0_26\ -- the CORRECT sort, confirmed via Mai/Alina's own
        # sessions.py (see reference_mai_sessions_py memory): the earlier
        # Z:\Peleg\MS24\MS24_Spike_Sorted_Data\ mirror (2026-10-20) was from
        # the WRONG segment (MS24_hab3toExt_g0, no real Training day) and has
        # been overwritten with this one. 19 good units. No spike_time_offset_s
        # needed -- this segment's spike_times.npy is already 0-based from its
        # own true recording start (confirmed via its spike_seconds_info.json,
        # offset_seconds_applied=0.0, min_spike_second~0).
        spike_sorted_dir = f'{NAS_PELEG}/MS24/MS24_Spike_Sorted_Data',
        # GC/S1 depth boundary -- PROVISIONAL (per Mai's own
        # config/gc_boundaries.csv, provisional=True, "recount after
        # preprocessing"). gc_upper_um=2600, lower_edge_um=750 (units below
        # 750 excluded from both regions, not just GC -- unlike every other
        # rat's gc_bounds_um=(0, upper) convention, see assign_regions()).
        gc_bounds_um = (750, 2600.0),
    ),
    'MS24_CTAtoExt_videocorr': dict(
        session   = 'MS24_CTAtoExt_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS24/MS24_CTAtoExt_manualTH/MS24_CTAtoExt_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS24/MS24_CTAtoExt/MS24_CTAtoExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS24/MS_24_Raw_Data/MS24_CTAtoExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS24/MS24_CTAtoExt_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2026, 7, 1, 9, 57, 11),
        licl_time_s = 1071.24 + 15 * 60,
    ),
    'MS25': dict(
        session   = 'MS25_hab3toExt',
        # FIXED 2026-12-01: same stale-pointer bug as MS24_CTAtoExt (see its
        # entry above) -- was pointing at the plain, pre-video-correction
        # file (REM 8.6%, WAKE 42.7%). Project's own documented final
        # decision (project_buzcode_all_rats_2026_09 memory, "MS25
        # finalized as mean+1SD+video-corr") is REM 1.5%, WAKE 49.8%, NREM
        # identical at 46.0% either way -- confirmed exact match. Stale
        # version inflated MS25's measured total sleep by ~7.1 points
        # (54.6% vs correct 47.5%), the second-largest sleep "outlier" in
        # the 2026-11-29/12-01 epoch analyses after MS24.
        mat_file  = '/media/anan/diskh2/MS25/MS25_hab3toExt_manualTH/MS25_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS25/MS25_hab3toExt/MS25_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS25/MS_25_Raw_Data/MS25_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS25/MS25_buzcode_analysis',
        lfp_ch    = 264,
        rec_start = datetime(2026, 7, 28, 9, 39, 59),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-02: clean canonical pattern, blk8 =
        # baseline-IOC (20 Suc:10:10:10) at rec 87724.1s.
        licl_time_s = 87724.1 + 15 * 60,
        # Spike-sorted data mirrored 2026-11-05 from Z:\Mai\MS25\MS25_hab3toExt_g0\
        # kilosort4_1_23h_to_end_stock\ -- the chosen sort of the two
        # candidates (vs. kilosort3_0_inf_mai, 49 units): confirmed via
        # Mai/Alina's own sessions.py (see reference_mai_sessions_py memory),
        # which picks this one for its richer unit count (129 good units) and
        # because its window starts at the same absolute hour-23 mark as
        # every other rat's. No spike_time_offset_s needed -- this sort's
        # spike_times.npy is already absolute-time 0-based (confirmed via its
        # own spike_seconds_info.json: offset_seconds_applied=0.0,
        # min_spike_second~82,802s = ~23h, matching the window directly).
        spike_sorted_dir = f'{NAS_PELEG}/MS25/MS25_Spike_Sorted_Data',
        # GC/S1 depth boundary -- PROVISIONAL (per Mai's own
        # config/gc_boundaries.csv, provisional=True, "recount after
        # preprocessing"). gc_upper_um=2500, lower_edge_um=750 (units below
        # 750 excluded from both regions, not just GC -- unlike every other
        # rat's gc_bounds_um=(0, upper) convention, see assign_regions()).
        gc_bounds_um = (750, 2500.0),
    ),
    'MS11': dict(
        session   = 'MS11_hab3',
        mat_file  = '/media/anan/diskh2/MS11/MS11_hab3/MS11_hab3.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS11/MS11_hab3/MS11_hab3.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_VideoMovement.npy',
        # No _corr variant of the sync file exists for MS11 (unlike the taste
        # files below) -- this is the only one Mai's share has.
        sync_file = f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_7_0.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS11/MS11_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 5, 27, 9, 41, 49),
        # CORRECTED 2026-09-22 -- this was wrongly `None` ("hab-day-only
        # recording; no CTA/LiCl event in this session"), based only on
        # buzcode sleep-scoring having been done for Hab D3 alone. The
        # Neuropixels/Kilosort recording (MS11_hab3_g0) actually extends
        # through a full Training day: its own taste-event blocks show the
        # same double-Sucrose Block 1 signature as MS08/MS09 (20 Sucrose vs.
        # 10 each Water/NaCl/Acid, at t=88694.3-89292.2s), confirmed directly
        # from the raw _corr.txt event files, not assumed. Same rule as
        # MS08/MS09: LiCl ~5min after Block 1's last tastant.
        licl_time_s = 89292.224696 + 5 * 60,
        # Mirrored from Z:\Mai\MS11\MS11_hab3_g0\kilosort4_23_49h_mai\
        # 2026-09-22, same minimal file set as MS08/MS09.
        spike_sorted_dir = f'{NAS_PELEG}/MS11/MS11_Spike_Sorted_Data',
        # GC/S1 depth boundary (um from probe tip), from
        # Z:\Mai\electrode_track_boundaries_GC_somato.xlsx -- see
        # feedback_gc_s1_separation memory.
        gc_bounds_um = (744.139472507823, 1095.7532409476978),
    ),
    'MS11_videocorr': dict(
        session   = 'MS11_hab3_videocorr',
        mat_file  = '/media/anan/diskh2/MS11/MS11_hab3/MS11_hab3_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS11/MS11_hab3/MS11_hab3.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_7_0.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS11/MS_11_Raw_Data/MS11_hab3_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS11/MS11_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 5, 27, 9, 41, 49),
        licl_time_s = 89292.224696 + 5 * 60,
        spike_sorted_dir = f'{NAS_PELEG}/MS11/MS11_Spike_Sorted_Data',
        gc_bounds_um = (744.139472507823, 1095.7532409476978),  # see 'MS11' entry above
    ),
    'MS08': dict(
        session   = 'MS08_hab3toExp',
        mat_file  = '/media/anan/diskh2/MS08/MS08_hab3toExp/MS08_hab3toExp.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS08/MS08_hab3toExp/MS08_hab3toExp.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS08/MS_08_Raw_Data/MS08_VideoMovement.npy',
        sync_file = f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS08/MS08_buzcode_analysis',
        lfp_ch    = 370,  # theta channel; SW channel is fixed at 65 for both -- see run_sleep_score_ms08.m
        rec_start = datetime(2025, 3, 4, 9, 0, 9),
        # Derived empirically from taste-event blocks, not assumed: grouping
        # all taste events into blocks (gap>30min = new block) gives 7
        # zero-Sucrose blocks (Hab D3, hours 1.5-15h) then 7 more blocks
        # starting at hour ~25.0h whose first block has *double* Sucrose
        # deliveries (20 vs the usual 10) -- the CTA-induction block (this
        # is "Block 1" in Experiment Protocol and Procedure.md's own
        # numbering: 50 trials, 20 Sucrose + 10 each Water/NaCl/CA).
        # LiCl is injected ~5min AFTER Block 1 ends (its last tastant,
        # t=90588.5s), not after it starts -- corrected 2026-09-17 after
        # Peleg caught the LiCl marker landing mid-block on the hourly
        # plots; the earlier version wrongly used firstevent+7min.
        licl_time_s = 90588.5 + 5 * 60,
        # Minimal raw Kilosort4/Phy output (kilosort4_23_49h_mai, Phy-curated,
        # 41 "good" units), mirrored from Z:\Mai\MS08\MS08_hab3toExp_g1\ --
        # see TODO.md "Mirrored MS08's minimal raw spike-sorted data" (2026-09-17).
        spike_sorted_dir = f'{NAS_PELEG}/MS08/MS08_Spike_Sorted_Data',
    ),
    'MS08_videocorr': dict(
        session   = 'MS08_hab3toExp_videocorr',
        mat_file  = '/media/anan/diskh2/MS08/MS08_hab3toExp/MS08_hab3toExp_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS08/MS08_hab3toExp/MS08_hab3toExp.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS08/MS_08_Raw_Data/MS08_VideoMovement.npy',
        sync_file = f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_MAI}/MS08/MS08_hab3toExp_g1/MS08_hab3toExp_g1_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS08/MS08_buzcode_analysis',
        lfp_ch    = 370,
        rec_start = datetime(2025, 3, 4, 9, 0, 9),
        licl_time_s = 90588.5 + 5 * 60,
        spike_sorted_dir = f'{NAS_PELEG}/MS08/MS08_Spike_Sorted_Data',
    ),
    'MS09': dict(
        session   = 'MS09_hab3_ext',
        mat_file  = '/media/anan/diskh2/MS09/MS09_hab3_ext/MS09_hab3_ext.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS09/MS09_hab3_ext/MS09_hab3_ext.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS09/MS09_buzcode_analysis',
        lfp_ch    = 65,  # reverted to original -- no clean theta channel found for MS09,
                         # see run_sleep_score.m and README "Known limitations"
        rec_start = datetime(2025, 3, 18, 9, 20, 11),
        # Same derivation as MS08: 7 zero-Sucrose blocks (Hab D3, hours
        # 0.66-14.66h) then 7 more blocks starting at hour ~24.66h whose
        # first block has double Sucrose (20 vs the usual 10) -- the
        # CTA-induction block ("Block 1"). LiCl is injected ~5min after
        # Block 1's last tastant (t=89388.7s), not after its first --
        # corrected 2026-09-17, see MS08's comment above.
        licl_time_s = 89388.7 + 5 * 60,
        # Same Kilosort4/Phy mirror pattern as MS08 -- see TODO.md "Mirrored the
        # same minimal spike-sorted data set for MS09" (2026-09-17).
        spike_sorted_dir = f'{NAS_PELEG}/MS09/MS09_Spike_Sorted_Data',
        # GC/S1 depth boundary (um from probe tip, same convention as
        # cluster_info.tsv's own `depth` column), from Mai's histology track
        # reconstruction: Z:\Mai\electrode_track_boundaries_GC_somato.xlsx.
        # Found and confirmed with Peleg 2026-11-04 -- see
        # feedback_gc_s1_separation memory (standing rule from Anan Moran:
        # always separate GC vs S1 populations, never pool them).
        gc_bounds_um = (556, 1411),
    ),
    'MS09_videocorr': dict(
        session   = 'MS09_hab3_ext_videocorr',
        mat_file  = '/media/anan/diskh2/MS09/MS09_hab3_ext/MS09_hab3_ext_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS09/MS09_hab3_ext/MS09_hab3_ext.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS09/MS_09_Raw_Data/MS09_hab3_ext_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS09/MS09_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 3, 18, 9, 20, 11),
        licl_time_s = 89388.7 + 5 * 60,
        spike_sorted_dir = f'{NAS_PELEG}/MS09/MS09_Spike_Sorted_Data',
        gc_bounds_um = (556, 1411),  # see 'MS09' entry above
    ),
    'MS15_manualTH': dict(
        session   = 'MS15_manualTH',
        mat_file  = '/media/anan/diskh2/MS15/MS15_hab3toExt_manualTH/MS15_manualTH.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS15/MS15_hab3toExt/MS15_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = None,  # MS15 has no video (confirmed by Mai)
        sync_file = f'{NAS_PELEG}/MS15/MS_15_Raw_Data/MS15_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS15/MS_15_Raw_Data/MS15_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS15/MS_15_Raw_Data/MS15_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS15/MS_15_Raw_Data/MS15_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS15/MS_15_Raw_Data/MS15_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS15/MS15_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 8, 19, 9, 29, 49),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-06: clean canonical pattern, blk8 =
        # baseline-IOC (20 Suc:10:10:10) at rec 88215.9s. LiCl = blk8 start + 15min.
        licl_time_s = 88215.9 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory.
        # MS15's accepted sleep-scoring key (no video exists for this rat).
        spike_sorted_dir = f'{NAS_PELEG}/MS15/MS15_Spike_Sorted_Data',
        # GC/S1 depth boundary (um from probe tip), from
        # Z:\Mai\electrode_track_boundaries_GC_somato.xlsx -- see
        # feedback_gc_s1_separation memory.
        gc_bounds_um = (1232, 1759),
    ),
    'MS18_videocorr': dict(
        session   = 'MS18_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS18/MS18_hab3toExt_manualTH/MS18_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS18/MS18_hab3toExt/MS18_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS18/MS_18_Raw_Data/MS18_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS18/MS18_buzcode_analysis',
        lfp_ch    = 65,
        rec_start = datetime(2025, 11, 26, 9, 32, 1),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-06: clean canonical pattern, blk8 =
        # baseline-IOC (20 Suc:10:10:10) at rec 89281.6s. LiCl = blk8 start + 15min.
        licl_time_s = 89281.6 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory.
        spike_sorted_dir = f'{NAS_PELEG}/MS18/MS18_Spike_Sorted_Data',
        # spike_times.npy is 0-based from this tcat segment's own start (the
        # "23_50h" sorter name means it covers hours 23-50 of the absolute
        # recording), not the recording's true t=0. CORRECTED 2026-11-05:
        # the real value is exactly 23*3600s, found in Mai/Alina's own
        # `mai_moranlab_package_repo/notebooks/sessions.py`
        # (spike_time_offset_s=23*3600 for this exact rat+sorter) -- NOT the
        # ~66,877s this project first guessed from this folder's own
        # .ap.meta firstSample/imSampRate, which was close enough to look
        # plausible (real spikes in every block window) but wrong. See
        # reference_mai_sessions_py memory.
        spike_time_offset_s = 23 * 3600,
        # GC/S1 depth boundary (um from probe tip), from
        # Z:\Mai\electrode_track_boundaries_GC_somato.xlsx -- see
        # feedback_gc_s1_separation memory. Note: that file flags MS18's
        # bregma value itself as unconfirmed (" לבדוק" = "to check"), but
        # gc_lower_um/gc_upper_um are given as plain numbers, not flagged.
        gc_bounds_um = (0, 1328),
    ),
    'MS20_videocorr': dict(
        session   = 'MS20_manualTH_videocorr',
        mat_file  = '/media/anan/diskh2/MS20/MS20_hab3toExt_manualTH/MS20_manualTH_videocorr.SleepState.states.mat',
        lfp_mat   = '/media/anan/diskh2/MS20/MS20_hab3toExt/MS20_hab3toExt.SleepScoreLFP.LFP.mat',
        mov_file  = f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_VideoMovement.npy',
        sync_file = f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_hab3toExt_g0_tcat.nidq.xd_0_7_0_corr.txt',
        taste_files = {
            'Water'  : f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_hab3toExt_g0_tcat.nidq.xd_0_1_0_corr.txt',
            'Sucrose': f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_hab3toExt_g0_tcat.nidq.xd_0_2_0_corr.txt',
            'Salt'   : f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_hab3toExt_g0_tcat.nidq.xd_0_3_0_corr.txt',
            'Acid'   : f'{NAS_PELEG}/MS20/MS_20_Raw_Data/MS20_hab3toExt_g0_tcat.nidq.xd_0_4_0_corr.txt',
        },
        out_dir   = f'{NAS_PELEG}/MS20/MS20_buzcode_analysis',
        lfp_ch    = 229,
        rec_start = datetime(2026, 1, 6, 9, 52, 23),  # from .lf.meta fileCreateTime
        # Block-detected 2026-10-06: clean canonical pattern, blk8 =
        # baseline-IOC (20 Suc:10:10:10) at rec 86861.3s. LiCl = blk8 start + 15min.
        licl_time_s = 86861.3 + 15 * 60,
        # Mirrored 2026-10-20, see project_spike_sorted_data_mirror_2026_10 memory.
        spike_sorted_dir = f'{NAS_PELEG}/MS20/MS20_Spike_Sorted_Data',
        # GC/S1 depth boundary from the lab-wide status dashboard (not
        # electrode_track_boundaries_GC_somato.xlsx, no entry there yet) --
        # see MS21_videocorr's comment above for the full interpretation
        # note and caveat (reference_lab_dashboard_artifact memory,
        # confirmed with Peleg 2026-11-05).
        gc_bounds_um = (0, 1517.0),
    ),
}

TASTE_COLORS = {'Water': 'blue', 'Sucrose': 'orange', 'Salt': 'red', 'Acid': 'green'}
FS_OUT  = 250
MOV_FPS = 25

STATE_Y   = {1: 2,         3: 0,         5: 1}
STATE_COL = {1: '#e06c3a', 3: '#4a90d9', 5: '#5cb85c'}
STATE_LBL = {1: 'WAKE',   3: 'NREM',    5: 'REM'}

GAP_THRESH = 1000.0  # seconds; a gap bigger than this starts a new taste-delivery block


def derive_training_blocks(all_events, licl_time_s, sorted_min=-np.inf, sorted_max=np.inf):
    """Group taste events into delivery blocks by gap-detection on the raw
    timestamps themselves (not any pre-computed block-boundary file), then
    anchor on the LiCl injection time to pick out the Training day's Block
    1-7 specifically -- NOT just "however many blocks happen to fall inside
    the sorted window". That distinction matters for spike-level callers:
    MS08's standard sorted window (kilosort4_23_49h_mai, hours 23-49) happens
    to stop just short of Day 5's "Block 8" (per Experiment Protocol and
    Procedure.md), so for MS08 counting blocks-in-window gives 7 either way
    -- but MS09's sorted window includes Block 8 too, so a naive count finds
    8 and silently includes a Day-5 block in what's supposed to be a
    Training-day-only analysis. Block 1 = the block ending most recently
    before licl_time_s; Blocks 2-7 are the 6 blocks immediately following
    it. sorted_min/sorted_max default to -inf/+inf (no-op) for callers that
    have no spike-sorted window to check against (e.g. sleep-only analyses --
    see feedback_no_script_duplication memory; moved here from
    NeuralAnalysis/cluster_responsiveness.py, its original caller, so a
    sleep-only script can reuse it without pulling in that script's
    zetapy/statsmodels/openpyxl dependencies)."""
    gaps = np.diff(all_events)
    starts_idx = np.concatenate([[0], np.where(gaps > GAP_THRESH)[0] + 1])
    ends_idx = np.concatenate([np.where(gaps > GAP_THRESH)[0] + 1, [len(all_events)]])
    all_blocks = [(all_events[s], all_events[e - 1]) for s, e in zip(starts_idx, ends_idx)]

    pre_licl = [i for i, (t0, t1) in enumerate(all_blocks) if t1 < licl_time_s]
    assert pre_licl, "no taste-delivery block found ending before the configured LiCl injection time"
    block1_idx = pre_licl[-1]

    training_blocks = all_blocks[block1_idx:block1_idx + 7]
    assert len(training_blocks) == 7, (
        f"only found {len(training_blocks)} blocks from Block 1 onward, expected 7 "
        f"-- check this animal's taste-event files cover the full Training day"
    )
    t0_first, t1_last = training_blocks[0][0], training_blocks[-1][1]
    assert t0_first >= sorted_min and t1_last <= sorted_max, (
        f"Training day blocks span {t0_first:.1f}-{t1_last:.1f}s but sorted spikes only cover "
        f"{sorted_min:.1f}-{sorted_max:.1f}s"
    )

    next_idx = block1_idx + 7
    if next_idx < len(all_blocks):
        extra_t0, extra_t1 = all_blocks[next_idx]
        if extra_t0 >= sorted_min and extra_t1 <= sorted_max:
            print(f"  (note: an 8th block at {extra_t0:.1f}-{extra_t1:.1f}s was also detected -- "
                  f"almost certainly Day 5's 'Block 8'; deliberately excluded, Training day only)")

    return training_blocks


def load_spike_sorted_data(cfg):
    """Loads the minimal raw Kilosort/Phy output for one animal (spike_times.npy,
    spike_clusters.npy, cluster_group.tsv's "good" units, the true AP-band
    sample rate from *.imec0.ap.meta) plus its raw taste-event files -- the
    shared starting point for any spike-level analysis. Moved here from
    NeuralAnalysis/cluster_responsiveness.py, its original caller (2026-10-12),
    for the same reason derive_training_blocks was moved above: so a
    peleg_env-only script doesn't need cluster_responsiveness.py's zetapy/
    statsmodels/openpyxl dependencies just to reuse this loader."""
    spike_dir = cfg['spike_sorted_dir']
    if spike_dir is None:
        raise ValueError("This animal has no spike_sorted_dir configured (no Training day recorded).")

    meta_files = glob.glob(f"{spike_dir}/*.imec0.ap.meta")
    assert len(meta_files) == 1, f"expected exactly one .imec0.ap.meta in {spike_dir}, found {meta_files}"
    meta_text = open(meta_files[0]).read()
    sample_rate = float(re.search(r"imSampRate=([\d.]+)", meta_text).group(1))

    spike_times_samples = np.load(f"{spike_dir}/spike_times.npy").flatten()
    # Some rats' sorted spike_times.npy is 0-based from the start of a tcat
    # segment that itself begins partway into the absolute recording (not
    # from the recording's true t=0) -- confirmed for MS18 (2026-11-05):
    # its .ap.meta firstSample/imSampRate gives an offset of ~66,877s
    # (~18.6h), three orders of magnitude bigger than every other rat's
    # (all under ~200s, negligible) -- see spike_time_offset_s on MS18's
    # ANIMALS entry for the full confirmation (matches the
    # "blocks_by_day_23.0h-50.0h.json" filename AND Alina's independent
    # claim that only Block 8 is missing from this sort, not Blocks 2-7).
    # Don't assume this generalizes to any other rat with a similar symptom
    # (MS22 looks the same on the surface but its own firstSample offset is
    # tiny, like the working rats -- a real, different, unresolved gap).
    offset_s = cfg.get('spike_time_offset_s', 0)
    if offset_s:
        spike_times_samples = spike_times_samples + offset_s * sample_rate
    spike_clusters = np.load(f"{spike_dir}/spike_clusters.npy").flatten()

    good_clusters = []
    with open(f"{spike_dir}/cluster_group.tsv") as f:
        reader = csv.DictReader(f, delimiter="\t")
        label_col = "group" if "group" in reader.fieldnames else "KSLabel"
        for row in reader:
            if row[label_col] == "good":
                good_clusters.append(int(row["cluster_id"]))

    events_by_taste = {t: np.loadtxt(path) for t, path in cfg['taste_files'].items()}
    all_events = np.sort(np.concatenate(list(events_by_taste.values())))

    return spike_times_samples, spike_clusters, sample_rate, good_clusters, events_by_taste, all_events


def load_taste_events_only(cfg):
    """Just `events_by_taste`/`all_events` from load_spike_sorted_data above,
    WITHOUT touching spike_times.npy/spike_clusters.npy (the slow part --
    those can be hundreds of millions of samples for a ~73h recording).
    Added 2026-12-01 because block timing (derive_training_blocks, Block 1's
    own start time, etc.) never needs spike data at all, but every caller
    was going through the full load_spike_sorted_data anyway -- Peleg caught
    a case where a pure plotting tweak (no new spike-level computation)
    still re-triggered a full, slow spike reload just to get Block 1's
    timestamp. Use this instead whenever only block/event timing is needed."""
    events_by_taste = {t: np.loadtxt(path) for t, path in cfg['taste_files'].items()}
    all_events = np.sort(np.concatenate(list(events_by_taste.values())))
    return events_by_taste, all_events


def assign_regions(good_clusters, cfg, label_undefined=False):
    """Maps each good cluster to 'GC' or 'S1', per the standing rule from
    Anan Moran (Peleg's meeting, 2026-11-04): single-neuron analyses must
    always separate GC and S1 populations, never pool them -- see
    feedback_gc_s1_separation memory.

    Uses this animal's `gc_bounds_um` config value (gc_lower_um, gc_upper_um:
    depth in um from the probe tip, from Mai's histology track
    reconstruction, Z:\\Mai\\electrode_track_boundaries_GC_somato.xlsx)
    against each cluster's own `depth` in cluster_info.tsv -- same
    tip-referenced convention, confirmed against MS09's real depth range
    (360-3840um, spanning the full probe) 2026-11-04. A cluster shallower
    than gc_lower_um (ventral to GC -- the boundary file's "dist_tip_to_AIV"
    column implies agranular insular cortex there, not GC or S1) is left out
    of the returned map entirely, per Peleg's explicit call that day.

    By default (label_undefined=False) returns {} for an animal with no
    gc_bounds_um yet -- callers should treat that as "can't run this
    analysis for this animal yet" and stop, not silently fall back to one
    pooled population. With label_undefined=True, every cluster in
    good_clusters gets an entry instead -- 'undefined' for a cluster
    ventral to GC, or for every cluster if this animal has no gc_bounds_um
    at all -- for cross-rat tables that want every unit labeled rather than
    filtered (e.g. NeuralAnalysis/fano_factor_total.py's FanoFactorTotal.csv,
    2026-11-04)."""
    bounds = cfg.get('gc_bounds_um')
    if not bounds:
        return {cid: 'undefined' for cid in good_clusters} if label_undefined else {}
    gc_lower, gc_upper = bounds

    depths = {}
    with open(f"{cfg['spike_sorted_dir']}/cluster_info.tsv") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if row["depth"] not in ("", None):
                depths[int(row["cluster_id"])] = float(row["depth"])

    regions = {}
    for cid in good_clusters:
        depth = depths.get(cid)
        if depth is None or depth < gc_lower:
            if label_undefined:
                regions[cid] = 'undefined'
            continue
        regions[cid] = 'GC' if depth <= gc_upper else 'S1'
    return regions


def plain_label(animal_key):
    """Strip known pipeline-variant suffixes (_videocorr, _manualTH) to get
    the plain rat/segment label used for Z:\\Peleg folder and file naming.
    An ANIMALS dict key may point at a specific scoring variant (e.g.
    'MS14_videocorr' for that rat's final video-corrected result, or
    'MS18_videocorr' where no plain 'MS18' key even exists) while the share
    still keeps one folder/file set per rat/segment, not one per variant --
    so downstream scripts (training_day_sleep_state_extraction.py,
    sleep_char.py) can look up a variant key for the right data while still
    writing/finding output under the plain name (e.g. MS14_Training_Day,
    not MS14_videocorr_Training_Day)."""
    label = animal_key
    while True:
        new = re.sub(r'(_manualTH|_videocorr)$', '', label)
        if new == label:
            return label
        label = new


def copy_to_share_safely(local_path, nas_dir):
    """Copy local_path onto the gvfs-SMB share via a hidden temp name, then
    an atomic rename onto the real filename -- never writes the final
    filename's content directly.

    Why: copying straight to the destination filename and asserting
    `size matches` immediately after `shutil.copyfile` can crash the process
    (on a mismatch) right as the gvfs-SMB mount is still flushing the write.
    That reproducibly left one destination file (MS08_sleep_char.png)
    permanently corrupted server-side -- stat/rm/overwrite all failing with
    EINVAL, recoverable only by deleting it from a Windows client directly --
    twice in a row, 2026-09-17. Verifying via a retry loop instead of an
    instant crash, and only ever writing full content to a throwaway temp
    name, avoids repeating that failure mode against the real filename.

    Second bug found 2026-09-22 (NeuralAnalysis/cluster_responsiveness.py,
    re-running against output that already existed on the share from a prior
    run): `os.replace` is supposed to atomically overwrite `dest` if it
    already exists, per POSIX -- but over this gvfs-SMB mount it raised
    `FileExistsError` instead, killing a 27-minute run at the copy step,
    after all the real computation had already finished locally. Falling
    back to an explicit remove-then-rename handles that mount's rename
    semantics without weakening the atomicity guarantee on a normal
    filesystem (where the `except` branch simply never triggers).
    """
    dest = os.path.join(nas_dir, os.path.basename(local_path))
    tmp_dest = os.path.join(nas_dir, f'.tmp_{os.path.basename(local_path)}')
    shutil.copyfile(local_path, tmp_dest)

    local_size = os.path.getsize(local_path)
    for attempt in range(5):
        if os.path.getsize(tmp_dest) == local_size:
            break
        time.sleep(0.5)
    else:
        print(f'  [WARNING] {tmp_dest} did not match {local_path}\'s size after '
              f'retries -- leaving it in place rather than renaming over {dest}.')
        return

    try:
        os.replace(tmp_dest, dest)
    except FileExistsError:
        os.remove(dest)
        os.replace(tmp_dest, dest)


def copy_tree_to_share_safely(local_root, nas_root):
    """Like copy_to_share_safely, but walks local_root recursively, creating
    matching subfolders under nas_root -- for scripts whose output is split
    into GC/S1 subfolders (see assign_regions, feedback_gc_s1_separation
    memory). Returns (n_copied, failed) where failed is a list of
    (relative_path, error) tuples."""
    copied = 0
    failed = []
    for dirpath, _dirnames, filenames in os.walk(local_root):
        rel = os.path.relpath(dirpath, local_root)
        dest_dir = nas_root if rel == '.' else os.path.join(nas_root, rel)
        os.makedirs(dest_dir, exist_ok=True)
        for fname in filenames:
            try:
                copy_to_share_safely(os.path.join(dirpath, fname), dest_dir)
                copied += 1
            except Exception as e:
                failed.append((os.path.join(rel, fname), str(e)))
    return copied, failed


def main():
    animal = sys.argv[1] if len(sys.argv) > 1 else 'MS08'
    cfg = ANIMALS[animal]
    out_dir = f'/tmp/{animal}_buzcode_analysis_hourly'
    os.makedirs(out_dir, exist_ok=True)

    # ── Load buzcode metrics ──────────────────────────────────────────────
    print('Loading SleepState...')
    with h5py.File(cfg['mat_file'], 'r') as f:
        t       = np.array(f['SleepState/idx/timestamps']).flatten()
        states  = np.array(f['SleepState/idx/states']).flatten()
        t_clus  = np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/t_clus']).flatten()
        bsw     = np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/broadbandSlowWave']).flatten()
        thratio = np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/thratio']).flatten()
        motion  = np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/motiondata']).flatten()
        sw_thr  = float(np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/histsandthreshs/swthresh']).flatten()[0])
        th_thr  = float(np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/histsandthreshs/THthresh']).flatten()[0])
        mo_thr  = float(np.array(f['SleepState/detectorinfo/detectionparms/SleepScoreMetrics/histsandthreshs/MotionThresh']).flatten()[0])

    dt       = np.diff(t, append=t[-1])
    wake_pct = 100 * dt[states == 1].sum() / t[-1]
    nrem_pct = 100 * dt[states == 3].sum() / t[-1]
    rem_pct  = 100 * dt[states == 5].sum() / t[-1]
    print(f'  Duration {t[-1]/3600:.1f}h  |  WAKE {wake_pct:.1f}%  NREM {nrem_pct:.1f}%  REM {rem_pct:.1f}%')
    print(f'  Thresholds  SW={sw_thr:.3f}  TH={th_thr:.3f}  EMG={mo_thr:.3f}')

    print('Loading LFP...')
    lfp_mat  = sio.loadmat(cfg['lfp_mat'], struct_as_record=False, squeeze_me=True)
    lfp_data = lfp_mat['SleepScoreLFP'].thLFP.astype(np.float32)
    print(f'  {lfp_data.shape[0]} samples  ({lfp_data.shape[0]/FS_OUT/3600:.2f} h at {FS_OUT} Hz)')

    if cfg.get('mov_file') is not None:
        print('Loading video movement...')
        mov_raw = np.load(cfg['mov_file']).astype(np.float32)
        n_sec   = len(mov_raw) // MOV_FPS
        mov_1hz = mov_raw[:n_sec * MOV_FPS].reshape(n_sec, MOV_FPS).mean(axis=1)
        log_mov      = np.log1p(mov_1hz)
        mov_wake_thr = float(np.expm1(log_mov.mean() + 1.5 * log_mov.std()))
    else:
        print('No video for this animal -- skipping movement panel.')
        mov_1hz = None
        mov_wake_thr = None

    with open(cfg['sync_file']) as f:
        video_sync_offset = float(f.readline().strip())
    print(f'  Video sync offset: {video_sync_offset:.3f} s')

    print('Loading taste events...')
    taste_events = []
    for name, path in cfg['taste_files'].items():
        times = [float(l.strip()) for l in open(path) if l.strip()]
        for t_sec in times:
            taste_events.append((t_sec, name, TASTE_COLORS[name]))
        print(f'  {name}: {len(times)} events')

    licl_time_s = cfg.get('licl_time_s')
    if licl_time_s is not None:
        print(f'  LiCl injection marker: t={licl_time_s:.1f}s ({licl_time_s/3600:.3f}h) = '
              f'{cfg["rec_start"] + timedelta(seconds=licl_time_s)}')

    b_notch, a_notch = signal.iirnotch(50, 200, FS_OUT)
    total_hours = int(np.ceil(t[-1] / 3600))

    # ══════════════════════════════════════════════════════════════════════
    #  PART 1 — 3 distribution PNGs
    # ══════════════════════════════════════════════════════════════════════
    print('\n[1/2] Saving metric distribution plots...')
    dist_cfg = [
        ('SW_distribution',     bsw,     sw_thr, '#4a90d9', 'Slow Wave Power',       'NREM',   'Wake / REM'),
        ('Theta_distribution',  thratio, th_thr, '#9b59b6', 'Theta Ratio',           'Low θ',  'REM'),
        ('Motion_distribution', motion,  mo_thr, '#27ae60', 'Motion (EMG from LFP)', 'Still',  'Moving / Wake'),
    ]
    for fname, data, thresh, clr, title, ll, rl in dist_cfg:
        fig, ax = plt.subplots(figsize=(8, 5), facecolor='white')
        fig.suptitle(f'{cfg["session"]}  —  {title}\n'
                     f'WAKE {wake_pct:.1f}%   NREM {nrem_pct:.1f}%   REM {rem_pct:.1f}%',
                     fontsize=12, fontweight='bold')

        data_clean = data[np.isfinite(data)]
        counts, edges = np.histogram(data_clean, bins=55, range=(0, 1), density=False)
        counts  = counts / counts.sum()
        centers = (edges[:-1] + edges[1:]) / 2
        width   = edges[1] - edges[0]
        c_rgb   = np.array(plt.matplotlib.colors.to_rgb(clr))
        c_light = c_rgb * 0.4 + 0.6

        ax.bar(centers[centers <= thresh], counts[centers <= thresh], width=width, color=c_rgb, alpha=0.75)
        ax.bar(centers[centers >= thresh], counts[centers >= thresh], width=width, color=c_light, alpha=0.60)

        kde   = gaussian_kde(data_clean, bw_method=0.07)
        x_kde = np.linspace(0, 1, 600)
        y_kde = kde(x_kde) * width
        ax.plot(x_kde, y_kde, color=c_rgb * 0.5, linewidth=2.2, zorder=5)

        peaks, _ = find_peaks(y_kde, prominence=y_kde.max() * 0.08, distance=25)
        for p in peaks:
            ax.axvline(x_kde[p], color='#444', linestyle='--', linewidth=1.1, alpha=0.7)
            ax.text(x_kde[p], y_kde[p] * 1.07, f'{x_kde[p]:.2f}', ha='center', va='bottom', fontsize=9, color='#333')

        y_top = max(counts.max(), y_kde.max()) * 1.4
        ax.set_ylim(0, y_top)
        ax.axvline(thresh, color='#c0392b', linewidth=2.2, zorder=6)
        ax.text(thresh + 0.02, y_top * 0.93, f'thr\n{thresh:.2f}', color='#c0392b', fontsize=9, fontweight='bold', va='top')
        ax.text(thresh * 0.5,            y_top * 0.80, ll, ha='center', fontsize=11, fontweight='bold', color=c_rgb * 0.55)
        ax.text(thresh + (1-thresh)*0.5, y_top * 0.80, rl, ha='center', fontsize=11, fontweight='bold', color=c_light * 0.65)

        ax.set_xlabel('Normalized value (0 → 1)', fontsize=11)
        ax.set_ylabel('Proportion of time', fontsize=11)
        ax.set_xlim(0, 1)
        ax.spines[['top', 'right']].set_visible(False)
        ax.grid(axis='y', linestyle='--', alpha=0.2)
        plt.tight_layout()

        out = os.path.join(out_dir, f'{fname}.png')
        fig.savefig(out, dpi=180, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        print(f'  Saved → {out}')

    # ══════════════════════════════════════════════════════════════════════
    #  PART 2 — Hourly hypnograms
    # ══════════════════════════════════════════════════════════════════════
    print(f'\n[2/2] Plotting {total_hours} hourly hypnograms...')
    rec_start = cfg['rec_start']

    for hour in range(total_hours):
        t0 = hour * 3600
        t1 = t0 + 3600

        mask_t = (t      >= t0) & (t      < t1)
        mask_c = (t_clus >= t0) & (t_clus < t1)
        t_seg  = t[mask_t];       st_seg  = states[mask_t]
        tc_seg = t_clus[mask_c];  bsw_seg = bsw[mask_c]
        thr_seg = thratio[mask_c]; mot_seg = motion[mask_c]
        if len(t_seg) == 0:
            continue

        hour_start = rec_start + timedelta(seconds=t0)
        hour_end   = rec_start + timedelta(seconds=t1)
        tick_pos   = [t0 + m * 600 for m in range(7)]
        tick_lbl   = [(rec_start + timedelta(seconds=p)).strftime('%H:%M') for p in tick_pos]
        date_s     = hour_start.strftime('%Y-%m-%d')
        time_lbl   = f"{hour_start.strftime('%H:%M')} – {hour_end.strftime('%H:%M')}"

        s0 = t0 * FS_OUT
        s1 = min(t1 * FS_OUT, len(lfp_data))
        chunk = signal.filtfilt(b_notch, a_notch, lfp_data[s0:s1]).astype(np.float32)
        f_ax, _, Sxx = spectrogram_lspopt(chunk, FS_OUT, nperseg=FS_OUT, noverlap=0, c_parameter=20.0)
        freq_mask  = (f_ax >= 0.5) & (f_ax <= 40)
        freqs_plot = f_ax[freq_mask]
        spec_db    = (10 * np.log10(Sxx[freq_mask, :] + 1e-10)).astype(np.float32)
        vmin = np.percentile(spec_db, 5)
        vmax = np.percentile(spec_db, 99)

        lfp_secs = np.arange(t0, t1)
        if mov_1hz is not None:
            mov_idx  = (lfp_secs - video_sync_offset).astype(int)
            valid    = (mov_idx >= 0) & (mov_idx < len(mov_1hz))
            mov_seg  = np.where(valid, mov_1hz[np.clip(mov_idx, 0, len(mov_1hz)-1)], 0.0)
            mov_tmin = lfp_secs / 60.0

        fig, axes = plt.subplots(6, 1, figsize=(15, 16), sharex=True,
                                 gridspec_kw={'height_ratios': [3, 1.5, 1.5, 1, 1, 2]})
        fig.suptitle(f'{cfg["session"]}  —  {date_s}  {time_lbl}  (hour {hour+1})',
                     fontsize=13, fontweight='bold', y=1.005)

        x_ext  = [t0 / 60.0, t1 / 60.0]
        t_min  = t_seg  / 60.0
        tc_min = tc_seg / 60.0

        axes[0].imshow(spec_db, aspect='auto', origin='lower', cmap='jet',
                       extent=[x_ext[0], x_ext[1], freqs_plot[0], freqs_plot[-1]],
                       vmin=vmin, vmax=vmax)
        axes[0].set_ylabel('Freq [Hz]', fontsize=11)
        axes[0].set_title(f'Ch {cfg["lfp_ch"]}  —  Multitaper Spectrogram', fontsize=11, loc='left')
        axes[0].set_ylim(0, 40)

        axes[1].plot(tc_min, bsw_seg, color='#4a90d9', linewidth=0.8)
        axes[1].axhline(sw_thr, color='red', linestyle='--', linewidth=1.2, label=f'SW thr={sw_thr:.2f}')
        axes[1].set_ylabel('SW Power', fontsize=9)
        axes[1].legend(loc='upper right', fontsize=8, framealpha=0.7)

        axes[2].plot(tc_min, thr_seg, color='#9b59b6', linewidth=0.8)
        axes[2].axhline(th_thr, color='red', linestyle='--', linewidth=1.2, label=f'TH thr={th_thr:.2f}')
        axes[2].set_ylabel('Theta ratio', fontsize=9)
        axes[2].legend(loc='upper right', fontsize=8, framealpha=0.7)

        axes[3].plot(tc_min, mot_seg, color='#27ae60', linewidth=0.8)
        axes[3].axhline(mo_thr, color='red', linestyle='--', linewidth=1.2, label=f'EMG thr={mo_thr:.2f}')
        axes[3].set_ylabel('EMG', fontsize=9)
        axes[3].legend(loc='upper right', fontsize=8, framealpha=0.7)

        if mov_1hz is not None:
            axes[4].fill_between(mov_tmin, mov_seg, alpha=0.6, color='steelblue')
            axes[4].axhline(mov_wake_thr, color='darkorange', linestyle='--', linewidth=1.2,
                            label=f'Wake thr={mov_wake_thr:.0f} px')
            axes[4].set_ylabel('Movement\n(px/frame)', fontsize=9)
            axes[4].set_title('Video Movement', fontsize=9, loc='left', pad=2)
            axes[4].legend(loc='upper right', fontsize=8, framealpha=0.7)
        else:
            axes[4].text(0.5, 0.5, 'No video available for this animal',
                         ha='center', va='center', transform=axes[4].transAxes,
                         fontsize=9, color='gray', style='italic')
            axes[4].set_yticks([])

        ax = axes[5]
        for i in range(len(t_seg) - 1):
            s = int(st_seg[i])
            if s in STATE_Y:
                ax.fill_between([t_min[i], t_min[i+1]], STATE_Y[s] - 0.45, STATE_Y[s] + 0.45,
                                color=STATE_COL[s], linewidth=0)
        ax.set_yticks([0, 1, 2])
        ax.set_yticklabels(['NREM', 'REM', 'WAKE'], fontsize=10)
        ax.set_ylim(-0.6, 2.6)
        ax.set_ylabel('State', fontsize=11)
        ax.set_title('Hypnogram', fontsize=11, loc='left')
        state_patches = [mpatches.Patch(color=STATE_COL[k], label=STATE_LBL[k]) for k in [1, 3, 5]]
        state_legend = ax.legend(handles=state_patches, loc='upper right', ncol=3, fontsize=9, framealpha=0.7)
        ax.add_artist(state_legend)
        ax.set_xlabel('Time', fontsize=11)

        for a in axes:
            a.set_xlim(x_ext[0], x_ext[1])
            a.set_xticks([p / 60.0 for p in tick_pos])
            a.set_xticklabels(tick_lbl)
            a.grid(axis='x', linestyle='--', alpha=0.25)

        plotted = {}
        for t_sec, name, color in taste_events:
            t_min_f = t_sec / 60.0
            if x_ext[0] <= t_min_f <= x_ext[1]:
                for a in axes:
                    a.axvline(x=t_min_f, color=color, linestyle=':', linewidth=1.5, alpha=0.85)
                plotted[name] = color

        # LiCl injection marker -- solid black line; legend entry (not inline
        # text) so it doesn't collide with the spectrogram's title.
        licl_in_view = licl_time_s is not None and x_ext[0] <= licl_time_s / 60.0 <= x_ext[1]
        if licl_in_view:
            licl_min = licl_time_s / 60.0
            for a in axes:
                a.axvline(x=licl_min, color='black', linestyle='-', linewidth=2.2, alpha=0.9, zorder=10)

        if plotted or licl_in_view:
            legend_handles = [mpatches.Patch(color=c, label=n) for n, c in plotted.items()]
            if licl_in_view:
                legend_handles.append(mpl_lines.Line2D([0], [0], color='black', linewidth=2.2,
                                                         label='LiCl injection'))
            axes[5].legend(handles=legend_handles, loc='upper left', ncol=len(legend_handles),
                           fontsize=9, framealpha=0.7, title='Taste / event')

        plt.subplots_adjust(hspace=0.45)
        out = os.path.join(out_dir, f'{animal}_buz_{hour+1:02d}.png')
        fig.savefig(out, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)
        print(f'  [{hour+1:02d}/{total_hours}]  {time_lbl}')

    print(f'\nDone. All files saved locally in:\n  {out_dir}')
    print('Copy to the NAS with, e.g.:')
    print(f'  cp {out_dir}/*.png "{cfg["out_dir"]}/"')


if __name__ == '__main__':
    main()
