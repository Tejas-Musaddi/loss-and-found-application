# Lost & Found Management System — Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    COMMUNITIES ||--o{ PROFILES : "contains"
    COMMUNITIES ||--o{ ITEM_REPORTS : "scopes"
    COMMUNITIES ||--o{ NOTIFICATIONS : "scopes"
    COMMUNITIES ||--o{ CHAT_SESSIONS : "scopes"

    PROFILES ||--o{ ITEM_REPORTS : "reports"
    PROFILES ||--o{ CLAIMS : "submits"
    PROFILES ||--o{ RECOVERIES : "receives / supervises"
    PROFILES ||--o{ NOTIFICATIONS : "receives"
    PROFILES ||--o{ CHAT_SESSIONS : "owns"
    PROFILES ||--o{ MATCH_FEEDBACK : "submits"
    PROFILES ||--o{ AUDIT_LOGS : "performs"

    ITEM_REPORTS ||--o{ CLAIMS : "receives"
    ITEM_REPORTS ||--o{ RECOVERIES : "settles"
    ITEM_REPORTS ||--o{ MATCH_FEEDBACK : "evaluated in"

    CLAIMS ||--|| RECOVERIES : "fulfills"

    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"

    COMMUNITIES {
        uuid id PK
        varchar name
        varchar slug UK
        text description
        varchar location
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    PROFILES {
        uuid id PK "references auth.users"
        uuid community_id FK
        varchar full_name
        varchar email UK
        varchar phone
        text avatar_url
        user_role role "MEMBER, ADMINISTRATOR, SECURITY"
        varchar student_or_staff_id
        varchar department
        boolean is_verified
        timestamptz created_at
        timestamptz updated_at
    }

    ITEM_REPORTS {
        uuid id PK
        uuid community_id FK
        uuid reporter_id FK
        report_type report_type "LOST, FOUND"
        varchar title
        varchar category
        varchar color
        varchar brand
        text description
        varchar location_name
        text location_details
        timestamptz incident_date
        text image_url
        text private_details "Hidden ownership evidence"
        item_status status "OPEN, CLAIMED, RECOVERED, CLOSED"
        integer match_count
        timestamptz created_at
        timestamptz updated_at
    }

    CLAIMS {
        uuid id PK
        uuid report_id FK
        uuid claimant_id FK
        text claim_reason
        text proof_description
        text proof_image_url
        claim_status status "SUBMITTED, UNDER_REVIEW, APPROVED, REJECTED, WITHDRAWN"
        uuid reviewed_by FK
        text review_notes
        timestamptz reviewed_at
        timestamptz created_at
        timestamptz updated_at
    }

    RECOVERIES {
        uuid id PK
        uuid claim_id FK, UK
        uuid report_id FK
        varchar custody_location
        varchar storage_bin_or_shelf
        uuid security_officer_id FK
        uuid recipient_id FK
        varchar verification_method
        text handover_notes
        timestamptz handover_completed_at
        timestamptz created_at
        timestamptz updated_at
    }

    NOTIFICATIONS {
        uuid id PK
        uuid user_id FK
        uuid community_id FK
        varchar title
        text message
        notification_type type
        uuid reference_id
        varchar reference_type
        boolean is_read
        timestamptz created_at
    }

    CHAT_SESSIONS {
        uuid id PK
        uuid user_id FK
        uuid community_id FK
        varchar title
        jsonb context
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        varchar sender_role "user, assistant, system, tool"
        text content
        jsonb tool_calls
        varchar tool_call_id
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid community_id FK
        uuid actor_id FK
        varchar action
        varchar target_type
        uuid target_id
        jsonb details
        varchar ip_address
        timestamptz created_at
    }

    MATCH_FEEDBACK {
        uuid id PK
        uuid lost_report_id FK
        uuid found_report_id FK
        uuid user_id FK
        feedback_rating rating "RELEVANT, IRRELEVANT"
        numeric match_score
        text comments
        timestamptz created_at
    }
```
