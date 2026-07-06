import { FileText, UploadCloud, X } from "lucide-react";

export default function FileDrop({ label, file, onFile }) {
  const handleDrop = (event) => {
    event.preventDefault();
    const selected = event.dataTransfer.files?.[0];
    if (selected) onFile(selected);
  };

  return (
    <div
      onDragOver={(event) => event.preventDefault()}
      onDrop={handleDrop}
      className="rounded-md border border-dashed border-slate-300 bg-white px-4 py-3 transition hover:border-ocean"
    >
      <label className="flex cursor-pointer items-center justify-between gap-3">
        <span className="flex min-w-0 items-center gap-3">
          {file ? <FileText className="h-5 w-5 text-ocean" /> : <UploadCloud className="h-5 w-5 text-slate-500" />}
          <span className="min-w-0">
            <span className="block text-sm font-semibold text-ink">{label}</span>
            <span className="block truncate text-xs text-slate-500">
              {file ? file.name : "Drop PDF/DOCX or click to browse"}
            </span>
          </span>
        </span>
        <input
          className="hidden"
          type="file"
          accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(event) => onFile(event.target.files?.[0] || null)}
        />
      </label>
      {file && (
        <button
          type="button"
          className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-coral"
          onClick={() => onFile(null)}
        >
          <X className="h-3.5 w-3.5" />
          Remove file
        </button>
      )}
    </div>
  );
}
