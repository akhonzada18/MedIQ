export interface UserProfile {
  primary_exam_id: number | null;
  target_exam_ids: number[];
  theme_preference: "LIGHT" | "DARK" | "SYSTEM";
  updated_at: string;
}

export interface UserMe {
  id: string;
  email: string;
  full_name: string;
  is_staff: boolean;
  date_joined: string;
  profile: UserProfile;
}

export interface ExamItem {
  id: number;
  name: string;
  code: string;
  description: string;
  question_count: number;
}

export interface SubjectItem {
  id: number;
  name: string;
  slug: string;
  description: string;
  question_count: number;
  theory_count: number;
}

export interface SystemItem {
  id: number;
  name: string;
  slug: string;
  description: string;
  question_count: number;
}

export interface TopicItem {
  id: number;
  name: string;
  slug: string;
  subject: number | null;
  subject_name: string | null;
  system: number | null;
  system_name: string | null;
  question_count: number;
}

export interface QuestionOption {
  id: string;
  label: string;
  text: string;
  image: string | null;
  display_order: number;
  is_correct?: boolean;
}

export interface SessionQuestionItem {
  id: string;
  order: number;
  question_id: string;
  public_code: string;
  stem: string;
  stem_image: string | null;
  options: QuestionOption[];
  selected_option: string | null;
  is_flagged: boolean;
  is_bookmarked: boolean;
  time_spent_seconds: number;
  revealed_is_correct: boolean | null;
  explanation: string | null;
  reference: string | null;
}

export interface ExamSessionSummary {
  id: string;
  session_type:
    | "PRACTICE_TUTOR"
    | "PRACTICE_TIMED"
    | "PAST_PAPER"
    | "MOCK_EXAM"
    | "INCORRECT_REVISION"
    | "BOOKMARK_REVIEW";
  title: string;
  status: "IN_PROGRESS" | "COMPLETED" | "ABANDONED";
  time_limit_seconds: number | null;
  elapsed_seconds: number;
  current_index: number;
  total_questions: number;
  answered_count: number;
  correct_count: number;
  incorrect_count: number;
  unanswered_count: number;
  score_percent: string;
  started_at: string;
  last_activity_at: string;
  completed_at: string | null;
}

export interface ExamSessionDetail extends ExamSessionSummary {
  config_json: Record<string, unknown>;
  items: SessionQuestionItem[];
}

export interface DashboardData {
  active_sessions: ExamSessionSummary[];
  stats: {
    total_questions_answered: number;
    total_correct: number;
    accuracy_percent: number;
    completed_sessions: number;
    bookmarked_count: number;
    incorrect_pool_count: number;
  };
}

export interface PastPaperSummary {
  id: string;
  title: string;
  exam: number;
  exam_code: string;
  exam_name: string;
  subject: number | null;
  subject_name: string | null;
  year: number;
  duration_minutes: number;
  question_count: number;
  user_attempt_count: number;
  best_score_percent: number | null;
}

export interface PastPaperDetail extends PastPaperSummary {
  instructions: string;
  previous_attempts: Array<{
    id: string;
    status: string;
    score_percent: string;
    correct_count: number;
    total_questions: number;
    started_at: string;
    completed_at: string | null;
  }>;
}

export interface MockExamPreset {
  id: string;
  title: string;
  description: string;
  exam: number | null;
  exam_code: string | null;
  subject_names: string[];
  system_names: string[];
  question_count: number;
  duration_minutes: number;
}

export interface TheorySection {
  id: string;
  order: number;
  section_type:
    | "HEADING"
    | "PARAGRAPH"
    | "BULLET_LIST"
    | "CALLOUT"
    | "IMAGE_DIAGRAM";
  heading: string;
  body: string;
  image: string | null;
  caption: string;
}

export interface TheoryArticleSummary {
  id: string;
  title: string;
  slug: string;
  summary: string;
  subject: number;
  subject_name: string;
  system: number | null;
  system_name: string | null;
  topic: number | null;
  topic_name: string | null;
  linked_question_count: number;
  updated_at: string;
}

export interface TheoryArticleDetail extends TheoryArticleSummary {
  sections: TheorySection[];
}

export interface BookmarkItem {
  id: string;
  question_id: string;
  public_code: string;
  stem: string;
  explanation: string;
  reference: string;
  options: QuestionOption[];
  subjects: string[];
  created_at: string;
}

export interface ProgressAnalytics {
  total_answered: number;
  total_correct: number;
  overall_accuracy_percent: number;
  completed_sessions: number;
  bookmarked_count: number;
  incorrect_pool_count: number;
  subject_breakdown: Array<{
    subject_id: number;
    subject_name: string;
    answered: number;
    correct: number;
    accuracy_percent: number;
  }>;
}
