import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "../api.js";

export default function ImportPage() {
  const queryClient = useQueryClient();
  const upload = useMutation({
    mutationFn: (body) => api("/import", { method: "POST", body }),
    onSuccess: () => queryClient.invalidateQueries(),
  });

  function handleSubmit(event) {
    event.preventDefault();
    upload.mutate(new FormData(event.target));
  }

  return (
    <>
      <h1>Upload hospital files</h1>
      <form className="card" onSubmit={handleSubmit}>
        <p>Choose one or more CSV files. You can hold Ctrl to pick several. Uploading a file twice is safe.</p>
        <input type="file" name="files" accept=".csv" multiple required />
        <button disabled={upload.isPending}>{upload.isPending ? "Uploading…" : "Upload"}</button>
        {upload.error && <p className="error">{upload.error.message}</p>}
      </form>

      {upload.data?.map((report) => (
        <div className="card" key={report.file}>
          <h2>{report.file}</h2>
          {report.type && (
            <p>
              {report.saved} added · {report.updated} updated · {report.skipped} already there ·{" "}
              {report.unmatched} payments with no matching claim
            </p>
          )}
          {report.errors.map((message) => <p className="error" key={message}>{message}</p>)}
        </div>
      ))}
    </>
  );
}