const pdf = document.getElementById("pdf");
const docs = document.getElementById("docs");
const token = document.querySelector('meta[name="csrf-token"]').content;

async function showDocs() {
  const res = await fetch("/api/documents");
  if (!res.ok) return;
  const names = await res.json();
  docs.textContent = names.length ? "Your PDFs: " + names.join(", ") : "No PDFs yet.";
}

pdf.addEventListener("change", async () => {
  if (!pdf.files.length) return;
  const body = new FormData();
  body.append("file", pdf.files[0]);
  docs.textContent = "Reading the PDF…";
  pdf.disabled = true;
  try {
    const res = await fetch("/api/documents", { method: "POST", headers: { "X-CSRFToken": token }, body });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Upload failed. The limit is 10 MB.");
    await showDocs();
  } catch (err) {
    docs.textContent = err.message;
  }
  pdf.value = "";
  pdf.disabled = false;
});

showDocs();
