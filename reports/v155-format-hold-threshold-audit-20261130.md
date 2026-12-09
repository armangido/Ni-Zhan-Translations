# v155 format holds and threshold review — 30 November 2026

The batch 701 queue has 72 strict-format holds. All 72 fail the INI
validator. Fifty-eight already have exact-pair numeric approvals for the JSON
catalog; those approvals do not authorize INI staging and have not been
independently re-reviewed in full here. Four fail catalog token checks: two
angle-delimited labels and two map lists containing backslash separators.
The other ten pass the catalog check but fail INI validation: one has a
whitespace/full-width-number mismatch, one uses unescaped English quotes, six
format numeric values with thousands separators, and two use ASCII percent
signs in place of full-width percent signs. These remain strict holds.

While inspecting threshold wording, three existing translations were corrected:
the ranked K/D achievement requires **at least** 2000 kills, the mech win
achievement requires keeping HP **at or above** 15,000, and the closed-beta
prepayment award requires **at least** 5,000 NZ Points. The first two exact
numeric approvals were updated to match their corrected glossary values; the
third is already catalog-valid. The Heavenly Emperor achievement's “3 or
more” correctly reflects the inclusive Chinese 3次以上. These semantic
corrections do not alter the INI validator or clear any of the 72 holds.
