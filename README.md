# Visual Snapshot Drift

Ask for screenshot review when UI files changed since a screenshot was last
committed. This read-only Git check is useful for README previews and static
documentation images. It does not render the app or compare pixels.

```sh
python visual_snapshot_drift.py docs/queue.png \
  --watch src/routes/queue --watch src/routes/+layout.svelte
```

Run against a checkout with full history. Pick narrow paths that control
the screens shown; unrelated changes outside those paths do not flag.
It compares the committed tree at the screenshot's last path change to HEAD.
A reverted change does not flag; staging or editing files locally does not
affect the result. Renaming/recommitting the screenshot is not proof its
content is current. A flagged check is a request to review, not proof that
the pixels changed.

Exit 0: clean; 1: watched files changed; 2: invalid input or unavailable Git
history. No dependencies beyond Git and Python.

```sh
python -B -m unittest -v
```


## Verified example

Against [Queuest revision 899f6fb](https://github.com/zenfinity/queuest/tree/899f6fb8cf9f1de5c0b3bce3cda0ec943916d3d3),
the queue screenshot `docs/screenshots/grid-view-light.png` was flagged for
net changes in `src/routes/+layout.svelte` after `394ed83`. The landing
screenshot `docs/screenshots/landing-hero.png` was flagged for net changes
in `src/routes/+page.svelte` after `5168cee`. Both image commits are
from September 15, 2026. This was a Git-history check, not a retake or an
image diff. See [Queuest #390](https://github.com/zenfinity/queuest/issues/390).
