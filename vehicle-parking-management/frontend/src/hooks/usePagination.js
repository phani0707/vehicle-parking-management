import { useState } from 'react';

export function usePagination(initialPage = 1, initialPageSize = 20) {
  const [page, setPage] = useState(initialPage);
  const [pageSize, setPageSize] = useState(initialPageSize);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);

  const updateMeta = (meta) => {
    if (!meta) return;
    setTotal(meta.total ?? 0);
    setTotalPages(meta.total_pages ?? 0);
  };

  const resetPage = () => setPage(1);

  return {
    page,
    pageSize,
    total,
    totalPages,
    setPage,
    setPageSize,
    updateMeta,
    resetPage,
  };
}
