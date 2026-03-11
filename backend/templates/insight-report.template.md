# Pilot Insight Report (Template)

## Context

- Pilot org:
- Pilot repos:
- Time window:
- Operator:

## Success Contract Check

- One org connected: [ ]
- At least 3 repos indexed: [ ]
- At least 10 merged PRs processed: [ ]
- Duplicate cluster report validated: [ ]
- Playback deck prepared: [ ]

## Quantitative Summary

- Baseline report: `{{ baseline_report_path }}`
- Golden report: `{{ golden_report_path }}`
- Failure rate: {{ failure_rate_percent }}%
- Average latency: {{ avg_latency_ms }} ms
- Duplicate cluster count: {{ duplicate_cluster_count }}
- Cross-repo cluster percent: {{ cross_repo_cluster_percent }}%
- Gate passed: {{ gate_passed }}

## Top Duplicate Findings

1.

- Cluster hash:
- Repos:
- Why it matters:
- Validation notes (direct code inspection):

2.

- Cluster hash:
- Repos:
- Why it matters:
- Validation notes (direct code inspection):

## Capability Summary Findings

- Capability item validated across repos:
- Evidence paths:
- Recommended standardization action:

## Risks and Gaps

- Risk 1:
- Risk 2:
- Gap 1:
- Gap 2:

## Recommendations

- Immediate (this week):
- Near-term (next 4 weeks):
- Deferred:
