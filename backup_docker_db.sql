--
-- PostgreSQL database dump
--

\restrict 3zRlC4O5i2yxsFRq5c95HeDsOFEBo7jNCfEX7xrwj5NJHSFkE6f0kVHkk8C8uiz

-- Dumped from database version 16.14
-- Dumped by pg_dump version 16.14

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

ALTER TABLE IF EXISTS ONLY public.users DROP CONSTRAINT IF EXISTS users_reports_to_user_id_fkey;
ALTER TABLE IF EXISTS ONLY public.users DROP CONSTRAINT IF EXISTS users_employee_id_fkey;
ALTER TABLE IF EXISTS ONLY public.timesheet_upload_batches DROP CONSTRAINT IF EXISTS timesheet_upload_batches_uploaded_by_fkey;
ALTER TABLE IF EXISTS ONLY public.timesheet_upload_batches DROP CONSTRAINT IF EXISTS timesheet_upload_batches_supersedes_batch_id_fkey;
DROP INDEX IF EXISTS public.ix_users_entra_object_id;
DROP INDEX IF EXISTS public.ix_users_email;
DROP INDEX IF EXISTS public.ix_timesheet_batches_uploaded_by;
DROP INDEX IF EXISTS public.ix_timesheet_batches_status;
DROP INDEX IF EXISTS public.ix_employees_emp_code;
DROP INDEX IF EXISTS public.ix_audit_log_entity_type;
DROP INDEX IF EXISTS public.ix_audit_log_entity_id;
DROP INDEX IF EXISTS public.ix_audit_log_changed_by;
ALTER TABLE IF EXISTS ONLY public.users DROP CONSTRAINT IF EXISTS users_pkey;
ALTER TABLE IF EXISTS ONLY public.timesheet_upload_batches DROP CONSTRAINT IF EXISTS timesheet_upload_batches_pkey;
ALTER TABLE IF EXISTS ONLY public.employees DROP CONSTRAINT IF EXISTS employees_pkey;
ALTER TABLE IF EXISTS ONLY public.audit_log DROP CONSTRAINT IF EXISTS audit_log_pkey;
ALTER TABLE IF EXISTS ONLY public.alembic_version DROP CONSTRAINT IF EXISTS alembic_version_pkc;
DROP TABLE IF EXISTS public.users;
DROP TABLE IF EXISTS public.timesheet_upload_batches;
DROP TABLE IF EXISTS public.employees;
DROP TABLE IF EXISTS public.audit_log;
DROP TABLE IF EXISTS public.alembic_version;
DROP TYPE IF EXISTS public.userstatus;
DROP TYPE IF EXISTS public.userrole;
DROP TYPE IF EXISTS public.timesheetstatus;
DROP TYPE IF EXISTS public.sowstatus;
DROP TYPE IF EXISTS public.rowstatus;
DROP TYPE IF EXISTS public.rateunit;
DROP TYPE IF EXISTS public.projecttype;
DROP TYPE IF EXISTS public.projectstatus;
DROP TYPE IF EXISTS public.employeestatus;
DROP TYPE IF EXISTS public.deliverytype;
DROP TYPE IF EXISTS public.consumptiontype;
DROP TYPE IF EXISTS public.batchstatus;
DROP TYPE IF EXISTS public.assignmentstatus;
DROP EXTENSION IF EXISTS "uuid-ossp";
DROP EXTENSION IF EXISTS pg_trgm;
--
-- Name: pg_trgm; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;


--
-- Name: EXTENSION pg_trgm; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION pg_trgm IS 'text similarity measurement and index searching based on trigrams';


--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: assignmentstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.assignmentstatus AS ENUM (
    'ACTIVE',
    'ENDED'
);


ALTER TYPE public.assignmentstatus OWNER TO consumption_user;

--
-- Name: batchstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.batchstatus AS ENUM (
    'PENDING_VALIDATION',
    'VALIDATED',
    'COMMITTED',
    'SUPERSEDED'
);


ALTER TYPE public.batchstatus OWNER TO consumption_user;

--
-- Name: consumptiontype; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.consumptiontype AS ENUM (
    'TM',
    'FIXED'
);


ALTER TYPE public.consumptiontype OWNER TO consumption_user;

--
-- Name: deliverytype; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.deliverytype AS ENUM (
    'ONSHORE',
    'OFFSHORE',
    'NEARSHORE'
);


ALTER TYPE public.deliverytype OWNER TO consumption_user;

--
-- Name: employeestatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.employeestatus AS ENUM (
    'ACTIVE',
    'INACTIVE'
);


ALTER TYPE public.employeestatus OWNER TO consumption_user;

--
-- Name: projectstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.projectstatus AS ENUM (
    'DRAFT',
    'ACTIVE',
    'CLOSED'
);


ALTER TYPE public.projectstatus OWNER TO consumption_user;

--
-- Name: projecttype; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.projecttype AS ENUM (
    'TM',
    'PERIOD'
);


ALTER TYPE public.projecttype OWNER TO consumption_user;

--
-- Name: rateunit; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.rateunit AS ENUM (
    'HOUR',
    'DAY',
    'MONTH'
);


ALTER TYPE public.rateunit OWNER TO consumption_user;

--
-- Name: rowstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.rowstatus AS ENUM (
    'VALID',
    'FLAGGED',
    'COMMITTED',
    'SUPERSEDED'
);


ALTER TYPE public.rowstatus OWNER TO consumption_user;

--
-- Name: sowstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.sowstatus AS ENUM (
    'DRAFT',
    'ACTIVE',
    'EXPIRED',
    'CLOSED'
);


ALTER TYPE public.sowstatus OWNER TO consumption_user;

--
-- Name: timesheetstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.timesheetstatus AS ENUM (
    'DRAFT',
    'SUBMITTED',
    'APPROVED',
    'REJECTED'
);


ALTER TYPE public.timesheetstatus OWNER TO consumption_user;

--
-- Name: userrole; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.userrole AS ENUM (
    'ADMIN',
    'MANAGER',
    'EMPLOYEE',
    'FINANCE',
    'ACCOUNT_MANAGER',
    'VP',
    'CEO'
);


ALTER TYPE public.userrole OWNER TO consumption_user;

--
-- Name: userstatus; Type: TYPE; Schema: public; Owner: consumption_user
--

CREATE TYPE public.userstatus AS ENUM (
    'ACTIVE',
    'INACTIVE'
);


ALTER TYPE public.userstatus OWNER TO consumption_user;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: consumption_user
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO consumption_user;

--
-- Name: audit_log; Type: TABLE; Schema: public; Owner: consumption_user
--

CREATE TABLE public.audit_log (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    entity_type character varying(50) NOT NULL,
    entity_id uuid NOT NULL,
    action character varying(50) NOT NULL,
    field_name character varying(100),
    old_value text,
    new_value text,
    changed_by uuid NOT NULL,
    changed_at timestamp without time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.audit_log OWNER TO consumption_user;

--
-- Name: employees; Type: TABLE; Schema: public; Owner: consumption_user
--

CREATE TABLE public.employees (
    name character varying NOT NULL,
    emp_code character varying NOT NULL,
    email character varying,
    location_country character varying(2) NOT NULL,
    delivery_type public.deliverytype NOT NULL,
    status public.employeestatus NOT NULL,
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL
);


ALTER TABLE public.employees OWNER TO consumption_user;

--
-- Name: timesheet_upload_batches; Type: TABLE; Schema: public; Owner: consumption_user
--

CREATE TABLE public.timesheet_upload_batches (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    uploaded_by uuid NOT NULL,
    filename character varying NOT NULL,
    status public.batchstatus NOT NULL,
    supersedes_batch_id uuid,
    total_rows integer DEFAULT 0 NOT NULL,
    valid_rows integer DEFAULT 0 NOT NULL,
    flagged_rows integer DEFAULT 0 NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.timesheet_upload_batches OWNER TO consumption_user;

--
-- Name: users; Type: TABLE; Schema: public; Owner: consumption_user
--

CREATE TABLE public.users (
    name character varying NOT NULL,
    email character varying NOT NULL,
    role public.userrole NOT NULL,
    status public.userstatus NOT NULL,
    employee_id uuid,
    entra_object_id character varying,
    reports_to_user_id uuid,
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL
);


ALTER TABLE public.users OWNER TO consumption_user;

--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: consumption_user
--

COPY public.alembic_version (version_num) FROM stdin;
e5f6a7b8c9d0
\.


--
-- Data for Name: audit_log; Type: TABLE DATA; Schema: public; Owner: consumption_user
--

COPY public.audit_log (id, entity_type, entity_id, action, field_name, old_value, new_value, changed_by, changed_at) FROM stdin;
\.


--
-- Data for Name: employees; Type: TABLE DATA; Schema: public; Owner: consumption_user
--

COPY public.employees (name, emp_code, email, location_country, delivery_type, status, id, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: timesheet_upload_batches; Type: TABLE DATA; Schema: public; Owner: consumption_user
--

COPY public.timesheet_upload_batches (id, uploaded_by, filename, status, supersedes_batch_id, total_rows, valid_rows, flagged_rows, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: consumption_user
--

COPY public.users (name, email, role, status, employee_id, entra_object_id, reports_to_user_id, id, created_at, updated_at) FROM stdin;
\.


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: audit_log audit_log_pkey; Type: CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_pkey PRIMARY KEY (id);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (id);


--
-- Name: timesheet_upload_batches timesheet_upload_batches_pkey; Type: CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.timesheet_upload_batches
    ADD CONSTRAINT timesheet_upload_batches_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_audit_log_changed_by; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE INDEX ix_audit_log_changed_by ON public.audit_log USING btree (changed_by);


--
-- Name: ix_audit_log_entity_id; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE INDEX ix_audit_log_entity_id ON public.audit_log USING btree (entity_id);


--
-- Name: ix_audit_log_entity_type; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE INDEX ix_audit_log_entity_type ON public.audit_log USING btree (entity_type);


--
-- Name: ix_employees_emp_code; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE UNIQUE INDEX ix_employees_emp_code ON public.employees USING btree (emp_code);


--
-- Name: ix_timesheet_batches_status; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE INDEX ix_timesheet_batches_status ON public.timesheet_upload_batches USING btree (status);


--
-- Name: ix_timesheet_batches_uploaded_by; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE INDEX ix_timesheet_batches_uploaded_by ON public.timesheet_upload_batches USING btree (uploaded_by);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_entra_object_id; Type: INDEX; Schema: public; Owner: consumption_user
--

CREATE UNIQUE INDEX ix_users_entra_object_id ON public.users USING btree (entra_object_id);


--
-- Name: timesheet_upload_batches timesheet_upload_batches_supersedes_batch_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.timesheet_upload_batches
    ADD CONSTRAINT timesheet_upload_batches_supersedes_batch_id_fkey FOREIGN KEY (supersedes_batch_id) REFERENCES public.timesheet_upload_batches(id);


--
-- Name: timesheet_upload_batches timesheet_upload_batches_uploaded_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.timesheet_upload_batches
    ADD CONSTRAINT timesheet_upload_batches_uploaded_by_fkey FOREIGN KEY (uploaded_by) REFERENCES public.users(id);


--
-- Name: users users_employee_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_employee_id_fkey FOREIGN KEY (employee_id) REFERENCES public.employees(id);


--
-- Name: users users_reports_to_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: consumption_user
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_reports_to_user_id_fkey FOREIGN KEY (reports_to_user_id) REFERENCES public.users(id);


--
-- PostgreSQL database dump complete
--

\unrestrict 3zRlC4O5i2yxsFRq5c95HeDsOFEBo7jNCfEX7xrwj5NJHSFkE6f0kVHkk8C8uiz

