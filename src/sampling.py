"""Inspection roles and Appendix B inventory. No missing coordinates inferred."""

import re
import subprocess
import pandas as pd
from scipy.stats import spearmanr
from .paired import ROOT, sites, TARGET

ROLES = {
    "CG_exceeding": ("Original exceedance", "#a44112", "o"),
    "CG_exceeding_backup": ("Exceeding backup", "#de9300", "D"),
    "backup_passed": ("Passing backup", "#087169", "s"),
    "replaced_excluded": ("Replaced original", "#566379", "^"),
    "POI": ("Point of interest", "#6257a4", "P"),
}
REPLACED = dict(
    zip(
        "CG_60 CG_70 CG_80 CG_82 CG_91 OP_16 OP_35 OP_39 Other_112".split(),
        "BU_CG_12 BU_CG_15 BU_CG_16 BU_CG_17 BU_CG_20 BU_OP_3 BU_OP_5 BU_OP_9 BU_WIC_34".split(),
    )
)


def inventory():
    text = subprocess.check_output(
        [
            "pdftotext",
            "-layout",
            "-f",
            "14",
            "-l",
            "16",
            str(ROOT / "data/BLM_BurningMan2023_Inspection.pdf"),
            "-",
        ],
        text=True,
    )
    rows = re.findall(
        r"(The Man|The Temple|USS|DPW|JOC|HEaT|[A-Za-z_]+-\d+)\s+(\d+\.\d+)", text
    )
    a = pd.DataFrame(
        [(k.replace(" ", "_").replace("-", "_"), float(v)) for k, v in rows],
        columns=["site_id", "appendix_b_ft2_per_acre"],
    ).set_index("site_id", verify_integrity=True)
    if len(a) != 126:
        raise ValueError("check PDF layout")
    a = a.join(sites()[["category", "lat", "lon", TARGET]], how="outer")
    a["official"] = a.appendix_b_ft2_per_acre.notna() & a.category.ne("POI")
    a["replacement_partner"] = a.index.map(
        {**REPLACED, **{v: k for k, v in REPLACED.items()}}
    )
    return a


def center(frame, groups):
    ranked = frame[[TARGET, "rgb_mae"]].rank()
    return ranked - ranked.groupby(groups).transform("mean")


def sensitivity(frame, support):
    rows = []
    for scheme, group in [
        ("four", frame.category.replace({"CG_exceeding_backup": "CG_exceeding"})),
        ("five", frame.category),
    ]:
        centered = center(frame, group)
        for name, count in group.value_counts().items():
            rows.append(
                dict(
                    support=support,
                    scheme=scheme,
                    group=(
                        "official_exceedances"
                        if scheme == "four" and name == "CG_exceeding"
                        else name
                    ),
                    group_n=count,
                    total_n=len(frame),
                    pooled_rho=frame[TARGET].corr(frame.rgb_mae, method="spearman"),
                    centered_rank_r=centered[TARGET].corr(centered.rgb_mae),
                )
            )
    return rows


def composition(frame):
    role = frame.category
    exceed = role.isin(["CG_exceeding", "CG_exceeding_backup"])
    masks = {
        "all": role.notna(),
        "official_overlap": exceed | role.eq("backup_passed"),
        "official_exceedances": exceed,
        **{name: role.eq(name) for name in ROLES},
    }
    for name, keep in masks.items():
        a = frame[keep]
        yield dict(
            group=name,
            n=len(a),
            official_n=masks["official_overlap"][keep].sum(),
            above_one=(a[TARGET] > 1).sum(),
            median_debris=a[TARGET].median(),
            median_rgb=a.rgb_mae.median(),
            rgb_n=a.rgb_mae.count(),
            rgb_rho=(
                spearmanr(a[TARGET], a.rgb_mae, nan_policy="omit").statistic
                if a.rgb_mae.count() >= 4
                else None
            ),
        )
