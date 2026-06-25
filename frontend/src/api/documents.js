import api from "./index"

/**
 * Upload a document file for AI-assisted analysis.
 * @param {File} file - The file to upload (.pdf, .txt, .md, .csv)
 * @returns {Promise<{document_id: number, message: string}>}
 */
export async function uploadDocument(file) {
  const formData = new FormData()
  formData.append("file", file)
  const res = await api.post("/documents/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  })
  return res.data
}

/**
 * Fetch all documents for the current user.
 * @returns {Promise<Array>}
 */
export async function getDocuments() {
  const res = await api.get("/documents")
  return res.data
}

/**
 * Delete a document by ID (removes chunks, Qdrant vectors, and file).
 * @param {number} id
 * @returns {Promise<{message: string}>}
 */
export async function deleteDocument(id) {
  const res = await api.delete(`/documents/${id}`)
  return res.data
}
