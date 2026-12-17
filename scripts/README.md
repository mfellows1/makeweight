# Scripts

These are the scripts that ran the models and built version 1.0. They are published so the method can be read and checked line by line. They are under the [MIT license](LICENSE).

**They will not run as they stand.** They read the passages and the models' rewrites, which contain other people's writing and are not distributed. To repeat the work, gather the collections named in [Sources](../docs/sources.md) and follow [Method](../docs/method.md).

## `runs/`

Each script sends passages to the models and saves what comes back. They run on an ordinary computer with Python and need no extra packages. Each reads its API keys from a file named `keys.txt` beside the script. Keep that file private and never share it.

The scripts whose results are counted in version 1.0 are `makeweight_time.py`, `makeweight_ownwords.py`, `makeweight_rewrites.py`, `makeweight_topup.py` and `makeweight_sonnet_rerun.py`. `makeweight_noise.py` is the repeat check. `makeweight_edit.py`, `makeweight_edit2.py` and `makeweight_editcheck.py` are the editing tests. `makeweight_scale.py` and `makeweight_restore.py` are earlier tests that are not counted; [Limits and compromises](../docs/limits.md) says what they showed.

## `build/`

These turn the saved rewrites into the published files, in this order:

1. `build_v1_counts.py` counts words in the originals and the rewrites.
2. `build_v1_lists.py` applies the rules for favored and heirloom words.
3. `build_v1_forms.py` works out which forms of each word to list.
4. `build_v1_file.py` applies the review decisions and writes the CSV and JSON.

`draw_topup.py` and `fetch_openstax.py` drew the passages added in December 2026.

The build scripts look for two folders, set by environment variables: `MAKEWEIGHT_WORK` (passages, rewrites and working files; default `work`) and `MAKEWEIGHT_RESULTS` (run results and output files; default `results`). In the copies published here, those two folder names replace the paths of the machine the work was done on. Nothing else differs from the scripts as run, and `build_v1_file.py` was re-run from this copy to confirm it writes the published files exactly.
