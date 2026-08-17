-- Drop all tables and types to start fresh

-- Drop tables (order matters due to foreign keys)
DROP TABLE IF EXISTS consumption_summaries CASCADE;
DROP TABLE IF EXISTS milestones CASCADE;
DROP TABLE IF EXISTS timesheet_entries CASCADE;
DROP TABLE IF EXISTS timesheet_batch_rows CASCADE;
DROP TABLE IF EXISTS timesheet_upload_batches CASCADE;
DROP TABLE IF EXISTS assignments CASCADE;
DROP TABLE IF EXISTS sow_lines CASCADE;
DROP TABLE IF EXISTS sows CASCADE;
DROP TABLE IF EXISTS access_mappings CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS client_account_managers CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS clients CASCADE;
DROP TABLE IF EXISTS alembic_version CASCADE;

-- Drop custom types (including the ones that actually exist)
DROP TYPE IF EXISTS timesheetstatus CASCADE;
DROP TYPE IF EXISTS rowstatus CASCADE;
DROP TYPE IF EXISTS batchstatus CASCADE;
DROP TYPE IF EXISTS consumptiontype CASCADE;
DROP TYPE IF EXISTS milestonestatus CASCADE;
DROP TYPE IF EXISTS timesheetrowstatus CASCADE;
DROP TYPE IF EXISTS auditaction CASCADE;
DROP TYPE IF EXISTS assignmentstatus CASCADE;
DROP TYPE IF EXISTS rateunit CASCADE;
DROP TYPE IF EXISTS sowstatus CASCADE;
DROP TYPE IF EXISTS userstatus CASCADE;
DROP TYPE IF EXISTS userrole CASCADE;
DROP TYPE IF EXISTS projectstatus CASCADE;
DROP TYPE IF EXISTS projecttype CASCADE;
DROP TYPE IF EXISTS employeestatus CASCADE;
DROP TYPE IF EXISTS deliverytype CASCADE;
DROP TYPE IF EXISTS clientstatus CASCADE;

-- Confirm cleanup
SELECT 'All tables and types dropped successfully' AS status;
