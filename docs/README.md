# ESP32 RTC SLOW SRAM PUF Characterization

## 1. Purpose

This repository contains the experimental dataset metadata, analysis implementations, generated results, and research documentation for the characterization of RTC SLOW SRAM responses obtained from five ESP32-WROOM-32 development boards.

The study investigates the temporal and inter-device characteristics of the captured SRAM responses through the following analyses:

- Within-device temporal stability and response variation.
- Empirical per-bit temporal Shannon entropy and min-entropy.
- Inter-device response variation using representative board responses.
- Pairwise Hamming distance between board-level representative responses.
- Spatial distribution of stable and variable SRAM bit positions.

The repository is maintained as a research artefact to support experimental traceability, reproducibility, and transparent interpretation of the results.

## 2. Repository Structure

The repository is organized into the following components:

- `puf_characterization/data/raw/`: Original RTC SLOW SRAM captures organized into five board-specific directories. These files are retained locally and excluded from Git.
- `puf_characterization/data/metadata/`: Dataset manifest containing capture identification, file paths, sizes, checksums, and transfer-verification information.
- `puf_characterization/data/analysis_results/`: Generated analytical outputs, including CSV files, JSON summaries, and figures.
- `puf_characterization/scripts/common/`: Shared modules for capture loading, bit conversion, stability analysis, Hamming distance analysis, spatial analysis, duplicate analysis, and CSV export.
- `puf_characterization/scripts/entropy_analysis/`: Implementation of within-device temporal entropy analysis.
- `puf_characterization/scripts/inter_device_analysis/`: Implementation of inter-device entropy and pairwise Hamming distance analysis.
- `puf_characterization/scripts/visualize_board1.py` through `visualize_board5.py`: Board-specific characterization and visualization scripts.
- `docs/decisions/`: Research decision records, decision register, and decision template.
- `pyproject.toml`: Python project configuration and dependency specification.
- `.gitignore`: Repository exclusion rules.

## 3. Experimental Dataset

The current characterization dataset consists of five ESP32-WROOM-32 development boards, with 100 raw observations collected from each board.

| Property | Specification |
|---|---:|
| Number of boards | 5 |
| Observations per board | 100 |
| Total observations | 500 |
| Bytes per observation | 256 |
| Bit positions per observation | 2,048 |
| Total byte observations | 128,000 |
| Total binary samples | 1,024,000 |

The characterized memory region is RTC SLOW SRAM, beginning at the configured address `0x50000054`.

Each observation contains 256 bytes, corresponding to 2,048 binary bit positions. Byte-to-bit conversion follows most-significant-bit-first ordering. The resulting bit indices are zero-based relative positions within the captured region and do not represent absolute physical SRAM addresses.

The current dataset is fixed at 100 observations per board. Any future observations or additional boards must be documented as a separate dataset version or extension rather than silently incorporated into the current dataset.

## 4. Analysis Components

### 4.1 Shared Analytical Modules

The shared modules in `puf_characterization/scripts/common/` provide reusable functionality for:

- Loading and validating raw capture files.
- Converting captured bytes into binary representations.
- Computing bit-level and byte-level stability.
- Computing pairwise intra-device Hamming distances.
- Examining spatial distributions across the captured SRAM region.
- Identifying duplicate capture files.
- Exporting analytical results into CSV files.

These modules maintain consistent capture parsing, byte ordering, and analytical procedures across the five boards.

### 4.2 Board-Level Characterization

The five board-specific visualization scripts perform characterization independently for each board.

The generated outputs include:

- Bit stability distributions.
- Byte stability distributions.
- Pairwise intra-device Hamming distance distributions.
- Spatial distributions of stable and variable bit positions.
- Numerical summary statistics.
- JSON metadata describing the characterization results.

The corresponding CSV files preserve the underlying numerical results used for reporting and further analysis.

### 4.3 Temporal Entropy Analysis

The temporal entropy implementation is maintained in:

`puf_characterization/scripts/entropy_analysis/temporal_entropy.py`

It evaluates the temporal variation of individual SRAM bit positions across the 100 observations collected from each board.

The analysis computes:

- Per-bit Shannon entropy.
- Per-bit min-entropy.
- Transition counts between consecutive observations.
- Per-bit transition rates.
- Board-level entropy and transition summaries.

These metrics represent empirical marginal statistics calculated from the collected observations. They are not conditional entropy estimates and do not independently establish cryptographic unpredictability.

### 4.4 Inter-Device Entropy Analysis

The inter-device entropy implementation is maintained in:

`puf_characterization/scripts/inter_device_analysis/inter_device_entropy.py`

It constructs representative responses using the majority value at each physical bit position for each board. Positions with equal numbers of zeros and ones are treated as ties.

The analysis computes:

- Representative response vectors for the five boards.
- Per-position inter-device Shannon entropy.
- Per-position inter-device min-entropy.
- Pairwise inter-device Hamming distances.
- Pairwise normalized Hamming distances.
- Temporal stability classifications and summary statistics.

Inter-device entropy is calculated using five board-level representative responses. It is therefore an empirical estimate based on the current five-board sample, not a population-level entropy estimate.

Pairwise inter-device Hamming distances compare representative majority responses rather than all possible combinations of raw observations between boards.

## 5. Dataset Integrity and Reproducibility

The dataset manifest is maintained at:

`puf_characterization/data/metadata/dataset_manifest.csv`

It records the following information for each capture:

- Dataset version.
- Board identifier.
- Observation identifier.
- Capture filename.
- Source and destination paths.
- Source and destination file sizes.
- Source and destination SHA-256 checksums.
- Checksum comparison status.
- Transfer-verification status and timestamp.

The raw capture files are excluded from Git through the repository's `.gitignore` configuration. Their structural validity and transfer integrity are verified using the capture loader and dataset manifest.

The analysis implementation uses shared modules to maintain consistent capture parsing and bit-position ordering across all five boards.

Python dependencies and project configuration are specified in `pyproject.toml`.

Reproducing the current analytical results requires:

1. The original 500 raw capture files.
2. The corresponding dataset manifest.
3. The repository source code.
4. The required Python dependencies.
5. The documented dataset and preprocessing conventions.
6. Consistent observation ordering and MSB-first bit conversion.

Generated analytical results should be regenerated when the underlying dataset, implementation, or analytical procedure changes.

## 6. Validation Status

The repository underwent source-code review, robustness testing, numerical consistency checks, independent recomputation, and figure inspection.

The completed validation activities include:

- **Capture loader:** 20/20 robustness checks passed.
- **Shared analytical functions:** 32/32 robustness checks passed.
- **Duplicate analysis and CSV exporters:** 16/16 robustness checks passed.
- **Temporal entropy calculations:** 11/11 robustness checks passed.
- **Inter-device entropy calculations:** 10/10 robustness checks passed.
- **Cumulative robustness testing:** 89/89 checks passed.
- **Board-level numerical outputs:** CSV and JSON consistency checks passed for all five boards.
- **Board-level figures:** All 35 PNG figures passed visual inspection, and all 35 PDF files passed file-integrity checks.
- **Temporal entropy:** All five boards' per-bit entropy and transition results independently matched recomputations from the raw captures.
- **Inter-device entropy:** Representative responses, per-position entropy, pairwise Hamming distances, and summary results independently matched recomputations from the raw captures.
- **Dataset manifest:** All 500 records passed source/destination file-size and SHA-256 verification, with complete observation sequences and zero reported errors.

The temporal and inter-device entropy figures have not undergone the same independent visual inspection as the 35 board-level figures.

These validation results establish consistency and integrity for the current repository artefacts. They do not establish cryptographic security, population-wide device characteristics, or compliance with a cryptographic entropy standard.

## 7. Research Documentation and Decisions

Research decisions are maintained as individual Architecture Decision Records (ADRs) using the template in:

`docs/decisions/decision_template.md`

The decision register is maintained in:

`docs/decisions/decision_log.md`

Each decision must have a unique identifier and a clearly defined status. Proposed decisions must remain distinguishable from accepted decisions.

The current dataset and preprocessing specification is documented in:

`docs/decisions/ADR-001-dataset-and-preprocessing.md`

ADR-001 has been technically validated and formally approved by the researcher on 29 December 2026. It establishes the accepted dataset and preprocessing specification for the current study.

## 8. Scientific Scope and Limitations

The current study is based on five development boards and 100 observations per board. This sample does not establish population-wide characteristics of ESP32-WROOM-32 devices.

Temporal entropy describes empirical variation across the collected observations. Greater temporal variation is not necessarily desirable for stable PUF identity generation.

Inter-device entropy is estimated using five representative board responses. It should not be interpreted as a population-level or cryptographic entropy estimate.

The capture loader validates the exported text representation, byte records, and relative offsets. It cannot independently establish the physical origin of the captured memory contents. The physical memory region and configured address depend on the acquisition firmware and its experimental documentation.

Boards 2–5 were purchased from the same vendor in the same batch. Board 1 was purchased from the same vendor on a different day. The underlying manufacturer provenance across these purchases has not been independently established.

The study does not claim NIST SP 800-90B compliance or cryptographic sufficiency of the characterized SRAM responses.

## 9. Version Control

Raw experimental captures, virtual environments, Python caches, build artefacts, and local environment files are excluded from Git.

Analysis scripts, documentation, dataset metadata, and generated analytical results are intended to be maintained under version control to preserve research traceability.

Commit messages should clearly identify the relevant methodological, analytical, documentation, or experimental changes.