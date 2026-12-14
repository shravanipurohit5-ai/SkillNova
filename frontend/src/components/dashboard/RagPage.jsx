import { useEffect, useState } from 'react'
import {
  askRag,
  deleteRagDocument,
  listRagDocuments,
  ragStatus,
  uploadRagDocument,
} from '../../services/api'

const MAX_UPLOAD_BYTES = 10 * 1024 * 1024

function RagPage() {
  const [status, setStatus] = useState(null)
  const [documents, setDocuments] = useState(null)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState(null)

  const [file, setFile] = useState(null)
  const [isUploading, setIsUploading] = useState(false)

  const [question, setQuestion] = useState('')
  const [topK, setTopK] = useState(4)
  const [answerData, setAnswerData] = useState(null)
  const [isAsking, setIsAsking] = useState(false)

  async function refresh() {
    setError(null)
    try {
      const [s, docs] = await Promise.all([ragStatus(), listRagDocuments()])
      setStatus(s)
      setDocuments(docs)
    } catch (err) {
      setError(err.message || 'Could not load the knowledge base.')
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  async function handleUpload(event) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    if (!file) {
      setError('Please choose a PDF or TXT file first.')
      return
    }
    const name = file.name.toLowerCase()
    if (!name.endsWith('.pdf') && !name.endsWith('.txt')) {
      setError('Only .pdf and .txt study documents are supported.')
      return
    }
    if (file.size === 0) {
      setError('That file is empty.')
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError('That file is larger than 10 MB.')
      return
    }
    setIsUploading(true)
    try {
      const uploaded = await uploadRagDocument(file)
      setNotice(
        `Indexed “${uploaded.document_name}” (${uploaded.chunk_count} sections). You can now ask questions about it.`,
      )
      setFile(null)
      await refresh()
    } catch (err) {
      setError(err.message || 'Upload failed.')
    } finally {
      setIsUploading(false)
    }
  }

  async function handleDelete(document) {
    setError(null)
    setNotice(null)
    try {
      await deleteRagDocument(document.document_id)
      setNotice(`Removed “${document.document_name}”.`)
      await refresh()
    } catch (err) {
      setError(err.message || 'Could not delete that document.')
    }
  }

  async function handleAsk(event) {
    event.preventDefault()
    setError(null)
    setAnswerData(null)
    if (!question.trim()) {
      setError('Please type a question about your documents.')
      return
    }
    setIsAsking(true)
    try {
      setAnswerData(await askRag(question.trim(), Number(topK)))
    } catch (err) {
      setError(err.message || 'Could not answer. Please try again.')
    } finally {
      setIsAsking(false)
    }
  }

  return (
    <div className="dash-page">
      <section className="dash-card">
        <h1 style={{ fontSize: '1.6rem', letterSpacing: '-0.02em' }}>RAG Knowledge Base</h1>
        <p className="dash-muted" style={{ marginTop: '0.4rem' }}>
          Upload PDF or TXT study documents, then ask questions — answers are
          generated locally from your documents with source references.
          Documents are stored only on this machine (shared workspace).
        </p>
        {status && (
          <div className="dash-chip-row" style={{ marginTop: '0.9rem' }}>
            <span className="dash-chip">
              {status.available ? 'Local AI ready' : 'Local AI unavailable'}
            </span>
            <span className="dash-chip dash-chip-purple">
              {status.document_count} document(s) · {status.chunk_count} sections indexed
            </span>
            {status.message && <span className="dash-muted" style={{ fontSize: '0.88rem' }}>{status.message}</span>}
          </div>
        )}
      </section>

      <section className="dash-card" aria-label="Upload document">
        <h2>Upload a document</h2>
        <form onSubmit={handleUpload} style={{ marginTop: '1rem' }}>
          <div className="dash-form-grid">
            <label className="dash-field" htmlFor="rag-file">
              PDF or TXT file (max 10 MB)
              <input
                id="rag-file"
                type="file"
                accept=".pdf,.txt"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
            <button type="submit" className="button button-primary dash-button-small" disabled={isUploading || !file}>
              {isUploading ? 'Indexing…' : 'Upload & Index'}
            </button>
          </div>
        </form>
        {notice && <p className="auth-notice" role="status" style={{ marginTop: '1rem' }}>{notice}</p>}
      </section>

      {error && <p className="auth-error" role="alert">{error}</p>}

      <section className="dash-card" aria-label="Uploaded documents">
        <h2 style={{ marginBottom: '0.6rem' }}>Documents</h2>
        {documents === null ? (
          <p className="dash-muted">Loading documents…</p>
        ) : documents.length === 0 ? (
          <div className="dash-empty">No documents indexed yet. Upload a PDF or TXT above to get started.</div>
        ) : (
          documents.map((doc) => (
            <div className="dash-list-row" key={doc.document_id}>
              <div>
                <strong>{doc.document_name}</strong>
                <div className="dash-muted" style={{ fontSize: '0.88rem' }}>
                  {doc.file_type?.toUpperCase() || ''} · {doc.chunk_count} sections ·{' '}
                  {doc.page_count ? `${doc.page_count} page(s) · ` : ''}
                  {(doc.size_bytes / 1024).toFixed(1)} KB
                </div>
              </div>
              <button
                type="button"
                className="button button-secondary dash-button-small dash-button-danger"
                onClick={() => handleDelete(doc)}
              >
                Delete
              </button>
            </div>
          ))
        )}
      </section>

      <section className="dash-card" aria-label="Ask your documents">
        <h2>Ask about your documents</h2>
        <form onSubmit={handleAsk} style={{ marginTop: '1rem' }}>
          <div className="dash-form-grid">
            <label className="dash-field" htmlFor="rag-question" style={{ gridColumn: 'span 2' }}>
              Your question
              <input
                id="rag-question"
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g. What is photosynthesis according to my notes?"
              />
            </label>
            <label className="dash-field" htmlFor="rag-topk">
              Sections to read
              <select id="rag-topk" value={topK} onChange={(e) => setTopK(e.target.value)}>
                <option value={3}>3</option>
                <option value={4}>4</option>
                <option value={6}>6</option>
                <option value={8}>8</option>
              </select>
            </label>
            <button type="submit" className="button button-primary dash-button-small" disabled={isAsking}>
              {isAsking ? 'Thinking…' : 'Ask'}
            </button>
          </div>
        </form>

        {isAsking && <p className="dash-muted" role="status" style={{ marginTop: '1rem' }}>Reading your documents locally…</p>}
        {answerData && (
          <div style={{ marginTop: '1.25rem' }}>
            <div
              className="dash-code-block"
              style={{ whiteSpace: 'pre-wrap', fontFamily: 'inherit', fontSize: '0.98rem', color: 'var(--text)' }}
              role="status"
            >
              {answerData.answer}
            </div>
            {answerData.sources?.length > 0 ? (
              <div style={{ marginTop: '1rem' }}>
                <strong>Sources</strong>
                {answerData.sources.map((s, i) => (
                  <div className="dash-list-row" key={`${s.document_id}-${s.chunk_index}-${i}`}>
                    <div>
                      <strong>{s.document_name}</strong>
                      {s.page ? ` · page ${s.page}` : ''} · section {s.chunk_index + 1} · score {s.score}
                      <div className="dash-muted" style={{ fontSize: '0.88rem' }}>{s.snippet}</div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="dash-muted" style={{ marginTop: '0.8rem' }}>No matching source sections were retrieved.</p>
            )}
          </div>
        )}
      </section>
    </div>
  )
}

export default RagPage
