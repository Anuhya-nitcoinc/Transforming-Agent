import { UploadCloud } from "lucide-react";

export function FileUpload({ onFile, compact = false }: { onFile?: (file: File) => void; compact?: boolean }) {
  return (
    <label
      className={`group flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-line bg-card text-center text-muted transition hover:border-accent hover:bg-line ${compact ? "p-6" : "min-h-64 p-10"}`}
    >
      <UploadCloud className="mb-4 text-accent" size={compact ? 32 : 48} />
      <span className="font-bold text-text">Drop file here or click to browse</span>
      <span className="mt-2 text-sm">PTC_DB, CSV, XML, EDI, XLSX, JSON, SQLite</span>
      <input className="hidden" type="file" onChange={(event) => event.target.files?.[0] && onFile?.(event.target.files[0])} />
    </label>
  );
}
