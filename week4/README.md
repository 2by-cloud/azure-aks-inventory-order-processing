# SQL reservation lab

This lab adds a separate SQL Server / Azure SQL experiment. It does not replace the Week 3 SQLite API or outbox. The database must be a dedicated, disposable database named `week4_lab`. All rows use unique run IDs.

## Run

For actual Azure SQL Database, follow the [passwordless Azure SQL runbook](azure-sql-runbook.md). It uses the existing Azure CLI session and does not require a connection-string password.

For the SQL Server container or other explicit connection-string mode:

Install Microsoft ODBC Driver 18 and then:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r week4/requirements.txt
# Set WEEK4_SQL_CONNECTION_STRING securely in your shell; do not commit it.
# Use Encrypt=yes;TrustServerCertificate=no when connecting to Azure SQL.
.venv/bin/python -m unittest -v week4.test_reservations
.venv/bin/python -m week4.benchmark --orders 100 --workers 100 --repeats 3
```

The connection string must select the dedicated database and provide credentials through the environment. The lab creates two tables under the `dbo` schema only if missing. It never drops tables or changes server/database settings. It leaves synthetic rows for inspection; use a disposable database (not a production database). Create the database before running the lab. For local SQL Server with a self-signed certificate, trusting that certificate is acceptable only in an isolated, loopback test container.

GitHub Actions runs the lab on a temporary x64 SQL Server Developer container. It uses a randomly generated, masked password, a loopback port and an ephemeral runner. This is a SQL Server engine test, not a deployed Azure SQL measurement.

See [Week 4](../docs/week-4.md) for experimental design and [ADR 0005](../docs/adr/0005-sql-concurrency.md) for the provisional decision.
