import { AlertCircle, Loader2, Sparkles } from "lucide-react";
import { useState } from "react";
import Results from "./components/Results.jsx";
import TextPanel from "./components/TextPanel.jsx";
import { analyzeResume } from "./lib/api.js";

export default function App() {
  const [resumeText, setResumeText] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [resumeFile, setResumeFile] = useState(null);
  const [jdFile, setJdFile] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleAnalyze = async () => {
    setError("");
    setResult(null);
    if (!resumeText.trim() && !resumeFile) {
      setError("Please paste a resume or upload a PDF/DOCX resume.");
      return;
    }
    if (!jobDescription.trim() && !jdFile) {
      setError("Please paste a job description or upload a PDF/DOCX file.");
      return;
    }
    setLoading(true);
    try {
      const data = await analyzeResume({ resumeText, jobDescription, resumeFile, jdFile });
      setResult(data);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail[0]?.msg : detail || "Unable to analyze the documents. Check the backend server and try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-surface text-ink">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 px-5 py-6 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-ocean">AI Internship Assessment</p>
            <h1 className="mt-1 text-3xl font-bold tracking-normal text-ink">Resume-JD Matching Tool</h1>
          </div>
          <button
            type="button"
            onClick={handleAnalyze}
            disabled={loading}
            className="inline-flex h-12 items-center justify-center gap-2 rounded-md bg-ocean px-6 text-sm font-bold text-white shadow-sm transition hover:bg-cyan-800 disabled:cursor-not-allowed disabled:opacity-70"
          >
            {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Sparkles className="h-5 w-5" />}
            {loading ? "Analyzing" : "Analyze"}
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-5 py-6">
        {error && (
          <div className="mb-5 flex items-start gap-3 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid gap-5 lg:grid-cols-2">
          <TextPanel
            title="Resume"
            placeholder="Paste resume text here, or upload a PDF/DOCX file below."
            value={resumeText}
            onChange={setResumeText}
            file={resumeFile}
            onFile={setResumeFile}
          />
          <TextPanel
            title="Job Description"
            placeholder="Paste the job description here, or upload a PDF/DOCX file below."
            value={jobDescription}
            onChange={setJobDescription}
            file={jdFile}
            onFile={setJdFile}
          />
        </div>

        <div className="mt-6">
          <Results result={result} />
        </div>
      </div>
    </main>
  );
}
