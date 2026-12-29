"""Analyse temporal entropy and transitions in ESP32 RTC SLOW SRAM captures."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------
# Repository paths and configuration
# ---------------------------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = SCRIPT_DIR.parent
PROJECT_ROOT = SCRIPT_DIR.parents[2]

sys.path.insert(0, str(SCRIPTS_DIR))

from common.capture_loader import load_capture
from common.bit_conversion import convert_captures_to_bits


RAW_DATA_DIR = PROJECT_ROOT / "puf_characterization" / "data" / "raw"

OUTPUT_ROOT = (
    PROJECT_ROOT
    / "puf_characterization"
    / "data"
    / "analysis_results"
    / "temporal_entropy"
)

BOARD_PATTERNS = {
    "board_01": "rtc_slow_256B_100_*.txt",
    "board_02": "b2_rtc_slow_256B_100_*.txt",
    "board_03": "b3_rtc_slow_256B_100_*.txt",
    "board_04": "b4_rtc_slow_256B_100_*.txt",
    "board_05": "b5_rtc_slow_256B_100_*.txt",
}

DEFAULT_OBSERVATIONS = 100
DEFAULT_BYTE_COUNT = 256
BITS_PER_BYTE = 8


# ---------------------------------------------------------------------
# Capture loading
# ---------------------------------------------------------------------

def load_board_captures(
    board_id: str,
    expected_observations: int = DEFAULT_OBSERVATIONS,
    expected_byte_count: int = DEFAULT_BYTE_COUNT,
) -> tuple[list[Path], list[bytes]]:
    """Load and validate all raw captures belonging to one board."""

    if board_id not in BOARD_PATTERNS:
        raise ValueError(f"Unsupported board ID: {board_id}")

    board_dir = RAW_DATA_DIR / board_id
    pattern = BOARD_PATTERNS[board_id]

    if not board_dir.is_dir():
        raise FileNotFoundError(f"Board data directory not found: {board_dir}")

    files = sorted(board_dir.glob(pattern))

    if len(files) != expected_observations:
        raise ValueError(
            f"{board_id}: expected {expected_observations} captures, "
            f"found {len(files)} matching files"
        )

    captures = []

    for file_path in files:
        captures.append(
            load_capture(
                file_path,
                expected_byte_count=expected_byte_count,
            )
        )

    return files, captures


# ---------------------------------------------------------------------
# Entropy and temporal transition calculations
# ---------------------------------------------------------------------

def calculate_temporal_metrics(
    bit_matrix: np.ndarray,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
    np.ndarray,
]:
    """
    Calculate empirical entropy and temporal transition metrics.

    Rows represent observations.
    Columns represent physical bit positions.

    Returns:
        zeros_count:
            Number of zero observations per bit position.

        ones_count:
            Number of one observations per bit position.

        shannon_entropy:
            Empirical Shannon entropy per bit position.

        min_entropy:
            Empirical min-entropy per bit position.

        transition_counts:
            Number of transitions between consecutive observations.

        transition_rates:
            Transition count divided by the number of
            consecutive-observation comparisons.
    """

    if not isinstance(bit_matrix, np.ndarray):
        raise TypeError("bit_matrix must be a NumPy array")

    if bit_matrix.ndim != 2:
        raise ValueError("bit_matrix must be a two-dimensional array")

    if bit_matrix.shape[0] < 2:
        raise ValueError("At least two observations are required")

    if bit_matrix.shape[1] == 0:
        raise ValueError("At least one bit position is required")

    if not np.all(np.isin(bit_matrix, [0, 1])):
        raise ValueError("bit_matrix must contain only binary values")

    observations = bit_matrix.shape[0]

    ones_count = np.sum(bit_matrix, axis=0, dtype=np.int64)
    zeros_count = observations - ones_count

    p_zero = zeros_count / observations
    p_one = ones_count / observations

    shannon_entropy = np.zeros(
        bit_matrix.shape[1],
        dtype=np.float64,
    )

    zero_mask = p_zero > 0
    one_mask = p_one > 0

    shannon_entropy[zero_mask] -= (
        p_zero[zero_mask] * np.log2(p_zero[zero_mask])
    )

    shannon_entropy[one_mask] -= (
        p_one[one_mask] * np.log2(p_one[one_mask])
    )

    maximum_probability = np.maximum(p_zero, p_one)
    min_entropy = -np.log2(maximum_probability)

    transition_counts = np.sum(
        bit_matrix[1:, :] != bit_matrix[:-1, :],
        axis=0,
        dtype=np.int64,
    )

    transition_denominator = observations - 1
    transition_rates = transition_counts / transition_denominator

    return (
        zeros_count,
        ones_count,
        shannon_entropy,
        min_entropy,
        transition_counts,
        transition_rates,
    )
# ---------------------------------------------------------------------
# Statistical summary
# ---------------------------------------------------------------------

def calculate_board_summary(
    board_id: str,
    bit_matrix: np.ndarray,
    zeros_count: np.ndarray,
    ones_count: np.ndarray,
    shannon_entropy: np.ndarray,
    min_entropy: np.ndarray,
    transition_counts: np.ndarray,
    transition_rates: np.ndarray,
) -> dict:
    """Create a board-level summary of temporal entropy results."""

    bit_count = bit_matrix.shape[1]
    observations = bit_matrix.shape[0]

    zero_entropy_count = int(np.count_nonzero(shannon_entropy == 0))
    nonzero_entropy_count = bit_count - zero_entropy_count

    transition_position_count = int(
        np.count_nonzero(transition_counts > 0)
    )

    return {
        "board_id": board_id,
        "observations": int(observations),
        "physical_bit_positions": int(bit_count),
        "consecutive_transition_comparisons_per_bit": int(observations - 1),
        "total_zero_observations": int(np.sum(zeros_count)),
        "total_one_observations": int(np.sum(ones_count)),
        "shannon_entropy_bits": {
            "mean": float(np.mean(shannon_entropy)),
            "median": float(np.median(shannon_entropy)),
            "minimum": float(np.min(shannon_entropy)),
            "maximum": float(np.max(shannon_entropy)),
        },
        "min_entropy_bits": {
            "mean": float(np.mean(min_entropy)),
            "median": float(np.median(min_entropy)),
            "minimum": float(np.min(min_entropy)),
            "maximum": float(np.max(min_entropy)),
        },
        "zero_entropy_positions": zero_entropy_count,
        "zero_entropy_percentage": float(
            zero_entropy_count / bit_count * 100
        ),
        "nonzero_entropy_positions": nonzero_entropy_count,
        "nonzero_entropy_percentage": float(
            nonzero_entropy_count / bit_count * 100
        ),
        "temporal_transition_rate": {
            "mean": float(np.mean(transition_rates)),
            "median": float(np.median(transition_rates)),
            "minimum": float(np.min(transition_rates)),
            "maximum": float(np.max(transition_rates)),
        },
        "positions_with_at_least_one_transition": transition_position_count,
        "positions_with_at_least_one_transition_percentage": float(
            transition_position_count / bit_count * 100
        ),
        "total_transitions": int(np.sum(transition_counts)),
        "total_possible_transitions": int(bit_count * (observations - 1)),
    }


# ---------------------------------------------------------------------
# CSV exports
# ---------------------------------------------------------------------

def export_per_bit_entropy(
    output_path: Path,
    zeros_count: np.ndarray,
    ones_count: np.ndarray,
    shannon_entropy: np.ndarray,
    min_entropy: np.ndarray,
    observations: int,
) -> None:
    """Export entropy measurements for every physical bit position."""

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "physical_bit_index",
            "zero_count",
            "one_count",
            "zero_probability",
            "one_probability",
            "shannon_entropy_bits",
            "min_entropy_bits",
        ])

        for index in range(len(zeros_count)):
            writer.writerow([
                index,
                int(zeros_count[index]),
                int(ones_count[index]),
                float(zeros_count[index] / observations),
                float(ones_count[index] / observations),
                float(shannon_entropy[index]),
                float(min_entropy[index]),
            ])


def export_temporal_transitions(
    output_path: Path,
    transition_counts: np.ndarray,
    transition_rates: np.ndarray,
    observations: int,
) -> None:
    """Export consecutive-observation transition measurements."""

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        writer.writerow([
            "physical_bit_index",
            "transition_count",
            "transition_comparisons",
            "transition_rate",
        ])

        for index in range(len(transition_counts)):
            writer.writerow([
                index,
                int(transition_counts[index]),
                observations - 1,
                float(transition_rates[index]),
            ])


# ---------------------------------------------------------------------
# Figure generation
# ---------------------------------------------------------------------

def generate_figures(
    output_dir: Path,
    board_id: str,
    shannon_entropy: np.ndarray,
    min_entropy: np.ndarray,
    transition_rates: np.ndarray,
) -> None:
    """Generate three distributions for one board."""

    figure_dir = output_dir / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    figure_specs = [
        (
            shannon_entropy,
            "Empirical Shannon Entropy",
            "Entropy (bits)",
            "shannon_entropy_distribution",
            0,
            1,
        ),
        (
            min_entropy,
            "Empirical Min-Entropy",
            "Min-entropy (bits)",
            "min_entropy_distribution",
            0,
            1,
        ),
        (
            transition_rates,
            "Temporal Transition Rate",
            "Transition rate",
            "temporal_transition_distribution",
            0,
            1,
        ),
    ]

    for values, title, xlabel, filename, xmin, xmax in figure_specs:
        fig, ax = plt.subplots(figsize=(9, 5))

        ax.hist(
            values,
            bins=30,
            range=(xmin, xmax),
            edgecolor="black",
        )

        ax.set_title(f"{board_id.upper()} — {title}")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Number of physical bit positions")
        ax.set_xlim(xmin, xmax)
        ax.grid(axis="y", alpha=0.3)

        fig.tight_layout()

        fig.savefig(
            figure_dir / f"{filename}.png",
            dpi=300,
            bbox_inches="tight",
        )

        fig.savefig(
            figure_dir / f"{filename}.pdf",
            bbox_inches="tight",
        )

        plt.close(fig)


# ---------------------------------------------------------------------
# Board processing
# ---------------------------------------------------------------------

def analyse_board(
    board_id: str,
    expected_observations: int = DEFAULT_OBSERVATIONS,
    expected_byte_count: int = DEFAULT_BYTE_COUNT,
) -> dict:
    """Run the complete temporal entropy analysis for one board."""

    print(f"\n{'=' * 65}")
    print(f"TEMPORAL ENTROPY ANALYSIS: {board_id.upper()}")
    print(f"{'=' * 65}")

    files, captures = load_board_captures(
        board_id=board_id,
        expected_observations=expected_observations,
        expected_byte_count=expected_byte_count,
    )

    bit_matrix = convert_captures_to_bits(
        captures,
        expected_byte_count=expected_byte_count,
    )

    expected_bit_count = expected_byte_count * BITS_PER_BYTE

    if bit_matrix.shape != (expected_observations, expected_bit_count):
        raise ValueError(
            f"{board_id}: unexpected bit matrix shape {bit_matrix.shape}"
        )

    (
        zeros_count,
        ones_count,
        shannon_entropy,
        min_entropy,
        transition_counts,
        transition_rates,
    ) = calculate_temporal_metrics(bit_matrix)

    summary = calculate_board_summary(
        board_id,
        bit_matrix,
        zeros_count,
        ones_count,
        shannon_entropy,
        min_entropy,
        transition_counts,
        transition_rates,
    )

    output_dir = OUTPUT_ROOT / board_id
    output_dir.mkdir(parents=True, exist_ok=True)

    export_per_bit_entropy(
        output_dir / "per_bit_entropy.csv",
        zeros_count,
        ones_count,
        shannon_entropy,
        min_entropy,
        expected_observations,
    )

    export_temporal_transitions(
        output_dir / "temporal_transitions.csv",
        transition_counts,
        transition_rates,
        expected_observations,
    )

    summary["capture_files"] = [path.name for path in files]
    summary["bit_order"] = "MSB-first"
    summary["capture_byte_count"] = expected_byte_count

    with (output_dir / "entropy_summary.json").open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(summary, file, indent=4)

    generate_figures(
        output_dir,
        board_id,
        shannon_entropy,
        min_entropy,
        transition_rates,
    )

    print(f"Observations: {expected_observations}")
    print(f"Physical bit positions: {expected_bit_count}")
    print(
        "Mean Shannon entropy: "
        f"{summary['shannon_entropy_bits']['mean']:.6f} bits"
    )
    print(
        "Mean min-entropy: "
        f"{summary['min_entropy_bits']['mean']:.6f} bits"
    )
    print(
        "Mean temporal transition rate: "
        f"{summary['temporal_transition_rate']['mean']:.6f}"
    )
    print(
        "Positions with at least one transition: "
        f"{summary['positions_with_at_least_one_transition']}"
    )
    print(f"Output directory: {output_dir}")
    print("STATUS: COMPLETE")

    return summary


# ---------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyse temporal entropy of ESP32 RTC SLOW SRAM PUFs."
    )

    parser.add_argument(
        "--board",
        choices=["all", *BOARD_PATTERNS.keys()],
        default="all",
        help="Board to analyse. Default: all five boards.",
    )

    parser.add_argument(
        "--observations",
        type=int,
        default=DEFAULT_OBSERVATIONS,
        help="Expected number of captures per board.",
    )

    parser.add_argument(
        "--byte-count",
        type=int,
        default=DEFAULT_BYTE_COUNT,
        help="Expected bytes per capture.",
    )

    args = parser.parse_args()

    if args.observations < 2:
        parser.error("--observations must be at least 2")

    if args.byte_count <= 0:
        parser.error("--byte-count must be positive")

    selected_boards = (
        list(BOARD_PATTERNS)
        if args.board == "all"
        else [args.board]
    )

    summaries = []

    for board_id in selected_boards:
        summaries.append(
            analyse_board(
                board_id,
                expected_observations=args.observations,
                expected_byte_count=args.byte_count,
            )
        )

    print(f"\n{'=' * 65}")
    print("TEMPORAL ENTROPY ANALYSIS — EXECUTION SUMMARY")
    print(f"{'=' * 65}")
    print(f"Boards processed: {len(summaries)}")
    print(f"Observations per board: {args.observations}")
    print(f"Physical bits per observation: {args.byte_count * BITS_PER_BYTE}")
    print(f"Total captures processed: {len(summaries) * args.observations}")
    print(f"Results directory: {OUTPUT_ROOT}")
    print("OVERALL STATUS: COMPLETE")


if __name__ == "__main__":
    main()
