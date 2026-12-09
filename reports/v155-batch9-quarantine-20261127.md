# v155 batch 9 pending recovery — 2026-11-27

The 144 exact-source mappings in `overrides/v155_ui_manual_batch9.pending.json` passed the manual review gate, including added checks for bare `SurveyName` and `Num` tokens. They are **not active** and have not been included in a verified private package.

An attempted private build initially reported a successful pack and 73 tests, but later verification found 62 of 188 staged TGame files had mismatched hashes. Of the 188 packed TGame files, 187 were all zero and the remaining file failed to decode; its manifest was also all zero. A modified test snapshot helper subsequently contained only zero bytes, so a fresh test run produced six module import errors. A forced flush returned ENOSPC even though `df` showed about 1.4 GiB available. The underlying cause is unknown.

The private batch-8 package remains the last verified output: 188 TGame and 4 Engine files matched their recorded hashes after the failure. The original 382 exported TGame inputs also matched their manifests. No game installation was changed.

Restore a clean workspace after resolving the underlying storage issue. Add and test preservation of bare `SurveyName` and `Num`, revalidate the pending exact pairs, rebuild the private stage, and verify all outputs after writeback before promoting the mappings.
