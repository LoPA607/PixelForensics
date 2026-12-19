
const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface AnalysisResponse {
  filename: string;
  dimensions: [number, number];
  ela: string;
  noise: string;
  copy_move: string;
  metrics: {
    ela_max_difference: number;
    copy_move_matches: number;
  };
}

export async function analyzeImage(
  file: File
): Promise<AnalysisResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail || "Image analysis failed");
  }

  return response.json();
}
