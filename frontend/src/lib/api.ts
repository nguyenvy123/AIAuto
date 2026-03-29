// frontend/src/lib/api.ts
import axios from "axios";

export const api = axios.create({ baseURL: "/api" });

// Types
export interface Document { id: string; filename: string; type: string; created_at: string; }
export interface TestCase {
  id: string; document_id: string; title: string; type: string;
  priority: string; preconditions: string[]; steps: object[];
  expected: string; status: string; is_edited_by_qa: boolean;
  reviewed_by?: string; reviewed_at?: string;
}
export interface TestResult {
  id: string; run_id: string; test_case_id: string; status: string;
  screenshot_path?: string; actual_result?: string; failed_step_index?: number;
}
export interface JiraTicketSubmit { result_id: string; summary?: string; description?: string; }
