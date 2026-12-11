import { useState, type FormEvent } from 'react'
import { X } from 'lucide-react'

interface NotebookDialogProps {
  mode: 'create' | 'rename'
  initialName?: string
  busy: boolean
  onClose: () => void
  onSave: (name: string) => Promise<void>
}

export default function NotebookDialog({
  mode,
  initialName = '',
  busy,
  onClose,
  onSave,
}: NotebookDialogProps) {
  const [name, setName] = useState(initialName)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!name.trim()) return
    await onSave(name.trim())
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/30 p-4 backdrop-blur-[2px]"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !busy) onClose()
      }}
    >
      <form
        aria-labelledby="notebook-dialog-title"
        aria-modal="true"
        className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
        onSubmit={handleSubmit}
        role="dialog"
      >
        <div className="mb-5 flex items-start justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">
              Notebook
            </p>
            <h2
              className="mt-1 text-xl font-semibold text-slate-900"
              id="notebook-dialog-title"
            >
              {mode === 'create' ? 'Create a notebook' : 'Rename notebook'}
            </h2>
          </div>
          <button
            aria-label="Close dialog"
            className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
            disabled={busy}
            onClick={onClose}
            type="button"
          >
            <X size={18} />
          </button>
        </div>
        <label
          className="mb-2 block text-sm font-medium text-slate-700"
          htmlFor="notebook-name"
        >
          Notebook name
        </label>
        <input
          autoFocus
          className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-600/10"
          id="notebook-name"
          maxLength={80}
          onChange={(event) => setName(event.target.value)}
          placeholder="e.g. Cell Biology 101"
          value={name}
        />
        <div className="mt-6 flex justify-end gap-3">
          <button
            className="rounded-xl px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-100"
            disabled={busy}
            onClick={onClose}
            type="button"
          >
            Cancel
          </button>
          <button
            className="rounded-xl bg-emerald-700 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={busy || !name.trim()}
            type="submit"
          >
            {busy ? 'Saving...' : mode === 'create' ? 'Create notebook' : 'Save'}
          </button>
        </div>
      </form>
    </div>
  )
}
