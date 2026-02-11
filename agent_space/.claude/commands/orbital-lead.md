# Orbital Lead Newsletter Command

Automated aerospace newsletter pipeline for The Orbital Lead.

## Usage

```
/orbital-lead [phase]
```

## Phases

### scout
**Schedule**: Thursday

Scrapes ArXiv and space news for high-signal GNC/Frontier tech articles.

**Actions**:
1. Search ArXiv for recent GNC, spacecraft dynamics, and propulsion papers
2. Aggregate space industry news from major outlets
3. Filter for technical depth and relevance
4. Create scout report with prioritized sources

### write
**Schedule**: Friday

Generates technical newsletter drafts using GNC knowledge-bases.

**Actions**:
1. Load scout report from previous phase
2. Synthesize key insights into newsletter sections
3. Apply aerospace technical writing style
4. Generate draft with proper citations

### growth
**Schedule**: Saturday

Creates social media threads and LinkedIn posts for promotion.

**Actions**:
1. Extract key quotes and insights from newsletter
2. Generate Twitter/X thread with hooks
3. Create LinkedIn post with professional framing
4. Prepare visual assets specifications

### full-cycle
Executes the entire end-to-end production pipeline.

**Actions**:
1. Run scout phase
2. Run write phase
3. Run growth phase
4. Generate final report with all artifacts

## Output

All artifacts are saved to `docs/orbital-lead/[date]/`.
