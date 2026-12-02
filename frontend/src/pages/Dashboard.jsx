import { useEffect, useState } from "react";
import { api } from "../api.js";

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function Dashboard({ name, onLogout }) {
  const [files, setFiles] = useState([]);
  const [selected, setSelected] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  async function loadFiles() {
    try {
      setFiles(await api.listFiles());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadFiles();
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!selected) return;
    setError("");
    setUploading(true);
    try {
      await api.uploadFile(selected); // backend saves it to S3 (or uploads/ locally)
      setSelected(null);
      e.target.reset();
      await loadFiles();
    } catch (err) {
      setError(err.message); // e.g. "File too large (max 5 MB)"
    }
    setUploading(false);
  }

  async function handleDelete(id) {
    setError("");
    try {
      await api.deleteFile(id);
      await loadFiles();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="card wide">
      <div className="topbar">
        <h1>Welcome, {name}</h1>
        <button className="secondary" onClick={onLogout}>Logout</button>
      </div>

      <h2>Upload a file</h2>
      <form onSubmit={handleUpload} className="upload">
        <input
          type="file"
          accept=".jpg,.jpeg,.png,.pdf"
          onChange={(e) => setSelected(e.target.files[0] || null)}
        />
        <button type="submit" disabled={!selected || uploading}>
          {uploading ? "Uploading…" : "Upload"}
        </button>
      </form>
      <p className="hint">JPG, PNG or PDF, max 5 MB.</p>
      {error && <p className="error">{error}</p>}

      <h2>My files</h2>
      {files.length === 0 ? (
        <p className="hint">No files yet.</p>
      ) : (
        <ul className="files">
          {files.map((f) => (
            <li key={f.id}>
              <div className="file-info">
                <strong>{f.original_name}</strong>
                <span className="hint">
                  {formatSize(f.size_bytes)} · {new Date(f.uploaded_at).toLocaleString()}
                </span>
              </div>
              <div className="file-actions">
                {/* In production this is a pre-signed S3 link, valid for 15 minutes */}
                <a href={f.download_url} target="_blank" rel="noreferrer">Download</a>
                <button className="danger" onClick={() => handleDelete(f.id)}>Delete</button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
