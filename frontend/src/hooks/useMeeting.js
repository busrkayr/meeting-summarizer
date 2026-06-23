import { useState, useEffect, useCallback } from "react";
import { meetingsApi, summarizeApi } from "../api/client";

export function useMeetingList() {
  const [meetings, setMeetings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchMeetings = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await meetingsApi.list();
      setMeetings(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMeetings();
  }, [fetchMeetings]);

  const deleteMeeting = useCallback(
    async (id) => {
      await meetingsApi.delete(id);
      setMeetings((prev) => prev.filter((m) => m.id !== id));
    },
    [],
  );

  return { meetings, loading, error, refetch: fetchMeetings, deleteMeeting };
}


export function useMeeting(meetingId) {
  const [meeting, setMeeting] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchMeeting = useCallback(async () => {
    if (!meetingId) return;
    try {
      setLoading(true);
      setError(null);
      const data = await meetingsApi.get(meetingId);
      setMeeting(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [meetingId]);

  useEffect(() => {
    fetchMeeting();
  }, [fetchMeeting]);

  const exportMarkdown = useCallback(async () => {
    if (!meetingId) return;
    const res = await summarizeApi.exportMarkdown(meetingId);
    const blob = new Blob([res.data.markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${meeting?.title || meetingId}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }, [meetingId, meeting]);

  const updateTitle = useCallback(
    async (title) => {
      const updated = await meetingsApi.update(meetingId, { title });
      setMeeting(updated);
    },
    [meetingId],
  );

  return {
    meeting,
    loading,
    error,
    refetch: fetchMeeting,
    exportMarkdown,
    updateTitle,
  };
}