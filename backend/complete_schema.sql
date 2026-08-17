INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Generating static SQL
INFO  [alembic.runtime.migration] Will assume transactional DDL.
BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

INFO  [alembic.runtime.migration] Running upgrade  -> 624f754363b1, initial schema
-- Running upgrade  -> 624f754363b1

CREATE TYPE clientstatus AS ENUM ('ACTIVE', 'INACTIVE');

CREATE TABLE clients (
    name VARCHAR NOT NULL, 
    status clientstatus NOT NULL, 
    billing_currency VARCHAR(3) NOT NULL, 
    payment_terms_days INTEGER NOT NULL, 
    primary_contact_name VARCHAR, 
    primary_contact_email VARCHAR, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_clients_name ON clients (name);

CREATE TYPE deliverytype AS ENUM ('ONSHORE', 'OFFSHORE', 'NEARSHORE');

CREATE TYPE employeestatus AS ENUM ('ACTIVE', 'INACTIVE');

CREATE TABLE employees (
    name VARCHAR NOT NULL, 
    emp_code VARCHAR NOT NULL, 
    email VARCHAR, 
    location_country VARCHAR(2) NOT NULL, 
    delivery_type deliverytype NOT NULL, 
    status employeestatus NOT NULL, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_employees_emp_code ON employees (emp_code);

CREATE TYPE projecttype AS ENUM ('TM', 'PERIOD');

CREATE TYPE projectstatus AS ENUM ('DRAFT', 'ACTIVE', 'CLOSED');

CREATE TABLE projects (
    client_id UUID NOT NULL, 
    name VARCHAR NOT NULL, 
    type projecttype NOT NULL, 
    status projectstatus NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE, 
    delivery_manager VARCHAR, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT check_project_dates CHECK (end_date IS NULL OR end_date >= start_date), 
    FOREIGN KEY(client_id) REFERENCES clients (id)
);

CREATE INDEX ix_projects_client_id ON projects (client_id);

CREATE TYPE userrole AS ENUM ('ADMIN', 'MANAGER', 'EMPLOYEE', 'FINANCE', 'ACCOUNT_MANAGER', 'VP', 'CEO');

CREATE TYPE userstatus AS ENUM ('ACTIVE', 'INACTIVE');

CREATE TABLE users (
    name VARCHAR NOT NULL, 
    email VARCHAR NOT NULL, 
    role userrole NOT NULL, 
    status userstatus NOT NULL, 
    employee_id UUID, 
    entra_object_id VARCHAR, 
    reports_to_user_id UUID, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(employee_id) REFERENCES employees (id), 
    FOREIGN KEY(reports_to_user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE UNIQUE INDEX ix_users_entra_object_id ON users (entra_object_id);

CREATE TABLE client_account_managers (
    client_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    valid_from DATE NOT NULL, 
    valid_to DATE, 
    is_primary BOOLEAN NOT NULL, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(client_id) REFERENCES clients (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_cam_client_current ON client_account_managers (client_id, valid_to);

CREATE INDEX ix_cam_dates ON client_account_managers (valid_from, valid_to);

CREATE INDEX ix_cam_user_current ON client_account_managers (user_id, valid_to);

CREATE INDEX ix_client_account_managers_client_id ON client_account_managers (client_id);

CREATE INDEX ix_client_account_managers_user_id ON client_account_managers (user_id);

CREATE TYPE sowstatus AS ENUM ('DRAFT', 'ACTIVE', 'EXPIRED');

CREATE TABLE sows (
    project_id UUID NOT NULL, 
    sow_number VARCHAR NOT NULL, 
    effective_from DATE NOT NULL, 
    effective_to DATE NOT NULL, 
    total_budget_amount NUMERIC(14, 2), 
    currency VARCHAR(3) NOT NULL, 
    status sowstatus NOT NULL, 
    document_filename VARCHAR, 
    document_path VARCHAR, 
    document_uploaded_at TIMESTAMP WITHOUT TIME ZONE, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(project_id) REFERENCES projects (id)
);

CREATE INDEX ix_sows_project_id ON sows (project_id);

CREATE UNIQUE INDEX ix_sows_sow_number ON sows (sow_number);

CREATE TYPE rateunit AS ENUM ('HOUR', 'DAY', 'MONTH');

CREATE TABLE sow_lines (
    sow_id UUID NOT NULL, 
    role_name VARCHAR NOT NULL, 
    delivery_type deliverytype NOT NULL, 
    rate NUMERIC(12, 2) NOT NULL, 
    rate_unit rateunit NOT NULL, 
    cap_hours NUMERIC(10, 2), 
    cap_amount NUMERIC(14, 2), 
    effective_from DATE, 
    effective_to DATE, 
    is_active BOOLEAN NOT NULL, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(sow_id) REFERENCES sows (id)
);

CREATE INDEX ix_sow_lines_dates ON sow_lines (effective_from, effective_to);

CREATE INDEX ix_sow_lines_sow_id ON sow_lines (sow_id);

CREATE INDEX ix_sow_lines_sow_role_delivery ON sow_lines (sow_id, role_name, delivery_type);

CREATE TYPE assignmentstatus AS ENUM ('ACTIVE', 'ENDED');

CREATE TABLE assignments (
    employee_id UUID NOT NULL, 
    project_id UUID NOT NULL, 
    sow_line_id UUID NOT NULL, 
    valid_from DATE NOT NULL, 
    valid_to DATE, 
    allocation_pct NUMERIC(5, 2) NOT NULL, 
    status assignmentstatus NOT NULL, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(employee_id) REFERENCES employees (id), 
    FOREIGN KEY(project_id) REFERENCES projects (id), 
    FOREIGN KEY(sow_line_id) REFERENCES sow_lines (id)
);

CREATE INDEX ix_assignments_employee_dates ON assignments (employee_id, valid_from, valid_to);

CREATE INDEX ix_assignments_employee_id ON assignments (employee_id);

CREATE INDEX ix_assignments_project_id ON assignments (project_id);

CREATE INDEX ix_assignments_sow_line_dates ON assignments (sow_line_id, valid_from, valid_to);

CREATE INDEX ix_assignments_sow_line_id ON assignments (sow_line_id);

CREATE TYPE timesheetstatus AS ENUM ('DRAFT', 'SUBMITTED', 'APPROVED', 'REJECTED');

CREATE TABLE timesheet_entries (
    assignment_id UUID NOT NULL, 
    work_date DATE NOT NULL, 
    hours NUMERIC(4, 2) NOT NULL, 
    note VARCHAR, 
    status timesheetstatus NOT NULL, 
    rejected_reason VARCHAR, 
    approved_by UUID, 
    approved_at TIMESTAMP WITHOUT TIME ZONE, 
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
    PRIMARY KEY (id),
    FOREIGN KEY(approved_by) REFERENCES users (id),
    FOREIGN KEY(assignment_id) REFERENCES assignments (id)
);

CREATE INDEX ix_timesheet_entries_assignment_id ON timesheet_entries (assignment_id);

CREATE INDEX ix_timesheet_entries_work_date ON timesheet_entries (work_date);

CREATE INDEX ix_timesheet_status_date ON timesheet_entries (status, work_date);

-- Partial unique index: allows multiple REJECTED timesheets for same (assignment, date)
-- but only ONE active (non-REJECTED) timesheet
CREATE UNIQUE INDEX uq_timesheet_assignment_date_active ON timesheet_entries (assignment_id, work_date) WHERE status != 'REJECTED';

INSERT INTO alembic_version (version_num) VALUES ('624f754363b1') RETURNING alembic_version.version_num;

INFO  [alembic.runtime.migration] Running upgrade 624f754363b1 -> a1b2c3d4e5f6, phase1: add password_hash, audit_log, access_mappings
-- Running upgrade 624f754363b1 -> a1b2c3d4e5f6

ALTER TABLE users ADD COLUMN password_hash VARCHAR;

CREATE TABLE audit_log (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    entity_type VARCHAR(50) NOT NULL, 
    entity_id UUID NOT NULL, 
    action VARCHAR(50) NOT NULL, 
    field_name VARCHAR(100), 
    old_value TEXT, 
    new_value TEXT, 
    changed_by UUID NOT NULL, 
    changed_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_audit_log_entity_type ON audit_log (entity_type);

CREATE INDEX ix_audit_log_entity_id ON audit_log (entity_id);

CREATE INDEX ix_audit_log_changed_by ON audit_log (changed_by);

CREATE TABLE access_mappings (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    client_id UUID NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(user_id) REFERENCES users (id), 
    FOREIGN KEY(client_id) REFERENCES clients (id), 
    CONSTRAINT uq_access_user_client UNIQUE (user_id, client_id)
);

CREATE INDEX ix_access_mappings_user_id ON access_mappings (user_id);

CREATE INDEX ix_access_mappings_client_id ON access_mappings (client_id);

UPDATE alembic_version SET version_num='a1b2c3d4e5f6' WHERE alembic_version.version_num = '624f754363b1';

INFO  [alembic.runtime.migration] Running upgrade a1b2c3d4e5f6 -> b2c3d4e5f6a7, phase2: add supersedes_sow_id, timesheet_upload_batches, timesheet_batch_rows, CLOSED status
-- Running upgrade a1b2c3d4e5f6 -> b2c3d4e5f6a7

ALTER TABLE sows ADD COLUMN supersedes_sow_id UUID;

ALTER TABLE sows ADD CONSTRAINT fk_sow_supersedes FOREIGN KEY(supersedes_sow_id) REFERENCES sows (id);

ALTER TYPE sowstatus ADD VALUE IF NOT EXISTS 'CLOSED';

CREATE TYPE batchstatus AS ENUM ('PENDING_VALIDATION', 'VALIDATED', 'COMMITTED', 'SUPERSEDED');

CREATE TABLE timesheet_upload_batches (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    uploaded_by UUID NOT NULL, 
    filename VARCHAR NOT NULL, 
    status batchstatus NOT NULL, 
    supersedes_batch_id UUID, 
    total_rows INTEGER DEFAULT '0' NOT NULL, 
    valid_rows INTEGER DEFAULT '0' NOT NULL, 
    flagged_rows INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(uploaded_by) REFERENCES users (id), 
    FOREIGN KEY(supersedes_batch_id) REFERENCES timesheet_upload_batches (id)
);

CREATE INDEX ix_timesheet_batches_uploaded_by ON timesheet_upload_batches (uploaded_by);

CREATE INDEX ix_timesheet_batches_status ON timesheet_upload_batches (status);

CREATE TYPE rowstatus AS ENUM ('VALID', 'FLAGGED', 'COMMITTED', 'SUPERSEDED');

CREATE TABLE timesheet_batch_rows (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    batch_id UUID NOT NULL, 
    row_number INTEGER NOT NULL, 
    emp_code VARCHAR NOT NULL, 
    week_ending DATE NOT NULL, 
    project_code VARCHAR NOT NULL, 
    hours NUMERIC(5, 2) NOT NULL, 
    task_description TEXT, 
    status rowstatus NOT NULL, 
    flag_reason VARCHAR, 
    resolved_employee_id UUID, 
    resolved_assignment_id UUID, 
    committed_timesheet_id UUID, 
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(batch_id) REFERENCES timesheet_upload_batches (id), 
    FOREIGN KEY(resolved_employee_id) REFERENCES employees (id), 
    FOREIGN KEY(resolved_assignment_id) REFERENCES assignments (id), 
    FOREIGN KEY(committed_timesheet_id) REFERENCES timesheet_entries (id)
);

CREATE INDEX ix_timesheet_batch_rows_batch_id ON timesheet_batch_rows (batch_id);

CREATE INDEX ix_timesheet_batch_rows_emp_code ON timesheet_batch_rows (emp_code);

CREATE INDEX ix_timesheet_batch_rows_status ON timesheet_batch_rows (status);

UPDATE alembic_version SET version_num='b2c3d4e5f6a7' WHERE alembic_version.version_num = 'a1b2c3d4e5f6';

INFO  [alembic.runtime.migration] Running upgrade b2c3d4e5f6a7 -> c3d4e5f6a7b8, add person_name to sow_lines
-- Running upgrade b2c3d4e5f6a7 -> c3d4e5f6a7b8

ALTER TABLE sow_lines ADD COLUMN person_name VARCHAR;

UPDATE alembic_version SET version_num='c3d4e5f6a7b8' WHERE alembic_version.version_num = 'b2c3d4e5f6a7';

INFO  [alembic.runtime.migration] Running upgrade c3d4e5f6a7b8 -> d4e5f6a7b8c9, phase 3: milestone and consumption_summary tables
-- Running upgrade c3d4e5f6a7b8 -> d4e5f6a7b8c9

DO $$ BEGIN CREATE TYPE milestonestatus AS ENUM ('PLANNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED'); EXCEPTION WHEN duplicate_object THEN null; END $$;;

DO $$ BEGIN CREATE TYPE consumptiontype AS ENUM ('TM', 'FIXED'); EXCEPTION WHEN duplicate_object THEN null; END $$;;

CREATE TABLE milestones (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID NOT NULL REFERENCES projects(id),
            sow_id UUID NOT NULL REFERENCES sows(id),
            name VARCHAR NOT NULL,
            amount NUMERIC(14, 2) NOT NULL,
            percent_complete NUMERIC(5, 2) NOT NULL DEFAULT 0,
            due_date DATE,
            completed_date DATE,
            status milestonestatus NOT NULL DEFAULT 'PLANNED',
            created_at TIMESTAMP NOT NULL DEFAULT now(),
            updated_at TIMESTAMP NOT NULL DEFAULT now()
        );

CREATE INDEX ix_milestones_project_id ON milestones(project_id);

CREATE INDEX ix_milestones_sow_id ON milestones(sow_id);

CREATE TABLE consumption_summaries (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            client_id UUID NOT NULL REFERENCES clients(id),
            project_id UUID NOT NULL REFERENCES projects(id),
            sow_id UUID NOT NULL REFERENCES sows(id),
            sow_line_id UUID REFERENCES sow_lines(id),
            milestone_id UUID REFERENCES milestones(id),
            consumption_type consumptiontype NOT NULL,
            period_start DATE NOT NULL,
            period_end DATE NOT NULL,
            total_hours NUMERIC(10, 2),
            rate NUMERIC(12, 2),
            amount NUMERIC(14, 2) NOT NULL,
            currency VARCHAR(3) NOT NULL DEFAULT 'USD',
            created_at TIMESTAMP NOT NULL DEFAULT now(),
            updated_at TIMESTAMP NOT NULL DEFAULT now(),
            CONSTRAINT uq_consumption_line_period UNIQUE (sow_line_id, period_start, period_end)
        );

CREATE INDEX ix_consumption_summaries_client_id ON consumption_summaries(client_id);

CREATE INDEX ix_consumption_summaries_project_id ON consumption_summaries(project_id);

CREATE INDEX ix_consumption_summaries_sow_id ON consumption_summaries(sow_id);

CREATE INDEX ix_consumption_client_period ON consumption_summaries(client_id, period_start);

UPDATE alembic_version SET version_num='d4e5f6a7b8c9' WHERE alembic_version.version_num = 'c3d4e5f6a7b8';

INFO  [alembic.runtime.migration] Running upgrade d4e5f6a7b8c9 -> e5f6a7b8c9d0, phase 4: revoke UPDATE/DELETE on audit_log for app user
-- Running upgrade d4e5f6a7b8c9 -> e5f6a7b8c9d0

REVOKE UPDATE, DELETE ON audit_log FROM consumption_user;;

UPDATE alembic_version SET version_num='e5f6a7b8c9d0' WHERE alembic_version.version_num = 'd4e5f6a7b8c9';

COMMIT;

