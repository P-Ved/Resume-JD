import axios from "axios";

export async function analyzeResume({ resumeText, jobDescription, resumeFile, jdFile }) {
  const formData = new FormData();
  formData.append("resume_text", resumeText || "");
  formData.append("job_description", jobDescription || "");
  if (resumeFile) formData.append("resume_file", resumeFile);
  if (jdFile) formData.append("jd_file", jdFile);

  const response = await axios.post("/api/analyze", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 90000,
  });
  return response.data;
}
