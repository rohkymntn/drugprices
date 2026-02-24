# Drug Pricing Narrative Analysis

This project implements a quantitative NLP workflow to analyze U.S. drug-pricing policy discourse in congressional hearings, with a designed extension to media corpora.

## What is implemented

- CoCoHD ingestion scaffold (`gtfintechlab/CoCoHD_transcripts`) with gated-access support
- Schema inspection and metadata normalization for hearing-level joins
- Drug-pricing hearing filtering for event-window and full-period analyses
- Narrative codebook with:
  - innovation funding
  - patient harm
  - international comparison
  - public investment
  - middlemen/opacity
  - market freedom
- Stance and legitimacy cue tagging
- Baseline yearly trends and speaker-stratified outputs
- Validation sample creation and scoring utilities
- Phase 2 media-transfer model and metrics scaffold

Source: [CoCoHD dataset](https://huggingface.co/datasets/gtfintechlab/CoCoHD_transcripts)

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If the dataset is gated, set:

```bash
export HUGGINGFACE_HUB_TOKEN=your_token_here
```

## Run

Inspect schema and capture metadata fields:

```bash
python -m src.drug_pricing_narratives.cli inspect-schema --sample-size 100
```

Run baseline hearing analysis:

```bash
python -m src.drug_pricing_narratives.cli run-hearings-baseline --sample-size 0
```

Notes:
- `--sample-size 0` means full available corpus via streaming.
- If HF access fails, place local JSONL in `data/local/cocohd_transcripts.jsonl` and rerun.

Build a validation coding sample:

```bash
python -m src.drug_pricing_narratives.cli prepare-validation-sample --n-segments 400
```

Score coded validation file:

```bash
python -m src.drug_pricing_narratives.cli score-validation --gold-file data/validation/gold_labels.csv
```

Create phase-2 media template:

```bash
python -m src.drug_pricing_narratives.cli write-phase2-template
```

## Output files

- `outputs/schema_report.json`
- `outputs/hearing_subset.csv`
- `outputs/narrative_mentions.csv`
- `outputs/yearly_narrative_trends.csv`
- `outputs/speaker_narrative_trends.csv`
- `outputs/legitimacy_map.csv`
- `outputs/absence_map.csv`
- `outputs/validation_sample.csv`
- `outputs/validation_metrics.json`
- `outputs/phase2_media_model.json`

## Project layout

- `src/drug_pricing_narratives/data_access.py`: ingestion + schema handling
- `src/drug_pricing_narratives/events.py`: reform-cycle windows + event tagging
- `src/drug_pricing_narratives/codebook.py`: narrative and cue dictionaries
- `src/drug_pricing_narratives/metrics.py`: quantitative metrics and outputs
- `src/drug_pricing_narratives/validation.py`: coding sample + scoring
- `src/drug_pricing_narratives/phase2_media.py`: media extension data model
- `src/drug_pricing_narratives/pipeline.py`: orchestration
- `src/drug_pricing_narratives/cli.py`: command entrypoints
