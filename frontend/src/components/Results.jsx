import { CheckCircle2, Lightbulb, ListChecks, XCircle } from "lucide-react";

function Chip({ value, tone }) {
  const tones = {
    green: "bg-emerald-50 text-emerald-700 border-emerald-200",
    red: "bg-red-50 text-red-700 border-red-200",
    blue: "bg-sky-50 text-sky-700 border-sky-200",
  };
  return <span className={`rounded-full border px-3 py-1 text-sm font-medium ${tones[tone]}`}>{value}</span>;
}

function ScoreCircle({ score }) {
  const degrees = Math.max(0, Math.min(100, score)) * 3.6;
  return (
    <div
      className="grid h-36 w-36 place-items-center rounded-full"
      style={{ background: `conic-gradient(#0e7490 ${degrees}deg, #e2e8f0 0deg)` }}
    >
      <div className="grid h-28 w-28 place-items-center rounded-full bg-white text-center">
        <span className="text-4xl font-bold text-ink">{score}</span>
        <span className="-mt-6 text-xs font-semibold uppercase text-slate-400">Match</span>
      </div>
    </div>
  );
}

export default function Results({ result }) {
  if (!result) return null;
  const progressWidth = `${Math.max(0, Math.min(100, result.score))}%`;

  return (
    <section className="rounded-md border border-slate-200 bg-white p-6 shadow-panel">
      <div className="grid gap-6 lg:grid-cols-[180px_1fr]">
        <div className="flex justify-center lg:justify-start">
          <ScoreCircle score={result.score} />
        </div>
        <div>
          <div className="mb-2 flex items-center justify-between text-sm font-semibold text-slate-600">
            <span>Overall Fit</span>
            <span>{result.score}%</span>
          </div>
          <div className="h-3 overflow-hidden rounded-full bg-slate-100">
            <div className="h-full rounded-full bg-ocean transition-all duration-500" style={{ width: progressWidth }} />
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <Metric label="Semantic" value={`${Math.round(result.semantic_similarity * 100)}%`} />
            <Metric label="Experience" value={`${result.experience_match}%`} />
            <Metric label="Education" value={`${result.education_match}%`} />
          </div>
        </div>
      </div>

      <SkillGroup icon={<CheckCircle2 />} title="Matched Skills" skills={result.matched_skills} tone="green" empty="No direct matches found" />
      <SkillGroup icon={<XCircle />} title="Missing Skills" skills={result.missing_skills} tone="red" empty="No major missing skills found" />
      <SkillGroup icon={<ListChecks />} title="Additional Skills" skills={result.additional_skills} tone="blue" empty="No additional skills detected" />

      <div className="mt-6 grid gap-5 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-md bg-surface p-5">
          <h3 className="mb-3 text-base font-semibold text-ink">AI Explanation</h3>
          <p className="text-sm leading-6 text-slate-700">{result.summary}</p>
        </div>
        <div className="rounded-md bg-surface p-5">
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-ink">
            <Lightbulb className="h-5 w-5 text-amber-500" />
            Suggestions
          </h3>
          <ul className="space-y-2 text-sm text-slate-700">
            {result.suggestions.map((item) => (
              <li key={item} className="rounded-md bg-white px-3 py-2">{item}</li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-md border border-slate-200 bg-surface px-4 py-3">
      <div className="text-xs font-semibold uppercase text-slate-400">{label}</div>
      <div className="text-xl font-bold text-ink">{value}</div>
    </div>
  );
}

function SkillGroup({ icon, title, skills, tone, empty }) {
  return (
    <div className="mt-6">
      <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-ink">
        <span className="h-5 w-5">{icon}</span>
        {title}
      </h3>
      <div className="flex flex-wrap gap-2">
        {skills.length ? skills.map((skill) => <Chip key={`${title}-${skill}`} value={skill} tone={tone} />) : <span className="text-sm text-slate-500">{empty}</span>}
      </div>
    </div>
  );
}
