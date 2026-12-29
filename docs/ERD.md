# Entity Relationship Diagram

```mermaid
erDiagram
    BRANCH ||--o{ USER : employs
    BRANCH ||--o{ PATIENT : registers
    BRANCH ||--o{ SESSION : hosts
    BRANCH ||--o{ LAB_ORDER : receives
    USER ||--o| DOCTOR : "is a"
    USER |o--o| PATIENT : "signs in as"
    DOCTOR ||--o{ SESSION : holds
    SESSION ||--o{ APPOINTMENT : has
    PATIENT ||--o{ APPOINTMENT : books
    PATIENT ||--o{ NOTIFICATION : receives
    PATIENT ||--o{ LAB_ORDER : has
    TEST_TYPE ||--o{ LAB_ORDER : defines
    USER ||--o{ APPOINTMENT : "booked by"
    USER |o--o{ LAB_ORDER : approves
    USER ||--o{ AUDIT_LOG : performs

    BRANCH { bigint id PK
        string name UK }
    USER { bigint id PK
        string username UK
        string role
        bigint branch_id FK }
    PATIENT { bigint id PK
        string full_name
        string phone
        date date_of_birth
        bigint user_id FK
        bigint registered_branch_id FK }
    DOCTOR { bigint id PK
        bigint user_id FK
        string specialization
        decimal consultation_fee }
    SESSION { bigint id PK
        bigint doctor_id FK
        bigint branch_id FK
        date date
        time start_time
        time end_time
        int slot_minutes
        string status
        int delay_minutes }
    APPOINTMENT { bigint id PK
        bigint session_id FK
        bigint patient_id FK
        time slot_time
        int serial
        string status }
    NOTIFICATION { bigint id PK
        bigint patient_id FK
        string message }
    TEST_TYPE { bigint id PK
        string name UK
        decimal price }
    LAB_ORDER { bigint id PK
        bigint patient_id FK
        bigint test_type_id FK
        bigint branch_id FK
        string status
        text result
        int version
        bigint approved_by_id FK }
    AUDIT_LOG { bigint id PK
        bigint actor_id FK
        string action
        string object_type
        bigint object_id
        json changes }
```

Key constraints: one active appointment per slot and per patient in a session, one patient in consultation per session, one patient identity per name, phone and birth date, and no updates or deletes on the audit log.
