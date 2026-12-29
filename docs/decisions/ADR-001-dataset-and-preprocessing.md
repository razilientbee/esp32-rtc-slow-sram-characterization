# ADR-001: Dataset and Preprocessing Specification

## 1. Decision Metadata

- **Decision ID:** ADR-001
- **Date proposed:** 2026-12-29
- **Date approved:** 2026-12-29
- **Category:** Experimental Design / Data Management / Methodology
- **Status:** Accepted
- **Related decisions:** None
- **Responsible researcher:** Researcher

## 2. Context and Problem

This study investigates the temporal reliability and inter-device characteristics of RTC SLOW SRAM responses obtained from ESP32-WROOM-32 development boards.

The analysis requires a consistently structured dataset in which observations from different boards can be compared at corresponding physical SRAM bit positions.

The initial characterization experiment consists of five boards, with 100 raw observations collected from each board. Each observation contains 256 bytes of RTC SLOW SRAM data, corresponding to 2,048 physical bit positions.

A fixed dataset definition is necessary to ensure that temporal and inter-device analyses use consistent inputs and that the results reported in the expected paper can be reproduced.

The experimental scope must also distinguish the current paper dataset from possible future extensions involving additional observations from the same five boards.

## 3. Technical Background

### 3.1 Experimental Hardware and SRAM Region

The experimental platform consists of five ESP32-WROOM-32 development boards.

The characterized memory region is RTC SLOW SRAM. The capture procedure collects 256 bytes beginning at the configured address `0x50000054`.

The ESP32-D0WD-V3, revision 3.1, was identified on the characterized hardware and recorded in the experimental documentation. This identification should be treated as the recorded hardware configuration and retained with the acquisition records.

The capture loader does not independently establish the hardware identity. That information must be supported by the hardware-identification records and acquisition documentation.

The capture loader validates the exported UART text representation. It does not independently verify the physical address or hardware configuration. Those properties depend on the acquisition firmware and its recorded experimental configuration.

### 3.2 Dataset Composition

The dataset defined for the current paper is:

| Property | Specification |
|---|---:|
| Number of boards | 5 |
| Observations per board | 100 |
| Total observations | 500 |
| Bytes per observation | 256 |
| Bits per observation | 2,048 |
| Total byte observations | 128,000 |
| Total bit samples across all captures | 1,024,000 |

The total bit-sample count is calculated as 500 captures multiplied by 2,048 bit positions per capture. It represents the number of observed binary values, not the number of distinct physical SRAM bit positions.

The five boards are identified as `board_01` through `board_05`.

Boards 2–5 were purchased from the same vendor in the same batch. Board 1 was purchased from the same vendor on a different day. The underlying manufacturer provenance across the purchases has not been independently established. No common-manufacturer claim is made.

### 3.3 Raw Capture Representation

Each raw capture is stored as a text file containing a marked capture section.

The expected markers are:

- `RTC_SLOW_CAPTURE_START`
- `RTC_SLOW_CAPTURE_END`

Within the marked section, each byte record follows this format:

`AAAA: XX`

where:

- `AAAA` is a four-digit hexadecimal relative byte offset.
- `XX` is a two-digit hexadecimal byte value.

For a 256-byte capture, the expected relative offsets are `0x0000` through `0x00FF`, each appearing exactly once.

The existing capture loader requires exactly one start marker and one end marker, verifies their order, rejects malformed records, duplicate offsets, and out-of-range offsets, and rejects missing offsets.

It returns the capture bytes in ascending offset order.

### 3.4 Binary Representation and Physical Bit Indexing

Each byte is converted into eight binary values using most-significant-bit-first ordering.

The conversion is equivalent to:

`numpy.unpackbits(byte_array, bitorder="big")`

For byte offset \(b\) and within-byte bit index \(k\), where \(k=0\) denotes the most-significant bit, the corresponding zero-based physical bit index \(j\) is:

\[
j = 8b + k
\]

where:

\[
0 \leq b < 256,\qquad 0 \leq k < 8
\]

Thus, each capture is represented by a vector of 2,048 binary values.

For each board, the 100 observations are represented by a binary matrix:

\[
X \in \{0,1\}^{100 \times 2048}
\]

Rows represent observations. Columns represent corresponding physical SRAM bit positions.

This common indexing convention is necessary for comparing the same relative physical SRAM bit positions across observations and boards. The index \(j\) identifies a bit's position within the captured 256-byte region; it is not an absolute physical SRAM address.

## 4. Alternatives Considered

### Alternative A: Use a Fixed 100-Observation Dataset for the Current Paper

Under this approach, the five-board dataset is defined as exactly 100 observations per board for the current paper.

Advantages:

- Establishes a fixed and reproducible experimental scope.
- Keeps the current analysis consistent with the completed collection.
- Makes the dataset size and sampling limitations explicit.
- Allows future extensions to be distinguished from the original experiment.

Limitations:

- Results are based on a limited number of observations per board.
- Additional observations cannot be incorporated into the current paper without explicitly revising the dataset definition and analysis.

### Alternative B: Treat the Dataset as Continuously Expandable

Under this approach, new observations could be added to the same dataset without maintaining a fixed version boundary.

Advantages:

- Allows continuous accumulation of experimental observations.
- Could support later analysis with larger temporal samples.

Limitations:

- The dataset used for a particular result could become ambiguous.
- Reproduction of the current paper's results would be more difficult.
- Adding observations could change stability and entropy estimates without making the change in experimental scope sufficiently visible.

### Alternative C: Use a Different Number of Observations per Board

A different observation count could be selected for each board or for the entire experiment.

Advantages:

- Could accommodate alternative sampling constraints.

Limitations:

- Unequal observation counts complicate direct comparison.
- Changing the current count would depart from the completed experiment.
- It would require a separate justification and potentially a revised experimental design.

## 5. Selected Approach

**Selected approach: Alternative A, with controlled future extensions.**

The current paper dataset contains exactly 100 observations from each of the five characterized boards.

The current dataset therefore consists of 500 captures, each containing 256 bytes and 2,048 physical bit positions.

Additional observations from the same five boards are permitted in future experimental extensions. However, they must not silently become part of the current paper dataset.

Any extension must:

1. Preserve the original 500-capture dataset.
2. Receive a distinct dataset version or clearly identified extension.
3. Record the additional collection dates and acquisition conditions.
4. Preserve the association between board identity and observation sequence.
5. Re-run relevant analyses using the explicitly identified dataset version.
6. Distinguish original-paper findings from extended-dataset findings.

Adding boards is outside the scope of the current five-board paper dataset and would require a separately documented scope revision.

## 6. Justification

A fixed 100-observation dataset per board is suitable for the current study because it matches the completed experimental collection and establishes consistent observation counts across the five boards.

The 256-byte capture size provides 2,048 corresponding physical bit positions for each observation. Maintaining the original byte-offset ordering and MSB-first conversion ensures that a given matrix column refers to the same relative physical SRAM bit position across observations and boards.

Strict capture validation prevents incomplete or malformed records from silently entering the analysis. Rejecting invalid captures is preferable to silently filling missing values or changing the physical position mapping.

Separating the current dataset from future extensions protects the reproducibility of the expected paper while allowing additional temporal observations to be collected later.

The existing shared implementation provides the starting point for these rules. Its capture loader, bit conversion, stability analysis, and Hamming analysis modules should be reused and tested rather than independently reimplemented without justification.

## 7. Assumptions and Limitations

1. The acquisition procedure consistently captures the intended RTC SLOW SRAM region on each board.
2. The exported byte offsets preserve the same relative physical position ordering across all boards.
3. The 100 captures associated with each board are valid observations under the documented acquisition procedure.
4. The capture loader validates the exported file format and byte completeness, but cannot independently prove the physical memory origin.
5. The 100-observation sample is finite and limits the precision of probability and entropy estimates.
6. The five-board sample is small and does not establish population-wide characteristics of ESP32-WROOM-32 devices.
7. Consistent bit-position indexing does not establish statistical independence between bit positions.
8. The dataset definition does not establish that the SRAM responses provide cryptographically sufficient entropy or secure device identity.
9. The procurement information does not establish common underlying manufacturer provenance for all five boards.
10. The current dataset is intended for the expected paper; future extensions must be separately identified and documented.

## 8. Expected Consequences

### 8.1 Data Organization

The repository maintains the five board datasets under:

- `puf_characterization/data/raw/board_01/`
- `puf_characterization/data/raw/board_02/`
- `puf_characterization/data/raw/board_03/`
- `puf_characterization/data/raw/board_04/`
- `puf_characterization/data/raw/board_05/`

The original raw files are retained without modifying their contents.

Raw capture files remain excluded from Git. Their local presence and structural validity are checked through dataset validation. Transfer integrity is additionally verified by comparing SHA-256 checksums calculated independently for each source and destination capture file.

### 8.2 Software Implementation

The existing capture loader and bit conversion modules are maintained as shared components in the characterization repository.

Dataset-level validation verifies the expected board directories, observation counts, capture completeness, and dataset identity.

The analysis pipeline preserves the defined physical bit indexing.

### 8.3 Analysis and Reporting

All analyses for the expected paper identify the fixed 500-capture dataset as their input.

Any future extension is separately versioned and reported.

## 9. References and Supporting Evidence

### 9.1 Existing Experimental Implementation

The following modules provide implementation evidence for the current capture and preprocessing conventions:

- `puf_characterization/scripts/common/capture_loader.py`
- `puf_characterization/scripts/common/bit_conversion.py`
- `puf_characterization/scripts/common/stability_analysis.py`
- `puf_characterization/scripts/common/hamming_analysis.py`

Repository:

`https://github.com/razilientbee/sram-puf-auth-project`

These are implementation references, not external standards or independent validation of the experimental assumptions.

External standards and peer-reviewed literature relevant to later statistical and entropy decisions will be documented in the corresponding ADRs. No external standard is claimed as the basis for this dataset definition.

## 10. Implementation and Validation

- **Implementation location:** `puf_characterization/`

### Required Tests

- Validate capture markers and ordering.
- Reject missing, duplicate, malformed, and out-of-range byte records.
- Verify exact 256-byte output length.
- Verify MSB-first conversion with known test vectors.
- Verify the binary matrix shape for 100 observations.
- Verify consistent board and observation identification.
- Verify that raw capture files are excluded from Git.
- Verify source and destination SHA-256 checksums for every transferred raw capture file.

### Validation Procedure

Run unit tests and dataset-level validation against the copied five-board dataset.

### Expected Acceptance Criteria

- Five board datasets are present.
- Each board contains exactly 100 current-paper captures.
- Every capture contains exactly 256 valid bytes.
- Each converted capture contains exactly 2,048 bits.
- Bit-position ordering is consistent across all captures.
- Each transferred raw capture has an identical SHA-256 checksum at the source and destination.
- No raw capture contents are modified during transfer.

### Validation Outcome

**Completed successfully.**

The following validation activities were completed:

1. **Capture loader:** 20/20 robustness checks passed.
2. **Shared analytical functions:** 32/32 robustness checks passed.
3. **Duplicate analysis and CSV exporters:** 16/16 robustness checks passed.
4. **Temporal entropy calculations:** 11/11 robustness checks passed.
5. **Inter-device entropy calculations:** 10/10 robustness checks passed.
6. **Cumulative robustness testing:** 89/89 checks passed.
7. **Board-level numerical outputs:** CSV and JSON consistency checks passed for all five boards.
8. **Board-level figures:** All 35 PNG figures passed visual inspection, and all 35 PDF files passed file-integrity checks.
9. **Temporal entropy:** Results for all five boards independently matched recomputations from the raw captures.
10. **Inter-device entropy:** Representative responses, per-position entropy, pairwise Hamming distances, and summary results independently matched recomputations from the raw captures.
11. **Dataset manifest:** All 500 source and destination capture files passed file-size and SHA-256 verification. All five boards contained observations 001–100, with 500 unique destination paths and zero reported errors.
12. **Source review:** Shared analytical modules, board-specific visualization scripts, temporal entropy implementation, and inter-device entropy implementation were reviewed. No confirmed analytical defect requiring a source change was identified.

These results establish consistency and integrity for the current repository artefacts. They do not establish population-wide PUF properties, cryptographic security, or compliance with a cryptographic entropy standard.

The temporal and inter-device entropy figures have not undergone the same independent visual inspection as the 35 board-level figures.

## 11. Approval

- **Decision:** Approved.
- **Researcher approval:** Approved.
- **Approval date:** 2026-12-29.
- **Comments:** The dataset and preprocessing specification has been reviewed and approved. The documented five-board, 100-observation-per-board dataset definition and associated preprocessing conventions are accepted for the current study.

## 12. Revision History

| Date | Revision | Description |
|---|---|---|
| 2026-12-29 | 0.1 | Initial proposed dataset and preprocessing specification. |
| 2026-12-29 | 0.2 | Recorded completed technical validation and independent dataset-integrity audits. |
| 2026-12-29 | 0.3 | Approved ADR-001 following researcher review. |