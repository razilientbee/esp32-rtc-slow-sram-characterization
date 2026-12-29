# Research Decision Log

## 1. Purpose

This document maintains the register of methodological, experimental, analytical, and implementation decisions made during the RTC SLOW SRAM PUF characterization study.

Each significant research decision must have an individual Architecture Decision Record (ADR) based on `decision_template.md`.

The register provides an overview of the decisions, their current approval status, and links to their corresponding records.

## 2. Decision Status Definitions

- **Proposed:** Under consideration; not yet approved.
- **Accepted:** Reviewed and approved for implementation or use.
- **Rejected:** Considered but not selected.
- **Superseded:** Previously accepted but replaced by a later decision.
- **Deferred:** Deliberately postponed pending additional evidence or work.

## 3. Decision Register

| Decision ID | Title | Category | Status | Record |
|---|---|---|---|---|
| ADR-001 | Dataset and Preprocessing Specification | Experimental Design / Data Management / Methodology | Accepted | [ADR-001](ADR-001-dataset-and-preprocessing.md) |

## 4. Decision Recording Requirements

Every decision record must document:

- Research or technical context.
- Alternatives considered.
- Selected approach and its technical background.
- Justification for the selected approach.
- Reasoning behind rejected alternatives.
- Assumptions and limitations.
- Expected consequences for implementation and interpretation.
- Supporting standards and literature, where applicable.
- Implementation and validation requirements.
- Researcher approval status.

## 5. Register Maintenance

The decision register must be updated whenever a decision is created, approved, rejected, deferred, or superseded.

A proposed decision must not be represented as accepted until it has been explicitly reviewed and approved by the researcher.

When a decision is superseded, its original record must be retained. The register must identify its superseded status and provide a reference to the replacement decision where applicable.

All decision records must remain traceable to the relevant implementation, experimental procedures, and analytical outputs.

## 6. Current Decision Summary

### ADR-001: Dataset and Preprocessing Specification

- **Status:** Accepted
- **Approval date:** 29 December 2026
- **Category:** Experimental Design / Data Management / Methodology
- **Scope:** Defines the five-board experimental dataset, capture representation, preprocessing conventions, dataset integrity requirements, and controlled handling of future dataset extensions.
- **Record:** [ADR-001-dataset-and-preprocessing.md](ADR-001-dataset-and-preprocessing.md)

The decision establishes the current dataset as 100 observations per board across five ESP32-WROOM-32 development boards. It also defines the 256-byte capture representation, 2,048-bit position mapping, and MSB-first conversion convention.

Technical validation and dataset-integrity verification were completed before approval.

Future experimental extensions must be separately documented and must preserve the original dataset and its associated analytical results.