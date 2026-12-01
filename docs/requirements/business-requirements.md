# Business Requirements

## 1. Project Background

This project explores how a retail inventory and order processing system can be designed and operated on Azure.

In a retail environment, multiple customers and sales channels may access the same inventory at the same time. Without proper coordination, this can lead to incorrect stock levels, duplicate processing and overselling.

The goal is to build a working prototype that addresses these problems while exploring cloud architecture, infrastructure automation, security and scalability.

## 2. Business Problems

The project focuses on the following problems:

- Inconsistent stock information across sales channels.
- Overselling when multiple customers order the same product concurrently.
- Duplicate events affecting inventory or order records.
- Processing failures and delayed stock updates.
- Increased demand during busy periods.
- Limited visibility into system health and processing errors.
- Uncontrolled cloud infrastructure costs.

## 3. Business Requirements

| ID | Requirement | Description | Priority |
|---|---|---|---|
| BR-001 | Inventory Accuracy | Maintain accurate and consistent stock information. | Must Have |
| BR-002 | Overselling Prevention | Prevent orders from exceeding available stock. | Must Have |
| BR-003 | Order Processing | Process orders and inventory updates reliably. | Must Have |
| BR-004 | Business Continuity | Recover from temporary failures without compromising inventory integrity. | Must Have |
| BR-005 | Demand Scalability | Handle changes in order processing demand. | Should Have |
| BR-006 | Operational Visibility | Monitor system health, processing errors and inventory exceptions. | Should Have |
| BR-007 | Data Protection | Protect application data, credentials and resource access. | Must Have |
| BR-008 | Cost Efficiency | Monitor and control cloud infrastructure costs. | Must Have |

## 4. Project Scope

### In Scope

- Inventory management and stock updates.
- Order processing and stock reservation.
- Event-driven processing and duplicate event handling.
- Optimistic and pessimistic concurrency control.
- Azure infrastructure provisioning with Terraform.
- Container orchestration and workload scaling.
- CI/CD, identity and access management.
- Monitoring and failure simulations.
- AI-assisted, read-only inventory exception analysis.
- Architecture evaluation and cost analysis.

### Out of Scope

- Production deployment.
- Real customer and payment data.
- Payment processing.
- Shipping and logistics.
- Full e-commerce frontend.
- Integration with existing ERP systems.
- AI-driven changes to inventory or order records.

## 5. Success Criteria

By the end of the project, the prototype should demonstrate that:

- Concurrent orders do not result in overselling.
- Duplicate events do not cause duplicate stock updates.
- Temporary processing failures can be handled safely.
- Workloads can scale in response to increased demand.
- Application and infrastructure health can be monitored.
- Access to cloud resources is controlled.
- Infrastructure costs are measured and documented.

Detailed acceptance criteria will be defined in the functional and non-functional requirements.

## 6. Assumptions and Constraints

- This is an eight-week individual portfolio project.
- All business scenarios and data are synthetic.
- Business requirements are based on a simulated retail environment rather than an actual customer.
- Azure resource usage must remain within a defined project budget.
- Architecture decisions will be evaluated using the Microsoft Cloud Adoption Framework (CAF) and Azure Well-Architected Framework (WAF).
- Technical decisions may change based on testing, cost and implementation findings.