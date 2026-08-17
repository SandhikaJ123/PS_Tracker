export interface User {
  id: string
  name: string
  email: string
  role: string
  status: string
}

export interface Client {
  id: string
  name: string
  status: string
  billing_currency: string
  payment_terms_days: number
  primary_contact_name: string | null
  primary_contact_email: string | null
  created_at: string
  updated_at: string
}

export interface Project {
  id: string
  client_id: string
  name: string
  type: string
  status: string
  start_date: string
  end_date: string | null
  delivery_manager: string | null
  created_at: string
  updated_at: string
}

export interface Employee {
  id: string
  name: string
  emp_code: string
  email: string | null
  location_country: string
  delivery_type: string
  status: string
  created_at: string
  updated_at: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user_id: string
  role: string
  name: string
}

export interface SOW {
  id: string
  project_id: string
  sow_number: string
  effective_from: string
  effective_to: string
  total_budget_amount: string | null
  currency: string
  status: string
  supersedes_sow_id: string | null
  document_filename: string | null
  document_path: string | null
  created_at: string
  updated_at: string
}

export interface SOWLine {
  id: string
  sow_id: string
  role_name: string
  person_name: string | null
  delivery_type: string
  rate: string
  rate_unit: string
  cap_hours: string | null
  cap_amount: string | null
  effective_from: string | null
  effective_to: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SOWWithLines extends SOW {
  lines: SOWLine[]
}

export interface Assignment {
  id: string
  employee_id: string
  project_id: string
  sow_line_id: string
  valid_from: string
  valid_to: string | null
  allocation_pct: string
  status: string
  created_at: string
  updated_at: string
  employee_name?: string | null
  employee_code?: string | null
  role_name?: string | null
}

export interface TimesheetBatchRow {
  id: string
  row_number: number
  emp_code: string
  emp_name: string | null
  week_ending: string
  project_code: string
  hours: string
  task_description: string | null
  status: string
  flag_reason: string | null
  resolved_employee_id: string | null
  resolved_assignment_id: string | null
}

export interface TimesheetBatch {
  id: string
  uploaded_by: string
  filename: string
  status: string
  supersedes_batch_id: string | null
  total_rows: number
  valid_rows: number
  flagged_rows: number
  created_at: string
  updated_at: string
}

export interface TimesheetBatchDetail extends TimesheetBatch {
  valid_row_list: TimesheetBatchRow[]
  flagged_row_list: TimesheetBatchRow[]
}

export interface AccessMapping {
  id: string
  user_id: string
  client_id: string
  user_name?: string
  client_name?: string
}

export interface ConsumptionSummary {
  id: string
  client_id: string
  project_id: string
  sow_id: string
  sow_line_id: string | null
  milestone_id: string | null
  consumption_type: string
  period_start: string
  period_end: string
  total_hours: string | null
  rate: string | null
  amount: string
  currency: string
}

export interface Milestone {
  id: string
  project_id: string
  sow_id: string
  name: string
  amount: string
  percent_complete: string
  due_date: string | null
  completed_date: string | null
  status: string
  created_at: string
  updated_at: string
}
