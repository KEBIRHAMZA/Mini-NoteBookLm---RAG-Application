import axios from 'axios'
import type {
  ChatTurn,
  DocumentSource,
  DocumentUploadResult,
  Notebook,
} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api',
})

export async function listNotebooks(): Promise<Notebook[]> {
  const { data } = await api.get<Notebook[]>('/notebooks')
  return data
}

export async function createNotebook(name: string): Promise<Notebook> {
  const { data } = await api.post<Notebook>('/notebooks', { name })
  return data
}

export async function renameNotebook(
  notebookId: string,
  name: string,
): Promise<Notebook> {
  const { data } = await api.patch<Notebook>(`/notebooks/${notebookId}`, {
    name,
  })
  return data
}

export async function deleteNotebook(notebookId: string): Promise<void> {
  await api.delete(`/notebooks/${notebookId}`)
}

export async function listDocuments(
  notebookId: string,
): Promise<DocumentSource[]> {
  const { data } = await api.get<DocumentSource[]>(
    `/notebooks/${notebookId}/documents`,
  )
  return data
}

export async function uploadDocument(
  notebookId: string,
  file: File,
): Promise<DocumentUploadResult> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post<DocumentUploadResult>(
    `/notebooks/${notebookId}/documents`,
    formData,
  )
  return data
}

export async function deleteDocument(
  notebookId: string,
  documentId: string,
): Promise<void> {
  await api.delete(`/notebooks/${notebookId}/documents/${documentId}`)
}

export async function getChatHistory(notebookId: string): Promise<ChatTurn[]> {
  const { data } = await api.get<ChatTurn[]>(
    `/notebooks/${notebookId}/chat/history`,
  )
  return data
}

export async function askQuestion(
  notebookId: string,
  question: string,
): Promise<ChatTurn> {
  const { data } = await api.post<ChatTurn>(`/notebooks/${notebookId}/chat`, {
    question,
  })
  return data
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    if (error.response?.data?.detail) {
      return error.response.data.detail
    }
    if (!error.response) {
      return `Impossible de joindre l'API à ${api.defaults.baseURL}. Vérifiez que le backend est démarré et que l'adresse configurée est correcte.`
    }
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong.'
}
