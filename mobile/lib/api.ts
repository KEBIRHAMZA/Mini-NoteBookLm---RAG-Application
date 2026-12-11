import axios from 'axios';
import { Platform } from 'react-native';
import type { DocumentPickerAsset } from 'expo-document-picker';

import type {
  ChatTurn,
  DocumentSource,
  DocumentUploadResult,
  Notebook,
} from '@/types';

const defaultBaseUrl =
  Platform.OS === 'android'
    ? 'http://10.0.2.2:8000/api'
    : 'http://localhost:8000/api';

const api = axios.create({
  baseURL: process.env.EXPO_PUBLIC_API_BASE_URL || defaultBaseUrl,
});

export async function listNotebooks(): Promise<Notebook[]> {
  const { data } = await api.get<Notebook[]>('/notebooks');
  return data;
}

export async function createNotebook(name: string): Promise<Notebook> {
  const { data } = await api.post<Notebook>('/notebooks', { name });
  return data;
}

export async function renameNotebook(
  notebookId: string,
  name: string,
): Promise<Notebook> {
  const { data } = await api.patch<Notebook>(`/notebooks/${notebookId}`, {
    name,
  });
  return data;
}

export async function deleteNotebook(notebookId: string): Promise<void> {
  await api.delete(`/notebooks/${notebookId}`);
}

export async function listDocuments(
  notebookId: string,
): Promise<DocumentSource[]> {
  const { data } = await api.get<DocumentSource[]>(
    `/notebooks/${notebookId}/documents`,
  );
  return data;
}

export async function uploadDocument(
  notebookId: string,
  asset: DocumentPickerAsset,
): Promise<DocumentUploadResult> {
  const url = `/notebooks/${notebookId}/documents`;
  const formData = new FormData();

  if (Platform.OS === 'web') {
    if (!asset.file) {
      throw new Error('The selected PDF could not be opened for upload.');
    }

    formData.append('file', asset.file, asset.name);
  } else {
    const nativeFormData = formData as FormData & {
      append(
        name: string,
        value: { uri: string; name: string; type: string },
      ): void;
    };
    nativeFormData.append('file', {
      uri: asset.uri,
      name: asset.name,
      type: asset.mimeType || 'application/pdf',
    });
  }

  const { data } = await api.post<DocumentUploadResult>(url, formData);
  return data;
}

export async function deleteDocument(
  notebookId: string,
  documentId: string,
): Promise<void> {
  await api.delete(`/notebooks/${notebookId}/documents/${documentId}`);
}

export async function getChatHistory(notebookId: string): Promise<ChatTurn[]> {
  const { data } = await api.get<ChatTurn[]>(
    `/notebooks/${notebookId}/chat/history`,
  );
  return data;
}

export async function askQuestion(
  notebookId: string,
  question: string,
): Promise<ChatTurn> {
  const { data } = await api.post<ChatTurn>(
    `/notebooks/${notebookId}/chat`,
    { question },
  );
  return data;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    return error.response?.data?.detail || error.message;
  }
  return error instanceof Error ? error.message : 'Something went wrong.';
}
