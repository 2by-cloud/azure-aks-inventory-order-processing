# Non-functional Requirements

## 1. Overview

This document defines the quality and operational requirements of the prototype.

The targets below are initial engineering goals, not production SLAs. They may change based on testing, infrastructure capacity and cost.

## 2. Requirements

| ID | Category | Requirement | Initial Target | Business Requirement |
|---|---|---|---|---|
| NFR-001 | Data Integrity | Prevent overselling and negative stock levels. | Zero violations during concurrency tests. | BR-001, BR-002 |
| NFR-002 | Reliability | Prevent duplicate business effects when events are replayed. | Zero duplicate stock updates or reservations. | BR-003, BR-004 |
| NFR-003 | Performance | Keep API response latency within an acceptable range. | P95 below 500 ms under the baseline test load. | BR-003 |
| NFR-004 | Throughput | Process inventory and order events at a sustainable rate. | Initial target of 50 events per second. | BR-005 |
| NFR-005 | Scalability | Scale processing workloads when demand increases. | Demonstrate scaling from 1 to 3 worker replicas. | BR-005 |
| NFR-006 | Recoverability | Resume processing after a simulated worker failure. | Recovery within 5 minutes. | BR-004 |
| NFR-007 | Data Protection | Preserve committed inventory and order records during worker restart tests. | Zero committed record loss. | BR-004 |
| NFR-008 | Security | Protect application credentials and resource access. | No hardcoded credentials; least-privilege access. | BR-007 |
| NFR-009 | Observability | Expose application and infrastructure health information. | Metrics, logs and alerts for key failure scenarios. | BR-006 |
| NFR-010 | Cost Efficiency | Monitor infrastructure expenditure. | Stay within the agreed project budget. | BR-008 |
| NFR-011 | Maintainability | Keep application and infrastructure changes reproducible. | Version-controlled code, infrastructure and deployment configuration. | BR-003, BR-008 |
| NFR-012 | Event Processing Latency | Measure the time from event submission to a recorded processing outcome. | P95 below 5 seconds under the baseline test load. | BR-003 |

## 3. Initial Test Conditions

The baseline test will use synthetic data and a controlled workload.

- 100 concurrent order attempts for stock consistency tests.
- 50 events per second for a 10-minute baseline load test.
- A worker restart during active event processing.
- Duplicate event replay.
- Increased event volume to trigger workload scaling.

API response latency and end-to-end event processing latency will be measured separately.

Infrastructure configuration, event distribution, database capacity and test results will be recorded to make the tests reproducible.

## 4. Security Requirements

- Use identity-based authentication where supported.
- Apply least-privilege access.
- Keep secrets out of source control.
- Encrypt data in transit and at rest.
- Restrict unnecessary network access.
- Keep AI-assisted inventory analysis read-only.

## 5. Recovery and Availability

Recovery testing will initially focus on application and worker failures.

The prototype should resume event processing without losing committed records or applying duplicate business operations.

The initial worker recovery target is 5 minutes. Database disaster recovery, regional outages and production availability guarantees are outside the current validation scope.

## 6. Architecture Trade-offs

Higher throughput, lower latency and stronger availability may require additional infrastructure capacity and increase costs.

Scaling application workers may also increase database contention. Concurrency control, event processing behaviour and database performance will therefore be evaluated together.

## 7. Validation

The requirements will be evaluated through application tests, load tests, failure simulations, monitoring and cost analysis.

Actual results and any differences from the initial targets will be documented during the implementation and final review stages.