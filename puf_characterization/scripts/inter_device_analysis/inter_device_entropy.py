"""Analyse inter-device entropy and Hamming distances across five ESP32 boards."""

from __future__ import annotations

import csv
import json
from itertools import combinations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------
# Repository paths and configuration
# ---------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]

INPUT_ROOT = (
    PROJECT_ROOT
    / "puf_characterization"
    / "data"
    / "analysis_results"
    / "temporal_entropy"
)

OUTPUT_ROOT = (
    PROJECT_ROOT
    / "puf_characterization"
    / "data"
    / "analysis_results"
    / "inter_device_entropy"
)

BOARD_IDS = [f"board_{number:02d}" for number in range(1, 6)]

EXPECTED_BIT_COUNT = 2048
EXPECTED_OBSERVATIONS = 100

TOLERANCE = 1e-12


# ---------------------------------------------------------------------
# Input loading and validation
# ---------------------------------------------------------------------

def load_board_entropy_data(board_id: str) -> list[dict]:
    """Load and validate per-bit temporal entropy data for one board."""

    input_path = INPUT_ROOT / board_id / "per_bit_entropy.csv"

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Temporal entropy CSV not found: {input_path}"
        )

    with input_path.open(
        "r",
        newline="",
        encoding="utf-8",
    ) as file:
        rows = list(csv.DictReader(file))

    if len(rows) != EXPECTED_BIT_COUNT:
        raise ValueError(
            f"{board_id}: expected {EXPECTED_BIT_COUNT} bit records, "
            f"found {len(rows)}"
        )

    required_columns = {
        "physical_bit_index",
        "zero_count",
        "one_count",
        "zero_probability",
        "one_probability",
        "shannon_entropy_bits",
        "min_entropy_bits",
    }

    if not required_columns.issubset(rows[0].keys()):
        raise ValueError(
            f"{board_id}: missing required CSV columns"
        )

    for index, row in enumerate(rows):
        if int(row["physical_bit_index"]) != index:
            raise ValueError(
                f"{board_id}: incorrect physical bit index at row {index}"
            )

        zero_count = int(row["zero_count"])
        one_count = int(row["one_count"])

        if zero_count + one_count != EXPECTED_OBSERVATIONS:
            raise ValueError(
                f"{board_id}, bit {index}: observation count mismatch"
            )

    return rows


def load_all_boards() -> dict[str, list[dict]]:
    """Load all five board datasets."""

    board_data = {}

    for board_id in BOARD_IDS:
        print(f"Loading {board_id.upper()}...")
        board_data[board_id] = load_board_entropy_data(board_id)

    return board_data


# ---------------------------------------------------------------------
# Representative response vector generation
# ---------------------------------------------------------------------

def generate_representative_responses(
    board_data: dict[str, list[dict]],
) -> tuple[dict[str, list[int | None]], dict[str, list[bool]]]:
    """
    Generate majority-response vectors.

    Response values:
        0   : zero count exceeds one count.
        1   : one count exceeds zero count.
        None: exact 50:50 tie.
    """

    responses = {}
    tie_indicators = {}

    for board_id in BOARD_IDS:
        board_responses = []
        board_ties = []

        for row in board_data[board_id]:
            zeros = int(row["zero_count"])
            ones = int(row["one_count"])

            if zeros > ones:
                board_responses.append(0)
                board_ties.append(False)

            elif ones > zeros:
                board_responses.append(1)
                board_ties.append(False)

            else:
                board_responses.append(None)
                board_ties.append(True)

        responses[board_id] = board_responses
        tie_indicators[board_id] = board_ties

    return responses, tie_indicators


# ---------------------------------------------------------------------
# Representative response CSV export
# ---------------------------------------------------------------------

def export_representative_responses(
    output_path: Path,
    responses: dict[str, list[int | None]],
    tie_indicators: dict[str, list[bool]],
) -> None:
    """Export representative responses and tie indicators."""

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.writer(file)

        header = ["physical_bit_index"]

        for board_id in BOARD_IDS:
            header.extend([
                f"{board_id}_response",
                f"{board_id}_tie",
            ])

        writer.writerow(header)

        for index in range(EXPECTED_BIT_COUNT):
            record = [index]

            for board_id in BOARD_IDS:
                response = responses[board_id][index]

                record.extend([
                    "NA" if response is None else response,
                    int(tie_indicators[board_id][index]),
                ])

            writer.writerow(record)


# ---------------------------------------------------------------------
# Per-position inter-device entropy
# ---------------------------------------------------------------------

def calculate_inter_device_entropy(
    responses: dict[str, list[int | None]],
) -> list[dict]:
    """
    Calculate inter-device entropy at every physical bit position.

    Tied board responses are excluded.

    Entropy is reported only when at least two valid device
    responses are available.
    """

    results = []

    for index in range(EXPECTED_BIT_COUNT):
        valid_responses = [
            responses[board_id][index]
            for board_id in BOARD_IDS
            if responses[board_id][index] is not None
        ]

        n_devices = len(valid_responses)

        zero_count = valid_responses.count(0)
        one_count = valid_responses.count(1)

        if n_devices >= 2:
            p_zero = zero_count / n_devices
            p_one = one_count / n_devices

            shannon_entropy = 0.0

            if p_zero > 0:
                shannon_entropy -= p_zero * np.log2(p_zero)

            if p_one > 0:
                shannon_entropy -= p_one * np.log2(p_one)

            min_entropy = -np.log2(
                max(p_zero, p_one)
            )

            agreement_count = max(zero_count, one_count)
            disagreement_count = min(zero_count, one_count)

        else:
            p_zero = None
            p_one = None
            shannon_entropy = None
            min_entropy = None
            agreement_count = None
            disagreement_count = None

        results.append({
            "physical_bit_index": index,
            "n_devices": n_devices,
            "zero_count": zero_count,
            "one_count": one_count,
            "zero_probability": p_zero,
            "one_probability": p_one,
            "shannon_entropy_bits": shannon_entropy,
            "min_entropy_bits": min_entropy,
            "agreement_count": agreement_count,
            "disagreement_count": disagreement_count,
            "insufficient_devices": n_devices < 2,
        })

    return results


def export_inter_device_entropy(
    output_path: Path,
    results: list[dict],
) -> None:
    """Export per-position inter-device entropy results."""

    fieldnames = [
        "physical_bit_index",
        "n_devices",
        "zero_count",
        "one_count",
        "zero_probability",
        "one_probability",
        "shannon_entropy_bits",
        "min_entropy_bits",
        "agreement_count",
        "disagreement_count",
        "insufficient_devices",
    ]

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


# ---------------------------------------------------------------------
# Pairwise Hamming distance
# ---------------------------------------------------------------------

def calculate_pairwise_hamming(
    responses: dict[str, list[int | None]],
) -> list[dict]:
    """Calculate pairwise Hamming distances using valid positions."""

    results = []

    for board_a, board_b in combinations(BOARD_IDS, 2):
        valid_positions = 0
        hamming_distance = 0

        for index in range(EXPECTED_BIT_COUNT):
            response_a = responses[board_a][index]
            response_b = responses[board_b][index]

            if response_a is None or response_b is None:
                continue

            valid_positions += 1

            if response_a != response_b:
                hamming_distance += 1

        excluded_positions = EXPECTED_BIT_COUNT - valid_positions

        normalized_hd = (
            hamming_distance / valid_positions * 100
            if valid_positions > 0
            else None
        )

        results.append({
            "board_a": board_a,
            "board_b": board_b,
            "total_physical_positions": EXPECTED_BIT_COUNT,
            "valid_comparison_positions": valid_positions,
            "excluded_tie_positions": excluded_positions,
            "hamming_distance": hamming_distance,
            "normalized_hamming_distance_percent": normalized_hd,
        })

    return results


def export_pairwise_hamming(
    output_path: Path,
    results: list[dict],
) -> None:
    """Export pairwise Hamming distance results."""

    fieldnames = [
        "board_a",
        "board_b",
        "total_physical_positions",
        "valid_comparison_positions",
        "excluded_tie_positions",
        "hamming_distance",
        "normalized_hamming_distance_percent",
    ]

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


# ---------------------------------------------------------------------
# Temporal stability classification
# ---------------------------------------------------------------------

def classify_temporal_stability(
    board_data: dict[str, list[dict]],
) -> list[str]:
    """
    Classify physical positions using all five boards.

    stable_all:
        Every board has zero temporal Shannon entropy.

    variable_at_least_one:
        At least one board has nonzero temporal Shannon entropy.
    """

    classifications = []

    for index in range(EXPECTED_BIT_COUNT):
        all_stable = all(
            float(board_data[board_id][index]["shannon_entropy_bits"])
            <= TOLERANCE
            for board_id in BOARD_IDS
        )

        if all_stable:
            classifications.append("stable_all")
        else:
            classifications.append("variable_at_least_one")

    return classifications


# ---------------------------------------------------------------------
# Statistical summaries
# ---------------------------------------------------------------------

def calculate_distribution_summary(values: list[float]) -> dict:
    """Calculate descriptive statistics for a numeric distribution."""

    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "minimum": None,
            "maximum": None,
        }

    array = np.asarray(values, dtype=np.float64)

    return {
        "count": int(len(array)),
        "mean": float(np.mean(array)),
        "median": float(np.median(array)),
        "minimum": float(np.min(array)),
        "maximum": float(np.max(array)),
    }


def calculate_inter_device_summary(
    entropy_results: list[dict],
    pairwise_results: list[dict],
    classifications: list[str],
    tie_indicators: dict[str, list[bool]],
) -> dict:
    """Generate the overall experimental inter-device summary."""

    valid_entropy = [
        row for row in entropy_results
        if row["shannon_entropy_bits"] is not None
    ]

    shannon_values = [
        row["shannon_entropy_bits"]
        for row in valid_entropy
    ]

    min_entropy_values = [
        row["min_entropy_bits"]
        for row in valid_entropy
    ]

    stable_values = [
        row["shannon_entropy_bits"]
        for row in entropy_results
        if classifications[row["physical_bit_index"]] == "stable_all"
        and row["shannon_entropy_bits"] is not None
    ]

    variable_values = [
        row["shannon_entropy_bits"]
        for row in entropy_results
        if classifications[row["physical_bit_index"]]
        == "variable_at_least_one"
        and row["shannon_entropy_bits"] is not None
    ]

    pairwise_values = [
        row["normalized_hamming_distance_percent"]
        for row in pairwise_results
        if row["normalized_hamming_distance_percent"] is not None
    ]

    total_ties = {
        board_id: int(sum(tie_indicators[board_id]))
        for board_id in BOARD_IDS
    }

    valid_device_counts = {
        str(count): sum(
            row["n_devices"] == count
            for row in entropy_results
        )
        for count in range(2, 6)
    }

    return {
        "study_scope": (
            "Descriptive experimental analysis of five "
            "ESP32-WROOM-32 development boards."
        ),
        "board_ids": BOARD_IDS,
        "number_of_boards": len(BOARD_IDS),
        "observations_per_board": EXPECTED_OBSERVATIONS,
        "physical_bit_positions": EXPECTED_BIT_COUNT,
        "representative_response_method": (
            "Per-position majority response over 100 observations."
        ),
        "tie_handling": (
            "Exact 50:50 responses are marked as NA and excluded "
            "from majority-based comparisons."
        ),
        "total_tied_board_positions": int(sum(total_ties.values())),
        "tied_positions_by_board": total_ties,
        "valid_device_count_distribution": valid_device_counts,
        "per_position_inter_device_shannon_entropy_bits": (
            calculate_distribution_summary(shannon_values)
        ),
        "per_position_inter_device_min_entropy_bits": (
            calculate_distribution_summary(min_entropy_values)
        ),
        "temporal_stability_groups": {
            "stable_across_all_five_boards": {
                "physical_positions": classifications.count("stable_all"),
                "inter_device_shannon_entropy_bits": (
                    calculate_distribution_summary(stable_values)
                ),
            },
            "temporally_variable_in_at_least_one_board": {
                "physical_positions": classifications.count(
                    "variable_at_least_one"
                ),
                "inter_device_shannon_entropy_bits": (
                    calculate_distribution_summary(variable_values)
                ),
            },
        },
        "pairwise_normalized_hamming_distance_percent": (
            calculate_distribution_summary(pairwise_values)
        ),
        "pairwise_comparisons": len(pairwise_results),
        "interpretation_scope": (
            "Results describe only the five experimentally examined "
            "boards and do not support population-level inference."
        ),
    }


# ---------------------------------------------------------------------
# Figure generation
# ---------------------------------------------------------------------

def generate_figures(
    output_dir: Path,
    entropy_results: list[dict],
    pairwise_results: list[dict],
    classifications: list[str],
) -> None:
    """Generate descriptive inter-device analysis figures."""

    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    valid_entropy = [
        row for row in entropy_results
        if row["shannon_entropy_bits"] is not None
    ]

    entropy_values = [
        row["shannon_entropy_bits"]
        for row in valid_entropy
    ]

    # Figure 1: Inter-device Shannon entropy distribution.

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.hist(
        entropy_values,
        bins=21,
        range=(0, 1),
        edgecolor="black",
    )

    ax.set_title("Inter-Device Shannon Entropy Distribution")
    ax.set_xlabel("Shannon entropy (bits)")
    ax.set_ylabel("Number of physical bit positions")
    ax.set_xlim(0, 1)
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    fig.savefig(
        figure_dir / "inter_device_shannon_entropy.png",
        dpi=300,
        bbox_inches="tight",
    )

    fig.savefig(
        figure_dir / "inter_device_shannon_entropy.pdf",
        bbox_inches="tight",
    )

    plt.close(fig)

    # Figure 2: Pairwise normalized Hamming distances.

    pair_labels = [
        f"{row['board_a'][-2:]}-{row['board_b'][-2:]}"
        for row in pairwise_results
    ]

    pair_values = [
        row["normalized_hamming_distance_percent"]
        for row in pairwise_results
    ]

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.bar(pair_labels, pair_values)

    ax.set_title("Pairwise Normalized Hamming Distances")
    ax.set_xlabel("Board pair")
    ax.set_ylabel("Normalized Hamming distance (%)")
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    fig.savefig(
        figure_dir / "pairwise_normalized_hamming_distance.png",
        dpi=300,
        bbox_inches="tight",
    )

    fig.savefig(
        figure_dir / "pairwise_normalized_hamming_distance.pdf",
        bbox_inches="tight",
    )

    plt.close(fig)

    # Figure 3: Inter-device entropy grouped by temporal stability.

    stable_values = [
        row["shannon_entropy_bits"]
        for row in entropy_results
        if classifications[row["physical_bit_index"]] == "stable_all"
        and row["shannon_entropy_bits"] is not None
    ]

    variable_values = [
        row["shannon_entropy_bits"]
        for row in entropy_results
        if classifications[row["physical_bit_index"]]
        == "variable_at_least_one"
        and row["shannon_entropy_bits"] is not None
    ]

    fig, ax = plt.subplots(figsize=(9, 5))

    groups = []
    labels = []

    if stable_values:
        groups.append(stable_values)
        labels.append("Stable across all five")

    if variable_values:
        groups.append(variable_values)
        labels.append("Variable in at least one")

    if groups:
        ax.boxplot(groups, tick_labels=labels)

    ax.set_title(
        "Inter-Device Entropy by Temporal Stability Classification"
    )
    ax.set_ylabel("Shannon entropy (bits)")
    ax.set_ylim(0, 1)
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()

    fig.savefig(
        figure_dir / "entropy_by_temporal_stability.png",
        dpi=300,
        bbox_inches="tight",
    )

    fig.savefig(
        figure_dir / "entropy_by_temporal_stability.pdf",
        bbox_inches="tight",
    )

    plt.close(fig)


# ---------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------

def main() -> None:
    """Execute the complete inter-device experimental analysis."""

    print("=" * 65)
    print("ESP32 RTC SLOW SRAM — INTER-DEVICE ENTROPY ANALYSIS")
    print("=" * 65)

    board_data = load_all_boards()

    responses, tie_indicators = generate_representative_responses(
        board_data
    )

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    export_representative_responses(
        OUTPUT_ROOT / "representative_response_vectors.csv",
        responses,
        tie_indicators,
    )

    entropy_results = calculate_inter_device_entropy(responses)

    export_inter_device_entropy(
        OUTPUT_ROOT / "per_bit_inter_device_entropy.csv",
        entropy_results,
    )

    pairwise_results = calculate_pairwise_hamming(responses)

    export_pairwise_hamming(
        OUTPUT_ROOT / "pairwise_hamming_distances.csv",
        pairwise_results,
    )

    classifications = classify_temporal_stability(board_data)

    summary = calculate_inter_device_summary(
        entropy_results,
        pairwise_results,
        classifications,
        tie_indicators,
    )

    with (OUTPUT_ROOT / "inter_device_summary.json").open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=4)

    generate_figures(
        OUTPUT_ROOT,
        entropy_results,
        pairwise_results,
        classifications,
    )

    # -----------------------------------------------------------------
    # Terminal summary
    # -----------------------------------------------------------------

    valid_entropy = [
        row for row in entropy_results
        if row["shannon_entropy_bits"] is not None
    ]

    print("\n" + "=" * 65)
    print("INTER-DEVICE ANALYSIS RESULTS")
    print("=" * 65)

    print(f"Boards analysed: {len(BOARD_IDS)}")
    print(f"Observations per board: {EXPECTED_OBSERVATIONS}")
    print(f"Physical bit positions: {EXPECTED_BIT_COUNT}")
    print(f"Total tied board-position observations: "
          f"{summary['total_tied_board_positions']}")

    print(
        "Positions with sufficient device responses: "
        f"{len(valid_entropy)}"
    )

    print(
        "Mean inter-device Shannon entropy: "
        f"{summary['per_position_inter_device_shannon_entropy_bits']['mean']:.6f} bits"
    )

    print(
        "Mean inter-device min-entropy: "
        f"{summary['per_position_inter_device_min_entropy_bits']['mean']:.6f} bits"
    )

    print("\nPAIRWISE NORMALIZED HAMMING DISTANCES")

    for row in pairwise_results:
        print(
            f"{row['board_a']} vs {row['board_b']}: "
            f"HD={row['hamming_distance']}, "
            f"valid={row['valid_comparison_positions']}, "
            f"excluded={row['excluded_tie_positions']}, "
            f"NHD={row['normalized_hamming_distance_percent']:.4f}%"
        )

    print("\nTEMPORAL STABILITY CLASSIFICATION")

    for group, details in summary["temporal_stability_groups"].items():
        print(
            f"{group}: "
            f"{details['physical_positions']} positions"
        )

    print(f"\nOutput directory: {OUTPUT_ROOT}")
    print("STATUS: COMPLETE")


if __name__ == "__main__":
    main()
