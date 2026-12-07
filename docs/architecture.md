# YouTube MCP architecture and analysis models

This design accompanies the [SRS](software_requirements.md) and [full development plan](full_development_plan.md). The current implementation uses typed Python models and a SQLite state ledger; the ER model below describes logical entities and does not imply each is already a separate SQL table. See the implementation status and tests for the delivered subset.

## Components and trust boundaries

```mermaid
flowchart LR
    U[User] --> H[MCP host and conversational model]
    H --> M[MCP tool and resource adapter]
    M --> S[Application service]
    U --> A[Trusted approval CLI]
    A --> D[(SQLite proposal and operation ledger)]
    A --> W[Live playlist writer]
    S --> D
    S --> Q[Quota reservation and attempt accounting]
    S --> P[Provider contract]
    P --> F[Synthetic fixture provider]
    P --> L[Official YouTube adapter]
    L --> Y[YouTube Data API v3]
    L --> K[OS credential store]
    W --> Y
    W --> K
```

The approval CLI and its state are a separate human trust boundary. An MCP tool cannot approve its own proposal. A host with unrestricted shell or database access could defeat local approval controls; deployment must keep those capabilities outside the model's allowed operations. Live derived features remain gated pending the documented provider-policy decision.

## Playlist sequence

```mermaid
sequenceDiagram
    actor User
    participant Host as MCP client
    participant Service
    participant Quota
    participant Provider
    participant DB as SQLite ledger
    participant CLI as Trusted local CLI
    User->>Host: Topic and hard constraints
    Host->>Service: propose_playlist
    Service->>Service: Validate inputs
    Service->>Quota: Reserve bounded discovery cost
    alt Budget insufficient
        Quota-->>Service: Reject before provider I/O
        Service-->>Host: QUOTA_EXCEEDED
    else Budget available
        Service->>Provider: Fetch candidates
        Service->>Service: Apply constraints in provider relevance order for live search
        Service->>DB: Save proposal hash bound to destination channel and mode
        Service-->>Host: Exact preview and expiry
        Host-->>User: Display preview
        User->>CLI: Review and explicitly approve
        CLI->>DB: Record exact hash approval
        alt Live proposal
            CLI->>Service: Save reviewed proposal with terminal writer
            Service->>Quota: Reserve revalidation and writes
            Service->>Provider: Verify channel, metadata and write scope
            Service->>DB: Claim operation before mutation
            Service->>Provider: Create private playlist
            loop Approved videos in order
                Service->>Provider: Insert item
                Service->>DB: Persist known progress
            end
            Service->>Provider: Check saved contents and order
            Service-->>CLI: Complete or partial status and available URL
            Host->>Service: get_operation_status with proposal ID
        else Fixture proposal
            Host->>Service: create_playlist with proposal ID
            Service->>DB: Claim the approved operation and record fixture outcome
        end
        Service-->>Host: Recorded status and available link
        Host-->>User: Actual outcome
    end
```

A changed or expired proposal requires a fresh preview. An ambiguous remote result is recorded for reconciliation. The live MCP server uses the read credential. The trusted terminal uses a separate write credential for the same channel. Fixture writes change only synthetic state.

## Logical entity relationship model

```mermaid
erDiagram
    ACCOUNT_PROFILE ||--o{ PROPOSAL : owns
    ACCOUNT_PROFILE ||--o{ LIBRARY_SNAPSHOT : observes
    ACCOUNT_PROFILE ||--o{ METADATA_CACHE : scopes
    PROPOSAL ||--|{ PROPOSAL_ITEM : orders
    PROPOSAL ||--o| APPROVAL : receives
    PROPOSAL ||--o| OPERATION : executes
    OPERATION ||--o{ OPERATION_ITEM : records
    QUOTA_BUCKET ||--o{ QUOTA_RESERVATION : allocates
    OPERATION ||--o{ QUOTA_RESERVATION : budgets
    ACCOUNT_PROFILE {
        string id PK
        string token_reference
        string provider_mode
    }
    PROPOSAL {
        string id PK
        string account_id FK
        string content_hash
        datetime expires_at
        string privacy
    }
    APPROVAL {
        string proposal_id FK
        string content_hash
        datetime approved_at
        datetime consumed_at
    }
    OPERATION {
        string id PK
        string proposal_id FK
        string status
        string playlist_id
    }
    QUOTA_RESERVATION {
        string workflow_id
        string bucket_id FK
        int reserved
        int consumed
    }
```

## State transitions

```mermaid
stateDiagram-v2
    [*] --> Previewed
    Previewed --> Approved: Trusted human approval
    Previewed --> Rejected: User declines
    Previewed --> Expired: Time limit
    Approved --> Expired: Time limit or modified data
    Approved --> Creating: Valid approval and reserved budget
    Creating --> Populating: Playlist ID known
    Creating --> ReconciliationRequired: Ambiguous response
    Populating --> Completed: All known inserts succeed
    Populating --> ReconciliationRequired: Partial or ambiguous result
    Completed --> [*]
    Rejected --> [*]
    Expired --> [*]
```

## Design evidence

The source reasoning is recorded in [approval](../brain/resources/07-approval.md), [quota](../brain/resources/05-quota.md), [timestamps](../brain/resources/09-timestamps.md) and [policy](../brain/resources/04-policy.md) notes. ADRs live in [docs/adr](adr/001.md). These diagrams describe intended boundaries; measured behavior belongs in test evidence.

## Implementation amendment, 2026-11-09

Current implementation evidence is in [completion matrix](completion_matrix.md), [actual SDK schemas](mcp_contract.json), [ADR 005](adr/005.md) and [defect regressions](defects.md). Unknown duration/publication metadata remains nullable. MCP tools wrap service results in versioned provenance/quota envelopes; diagnostics contain no payloads. Public metadata cache keys also include profile/mode to prevent private/public cache mixing. Library coverage records are request-local, with no persistent snapshots.

Operation IDs can be supplied independently for fixture operations; live operations use the proposal ID. Atomic claim rechecks digest, expiry, and rejection and consumes consent in the same SQLite transaction. Replayed known operations are returned before preview expiry validation. Upstream quota stops persist until the Pacific reset. Auth uses explicit PKCE and binds the authenticated channel in the OS vault. The live terminal verifies the bound channel before saving. Windows ACLs and isolation from unrestricted model tools are deployment obligations.
