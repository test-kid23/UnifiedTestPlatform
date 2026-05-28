import { useState, useCallback, useRef } from "react";
import { Select } from "antd";
import type { SelectProps } from "antd";
import { listCases } from "../../api/cases";

interface Props {
  projectId: number;
  value?: number | number[];
  onChange?: (value: number | number[]) => void;
  mode?: "multiple" | "single";
}

export default function CaseSelector({ projectId, value, onChange, mode = "multiple" }: Props) {
  const [options, setOptions] = useState<{ value: number; label: string }[]>([]);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [hasMore, setHasMore] = useState(true);
  const loadingRef = useRef(false);
  const seqRef = useRef(0);

  const fetchCases = useCallback(async (pageNum: number, keyword: string) => {
    if (!projectId || loadingRef.current) return;
    const seq = ++seqRef.current;
    loadingRef.current = true;
    try {
      const result = await listCases(projectId, { page: pageNum, size: 50, ...(keyword ? { search: keyword } : {}) });
      if (seq !== seqRef.current) return;
      const mapped = result.items.map((c) => ({ value: c.id, label: c.name }));
      if (pageNum === 1) {
        setOptions(mapped);
      } else {
        setOptions((prev) => [...prev, ...mapped]);
      }
      setHasMore(result.has_more);
    } catch { /* non-critical */ }
    finally { loadingRef.current = false; }
  }, [projectId]);

  const handleSearch = useCallback((keyword: string) => {
    setSearch(keyword);
    setPage(1);
    fetchCases(1, keyword);
  }, [fetchCases]);

  const handlePopupScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    const el = e.target as HTMLDivElement;
    if (el.scrollHeight - el.scrollTop <= el.clientHeight + 10 && hasMore) {
      const nextPage = page + 1;
      setPage(nextPage);
      fetchCases(nextPage, search);
    }
  }, [page, search, hasMore, fetchCases]);

  // Load initial data on mount
  const initialLoadedRef = useRef(false);
  if (!initialLoadedRef.current) {
    initialLoadedRef.current = true;
    fetchCases(1, "");
  }

  const selectProps: SelectProps = {
    mode: mode === "single" ? undefined : "multiple",
    showSearch: true,
    placeholder: "搜索并选择用例",
    filterOption: false,
    onSearch: handleSearch,
    onPopupScroll: handlePopupScroll,
    options,
    value,
    onChange,
  };

  return <Select {...selectProps} />;
}
