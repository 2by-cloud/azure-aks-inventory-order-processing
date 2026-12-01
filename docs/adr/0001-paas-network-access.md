# ADR 0001 — Network access to Azure services

**Status:** Accepted for development

## Context

The API and worker run on AKS. They use Azure SQL, Event Hubs, Blob Storage, and Key Vault. The development environment uses only synthetic data.

## Decision

Use public endpoints with restricted access. For each Azure service, allow connections from the AKS subnet or its fixed outbound IP, depending on what the service supports. Keep **Allow Azure services and resources to access this server** turned off in Azure SQL.

Give the API and worker separate Microsoft Entra identities. The API can send events and read data from SQL. The worker can read events, update inventory, and save checkpoints. Only workloads that need a secret can read it from Key Vault.

## Why we chose this

Public endpoints keep the development setup simpler. Private Link would give us private access, but it would also require private endpoints and DNS setup. With public endpoints, we need to check the network rules for each service.

## How we will test it

- Check that the API can send an order event and the worker can process it, update inventory, and save its checkpoint.
- Check that a connection from outside the allowed network is blocked, even with a valid test identity.
- Check that the API cannot read events or write worker checkpoints.

## When to review this decision

Review Private Link before using real customer data, if private access becomes required, or if a service cannot enforce the network rules we need.