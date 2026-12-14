"""Regression check against the Schritt-2b ad-hoc-script numbers.

Auftrag Abschnitt 10, "Regressionsschwelle fuer Arbeitspaket 2": deviations
up to 1 percentage point are unremarkable and reported with the number;
above that, report and explain before Arbeitspaket 3, with an assessment
of whether the old script or the new code is the likely cause. A higher
number is expected to be benign (the real parser understands structure
instead of raw bytes and can therefore find more matches, never fewer);
a lower number is the actual warning sign.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

BASELINE_PRESORTED_PCT = 44.3
BASELINE_MATCH_PCT = 45.7
THRESHOLD_PP = 1.0


@dataclass
class RegressionMetric:
    label: str
    baseline_pct: float
    measured_pct: float
    numerator: int
    denominator: int

    @property
    def delta_pp(self) -> float:
        return self.measured_pct - self.baseline_pct

    @property
    def within_threshold(self) -> bool:
        return abs(self.delta_pp) <= THRESHOLD_PP


def compute_metrics(conn: sqlite3.Connection) -> list[RegressionMetric]:
    total_011 = conn.execute(
        "SELECT COUNT(*) FROM files WHERE collection = '011_patches'"
    ).fetchone()[0]
    presorted = conn.execute(
        "SELECT COUNT(*) FROM files WHERE collection = '011_patches' AND tree IS NOT NULL"
    ).fetchone()[0]
    not_presorted = total_011 - presorted

    presorted_metric = RegressionMetric(
        label="Vorsortiert (CategoriesArchive + Smith_Tony) an 011_patches",
        baseline_pct=BASELINE_PRESORTED_PCT,
        measured_pct=100 * presorted / total_011 if total_011 else 0.0,
        numerator=presorted,
        denominator=total_011,
    )

    matched = conn.execute(
        """SELECT COUNT(*) FROM files f
           WHERE f.collection = '011_patches' AND f.tree IS NULL
             AND f.normalized_hash IN (
                 SELECT normalized_hash FROM files
                 WHERE collection = '011_patches' AND tree IS NOT NULL
             )"""
    ).fetchone()[0]

    match_metric = RegressionMetric(
        label="Additionally transferable by hash (of the non-pre-sorted files)",
        baseline_pct=BASELINE_MATCH_PCT,
        measured_pct=100 * matched / not_presorted if not_presorted else 0.0,
        numerator=matched,
        denominator=not_presorted,
    )

    return [presorted_metric, match_metric]


def format_report(metrics: list[RegressionMetric]) -> str:
    lines = ["Regression against the Schritt-2b baseline (Auftrag Abschnitt 10):", ""]
    any_over_threshold = False
    for m in metrics:
        sign = "+" if m.delta_pp >= 0 else ""
        flag = "unauffaellig" if m.within_threshold else "*** ABWEICHUNG > 1pp - PRUEFEN ***"
        if not m.within_threshold:
            any_over_threshold = True
        lines.append(f"{m.label}:")
        lines.append(
            f"  gemessen {m.measured_pct:.1f}% ({m.numerator}/{m.denominator}) "
            f"vs. Basis {m.baseline_pct:.1f}% -> {sign}{m.delta_pp:.2f}pp [{flag}]"
        )
    lines.append("")
    if any_over_threshold:
        lines.append(
            "Mindestens eine Abweichung ueber 1 Prozentpunkt - laut Auftrag Abschnitt 10 "
            "vor Arbeitspaket 3 zu melden und zu erklaeren."
        )
    else:
        lines.append("Alle Abweichungen innerhalb der 1-Prozentpunkt-Schwelle.")
    return "\n".join(lines)
