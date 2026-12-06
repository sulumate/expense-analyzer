import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  FileSpreadsheet,
  LoaderCircle,
  UploadCloud,
  X,
} from "lucide-react";
import { useRef, useState } from "react";

import { ApiError, api } from "../api/client";

export function ImportModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const mutation = useMutation({
    mutationFn: api.importCsv,
    onSuccess: () => queryClient.invalidateQueries(),
  });

  if (!open) return null;

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        className="modal modal--compact"
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-modal-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header className="modal__header">
          <div>
            <p className="eyebrow">From statement to insights</p>
            <h2 id="import-modal-title">Import bank CSV</h2>
          </div>
          <button className="icon-button" onClick={onClose} aria-label="Close">
            <X size={19} />
          </button>
        </header>

        {!mutation.data ? (
          <>
            <button
              className="drop-zone"
              type="button"
              onClick={() => inputRef.current?.click()}
            >
              <span>
                <UploadCloud size={25} />
              </span>
              <strong>{file ? file.name : "Choose a CSV statement"}</strong>
              <p>UTF-8 · up to 2 MB · date, description and amount columns</p>
              <input
                accept=".csv,text/csv"
                hidden
                ref={inputRef}
                type="file"
                onChange={(event) => {
                  setFile(event.target.files?.[0] ?? null);
                  mutation.reset();
                }}
              />
            </button>
            <div className="import-note">
              <FileSpreadsheet size={18} />
              <p>
                Duplicate rows are detected with a fingerprint. Files are
                processed locally by the API and are not stored after import.
              </p>
            </div>
            {mutation.error && (
              <p className="form-error">
                {mutation.error instanceof ApiError
                  ? mutation.error.message
                  : "Import failed."}
              </p>
            )}
            <div className="modal__actions">
              <button className="button button--ghost" onClick={onClose}>
                Cancel
              </button>
              <button
                className="button button--primary"
                disabled={!file || mutation.isPending}
                onClick={() => file && mutation.mutate(file)}
              >
                {mutation.isPending && (
                  <LoaderCircle className="spin" size={17} />
                )}
                Import transactions
              </button>
            </div>
          </>
        ) : (
          <div className="import-result">
            <span className="import-result__icon">
              <CheckCircle2 size={30} />
            </span>
            <h3>Statement processed</h3>
            <p>{mutation.data.filename}</p>
            <div className="import-result__stats">
              <span>
                <strong>{mutation.data.imported_rows}</strong> imported
              </span>
              <span>
                <strong>{mutation.data.duplicate_rows}</strong> duplicates
              </span>
              <span>
                <strong>{mutation.data.invalid_rows}</strong> invalid
              </span>
            </div>
            <button className="button button--primary" onClick={onClose}>
              View transactions
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
