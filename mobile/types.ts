export interface Notebook {
  notebook_id: string;
  name: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentSource {
  document_id: string;
  filename: string;
  page_count: number;
  chunk_count: number;
}

export interface DocumentUploadResult extends DocumentSource {
  notebook_id: string;
}

export interface Citation {
  source_id: string;
  document_id: string;
  filename: string;
  page_number: number;
}

export interface ChatTurn {
  turn_id: string;
  question: string;
  answer: string;
  citations: Citation[];
  created_at: string;
}
