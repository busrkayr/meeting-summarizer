import { useState, useCallback, useRef } from "react";
import { transcribeApi } from "../api/client";

const INITIAL_STATE = {
  status: "idle",       // idle | uploading | processing | done | error
  progress: 0,
  meeting: null,
  error: null,
};

export function useUpload() {
  const [state, setState] = useState(INITIAL_STATE);
  const pollRef = useRef(null);

  const setPartial = (patch) =>
    setState((prev) => ({ ...prev, ...patch }));

  // ── Polling ────────────────────────────────────────────────────────────────

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  // ── Upload ────────────────────────────────────────────────────────────────

  const upload = useCallback(
    async (file, { title = "", language = "tr" } = {}) => {
      setState(INITIAL_STATE);
      setPartial({ status: "uploading", progress: 0 });

      try {
        // Upload + tam pipeline (transkripsiyon + özet backend'de sırayla çalışır)
        const meeting = await transcribeApi.upload(
          file,
          title,
          language,
          (pct) => setPartial({ progress: pct }),
        );

        setPartial({
          status: "done",
          progress: 100,
          meeting,
        });

        return meeting;
      } catch (err) {
        setPartial({
          status: "error",
          error: err.message || "Yükleme başarısız",
        });
        throw err;
      }
    },
    [],
  );

  // ── Reset ─────────────────────────────────────────────────────────────────

  const reset = useCallback(() => {
    stopPolling();
    setState(INITIAL_STATE);
  }, [stopPolling]);

  return {
    ...state,
    upload,
    reset,
    isIdle: state.status === "idle",
    isUploading: state.status === "uploading",
    isProcessing: state.status === "processing",
    isDone: state.status === "done",
    isError: state.status === "error",
    isBusy: ["uploading", "processing"].includes(state.status),
  };
}