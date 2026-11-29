# D-70 custody review and operating notes

**Author:** Codex. **Status:** production transfer on hold for the Research Owner. D-66 closure and D-70 protected storage govern this operation.

The committed transcript of the first manifest lists 2,415 rows, 66,977 file entries and 22,158,578,001 logical bytes. It excludes the mixed S0 registration described in the T-18 progress record. That registration contains all 720 recordings and per-camera calibration, including the closed run lineage. Reconcile the entire original S0 registration and its consumers privately before accepting a final manifest. Confirm whether the combined reporting/test Colab output or its Drive staging still exists, and account for any historical test copies, aliases or backups under the Owner's control. The corrected CLI refuses the known local mixed paths when present and missing from the accepted manifest.

## Before an Owner run

- Reconcile mixed locations, approve manifest coverage and record the disposition of the validation members. A working replacement S0 or calibration source requires the approved development-only workflow and provenance. The historical registration command still depends on the now-protected tar. The names-only inventory and manifest generator each cover known paths and should not be used as proof of global completeness.
- Use a physical workspace with ordinary `data` and `out` directories and exclusive filesystem access. Pause development processes, older checkouts and synchronization during custody. Put the image in a private existing directory outside all worktrees and under protected custody. Use a custodian-controlled passphrase, keep it out of Keychain, and retain control of archive access independently of the development account. A detached image copied under the development user's accessible account is insufficient by itself for the D-70 access boundary.
- Allow at least twice the manifest's logical bytes plus 2 GiB on the archive host for the encrypted archive and temporary full encrypted restoration. The initial manifest therefore needs about 46.5 GB free by this check. The tool verifies file data and regular-file modes and modification times, directory structure and modes, and relative symlink targets. Internal hardlinks are stored as independent byte-identical copies. File ownership, ACLs, xattrs, directory times and hardlink topology require a separate preservation decision if they are part of the archival record.
- Review the corrected branch and reconciled manifest together. A manifest digest binds the rows to the receipt. It is a consistency check and relies on the review of the manifest itself.

## Transfer and recovery

From a private interactive macOS Terminal, the Owner can run the following after releasing the hold.

```bash
bash research/m1c/custody/custodian_transfer.sh /path/to/private-custody --workspace /path/to/physical-workspace
```

`PREPARE` starts the checks. Fresh runs require every approved path and exact counts and sizes. The archive is populated from a content inventory, scanned independently for unexpected, absent or changed objects, restored to a second tree inside the encrypted volume and compared. The writable image is detached, mounted read-only, verified and detached again. The command permits `MOVE` only after those steps. A typed `MOVE` removes individual verified objects, deepest first. It stops on mismatches. The final names-only receipt lives in the custodian's archive directory.

If copying or restoration is interrupted, an incomplete image has no usable completion receipt. Keep the source intact, verify detachment, and have the Owner retain the incomplete image under protection and prepare a fresh one. If interruption occurs after verification and during removal, rerun with the same path, archive and manifest. A complete image is verified read-only before the remaining original subset can be removed. Keep the workspace quiescent throughout. If detachment fails, resolve the reported mount and confirm that the image is detached before retrying. Preserve the verified image. Never use a fresh incomplete image to authorize cleanup.

The custodian can then use the repository Python environment to run the scoped names-only and disk-image check. Provide the successful removal receipt printed by the transfer so the checker can bind the manifest to the encrypted image UUID. Record the check output and separately document custody account/device isolation and historical external copies.

```bash
PYTHONPATH=src .venv/bin/python research/m1c/custody/verify_isolation.py \
  /path/to/physical-workspace /path/to/private-custody/RQ1_CLOSED_ARCHIVE.sparsebundle \
  /path/to/private-custody/d70-receipt-REPLACE.json
```

Codex ran this transfer logic with disposable fixtures, including a native AES-256 APFS sparsebundle, a full scratch restore, read-only remount, detachment, retaining originals and a subsequent authorized synthetic removal. The production manifest was parsed as tracked metadata. Actual sealed paths and the production custody operation were outside execution scope.
