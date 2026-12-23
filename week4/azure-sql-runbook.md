# Azure SQL Database validation

Use the same lab on a dedicated, disposable Azure SQL Database, not a production database. The SQL Server container results in `docs/week-4-results.ndjson` are separate evidence and must not be relabeled as Azure SQL.

## Setup and cost guardrails

1. In Azure Portal, inspect the subscription, existing test resources and availability of the Azure SQL Database free tier. Use a dedicated test resource group and logical server. Select Microsoft Entra authentication (set an Entra administrator for this dedicated server). Prefer a region close to the test client.
2. Create a database named `week4_lab` using the free offer, General Purpose serverless. Select **Auto-pause the database until next month** when the free limit is reached, not paid overages. Review the estimate and stop if free tier/zero estimated database cost is not available. Do not create additional paid services. The free grant has monthly compute/storage limits; it is not an unlimited consumption allowance.
3. For temporary public-endpoint testing, allow only the test client's current IP, never the broad "Allow Azure services and resources to access this server" setting and never 0.0.0.0–255.255.255.255. Prefer an existing private path if available. Remove the temporary IP rule after testing. Do not change networking on shared servers.
4. Sign in with Azure CLI on the test client (`az login`), select the subscription/tenant for the dedicated database and make sure the identity can create and modify the two lab tables. Azure management RBAC alone does not grant SQL data-plane access. Use an appropriately authorized Entra identity; no database password, token, or secret is required in the repository.

## Run on a Mac with ODBC Driver 18 installed

From the repository root on the Week 4 branch:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r week4/requirements.txt
az login
az account show --query '{name:name,tenant:tenantId}' -o table
# Replace with the dedicated logical server's fully qualified hostname.
export WEEK4_AZURE_SQL_SERVER="REPLACE-ME.database.windows.net"
unset WEEK4_SQL_CONNECTION_STRING
.venv/bin/python -m unittest -v week4.test_reservations week4.test_azure_auth
```

If the serverless database was paused, allow it to resume and retry the connection once after confirming it is online. The lab rejects non-Azure SQL Database engines in Azure mode, requires the database name `week4_lab` and checks that read-committed snapshot isolation is enabled. It does not change isolation or provision resources.

Only after the tests pass, run the exact same workload for all three strategies:

```bash
set -o pipefail
.venv/bin/python -m week4.benchmark --orders 100 --workers 100 --repeats 3 | tee week4-azure-results.ndjson
```

The Python driver uses Azure CLI's short-lived Entra access token in memory and requires TLS certificate validation. It does not print or persist the token. Do not enable driver tracing or CLI debug logging for this experiment. Keep subscription IDs, server names and credentials out of the committed evidence.

## Validated run (23 December 2026)

The identical workload ran successfully using an ephemeral Azure Cloud Shell session with no storage account, an Entra-only Azure SQL Database in Sweden Central, and the Azure free offer (GP_S_Gen5_2, auto-pause on free limit exhaustion). A temporary single-client-IP firewall rule was removed after both tests and benchmark, and the remaining firewall rule count was verified as zero. Check free-limit configuration before and after each run; do not enable paid continuation. The report and raw data are in [Week 4](../docs/week-4.md). The measured results apply to this short lab only.

## Acceptance and evidence

- All 11 unit/integration tests pass without skips (including four Entra helper tests and four real engine tests).
- Benchmark metadata reports EngineEdition 5 and RCSI enabled. Save the configured service objective, region, compute range, client location/network path and test date separately without private identifiers.
- 27 successful benchmark rows, each marked `integrity=passed`; 2,700 synthetic orders total. No overselling. For last item: exactly one reservation per batch. For hot SKU: 40; distributed: 100. Compare retries, throughput and median trial P95 for each strategy on Azure SQL itself.
- If the tier cannot sustain 100 concurrent clients, preserve the error and record that limitation. A lower-concurrency run may be useful separately, but must apply the same workload to all strategies and must not be described as the 100-client baseline.
- Export the completed NDJSON and update the Week 4 report and ADR with actual measured values, not estimates. The test only measures reservations, not the full retail application.
- Remove any temporary IP rule; verify resource usage and free limit. Delete only the dedicated disposable resources when the owner authorizes cleanup. Do not delete shared resources.

## References

- [Azure SQL Database free tier](https://learn.microsoft.com/azure/azure-sql/database/free-tier)
- [Azure CLI token acquisition](https://learn.microsoft.com/cli/azure/account#az-account-get-access-token)
- [ODBC Microsoft Entra ID authentication](https://learn.microsoft.com/sql/connect/odbc/using-azure-active-directory)
