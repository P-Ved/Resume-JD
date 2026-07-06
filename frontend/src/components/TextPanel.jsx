import FileDrop from "./FileDrop.jsx";

export default function TextPanel({ title, placeholder, value, onChange, file, onFile }) {
  return (
    <section className="rounded-md border border-slate-200 bg-white p-5 shadow-panel">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-lg font-semibold text-ink">{title}</h2>
        <span className="text-xs font-medium uppercase tracking-wide text-slate-400">PDF / DOCX / Text</span>
      </div>
      <textarea
        className="min-h-[260px] w-full resize-y rounded-md border border-slate-200 bg-surface p-4 text-sm leading-6 text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-ocean focus:ring-4 focus:ring-cyan-100"
        placeholder={placeholder}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
      <div className="mt-4">
        <FileDrop label={`Upload ${title}`} file={file} onFile={onFile} />
      </div>
    </section>
  );
}
