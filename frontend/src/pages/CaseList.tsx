import { useEffect, useCallback, useMemo } from "react";
import {
  Input,
  Select,
  Button,
  Tag,
  Space,
  App,
  Popconfirm,
  Tooltip,
} from "antd";
import {
  SearchOutlined,
  PlusOutlined,
  PlayCircleOutlined,
  EditOutlined,
  DeleteOutlined,
  ApiOutlined,
  ChromeOutlined,
  MergeCellsOutlined,
  ClockCircleOutlined,
  TagsOutlined,
} from "@ant-design/icons";
import { useNavigate, useParams } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import { useCaseStore } from "../stores/useCaseStore";
import type { CaseResponse } from "../api/cases";

// ─── Constants ───────────────────────────────────────────

const TYPE_CONFIG: Record<string, { icon: React.ReactNode; color: string; label: string }> = {
  api: { icon: <ApiOutlined />, color: "#6C5CE7", label: "API" },
  ui: { icon: <ChromeOutlined />, color: "#52C41A", label: "UI" },
  mixed: { icon: <MergeCellsOutlined />, color: "#FA8C16", label: "Mixed" },
};

const TYPE_OPTIONS = [
  { value: "api", label: "API" },
  { value: "ui", label: "UI" },
  { value: "mixed", label: "Mixed" },
];

// ─── Styles ──────────────────────────────────────────────

const containerStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 20,
};

const toolbarStyle: React.CSSProperties = {
  display: "flex",
  gap: 12,
  alignItems: "center",
  flexWrap: "wrap",
};

const cardListStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 0,
};

const paginationStyle: React.CSSProperties = {
  display: "flex",
  justifyContent: "center",
  marginTop: 20,
};

// ─── Card Styles ─────────────────────────────────────────

function cardWrapperStyle(index: number): React.CSSProperties {
  return {
    position: "relative",
    display: "flex",
    background: "#fff",
    border: "1px solid #f0f0f0",
    borderLeft: "none",
    borderRadius: 8,
    marginBottom: index > 0 ? undefined : 0,
    transition: "transform 0.2s ease, box-shadow 0.2s ease",
    cursor: "pointer",
    overflow: "hidden",
  };
}

const cardLeftBarStyle = (color: string): React.CSSProperties => ({
  position: "absolute",
  left: 0,
  top: 0,
  bottom: 0,
  width: 4,
  background: color,
  borderRadius: "8px 0 0 8px",
});

const cardBodyStyle: React.CSSProperties = {
  flex: 1,
  padding: "16px 20px 16px 24px",
  display: "flex",
  flexDirection: "column",
  gap: 8,
};

const cardHeaderStyle: React.CSSProperties = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
};

const cardActionsStyle: React.CSSProperties = {
  display: "flex",
  gap: 8,
  alignItems: "center",
  marginLeft: "auto",
  paddingLeft: 16,
};

const emptyStateStyle: React.CSSProperties = {
  textAlign: "center",
  padding: "60px 20px",
  color: "#8c8c8c",
};

// ─── Helpers ─────────────────────────────────────────────

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return "刚刚";
  if (diffMins < 60) return `${diffMins}分钟前`;
  if (diffHours < 24) return `${diffHours}小时前`;
  if (diffDays < 7) return `${diffDays}天前`;
  return date.toLocaleDateString("zh-CN");
}

function countSteps(yamlContent: string | null): string {
  if (!yamlContent) return "";
  const stepMatches = yamlContent.match(/^\s*- step:/gm);
  if (!stepMatches) return "";
  return `${stepMatches.length} steps`;
}

// ─── Card Hover Hook ─────────────────────────────────────

const hoverCardStyle: React.CSSProperties = {
  transform: "translateX(-4px)",
  boxShadow: "0 4px 16px rgba(0, 0, 0, 0.1)",
  borderColor: "#d9d9d9",
};

// ─── Component ───────────────────────────────────────────

export default function CaseList() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const navigate = useNavigate();
  const { message } = App.useApp();

  const cases = useCaseStore((s) => s.cases);
  const loading = useCaseStore((s) => s.loading);
  const filters = useCaseStore((s) => s.filters);
  const fetchCases = useCaseStore((s) => s.fetchCases);
  const deleteCase = useCaseStore((s) => s.deleteCase);
  const hasMore = useCaseStore((s) => s.hasMore);
  const setFilters = useCaseStore((s) => s.setFilters);
  const intl = useIntl();

  const currentPage = filters.page ?? 1;

  // Fetch cases on mount and when filters change
  useEffect(() => {
    if (projectId) {
      fetchCases(projectId);
    }
  }, [projectId, fetchCases, filters]);

  const handleSearch = useCallback(
    (value: string) => {
      setFilters({ search: value || undefined, page: 1 });
    },
    [setFilters]
  );

  const handleTypeFilter = useCallback(
    (value: string | undefined) => {
      setFilters({ type: value || undefined, page: 1 });
    },
    [setFilters]
  );

  const handleTagFilter = useCallback(
    (value: string | undefined) => {
      setFilters({ tag: value || undefined, page: 1 });
    },
    [setFilters]
  );

  const handlePageChange = useCallback(
    (page: number) => {
      setFilters({ page });
    },
    [setFilters]
  );

  const handleRun = useCallback(
    (e: React.MouseEvent, caseId: number) => {
      e.stopPropagation();
      message.info(intl.formatMessage({ id: "case.runHint" }));
    },
    [message]
  );

  const handleEdit = useCallback(
    (e: React.MouseEvent, caseId: number) => {
      e.stopPropagation();
      navigate(`/${ns}/cases/${caseId}`);
    },
    [navigate, ns]
  );

  const handleDelete = useCallback(
    async (caseId: number) => {
      try {
        await deleteCase(projectId, caseId);
        message.success(intl.formatMessage({ id: "case.deleteSuccess" }));
      } catch {
        message.error(intl.formatMessage({ id: "common.operationFailed" }));
      }
    },
    [deleteCase, projectId, message]
  );

  const handleCreate = useCallback(() => {
    navigate(`/${ns}/cases/new`);
  }, [navigate, ns]);

  const handleCardClick = useCallback(
    (caseId: number) => {
      navigate(`/${ns}/cases/${caseId}`);
    },
    [navigate, ns]
  );

  const tagOptions = useMemo(() => {
    const tagSet = new Set<string>();
    cases.forEach((c) => {
      c.tags?.split(",").forEach((t) => {
        const trimmed = t.trim();
        if (trimmed) tagSet.add(trimmed);
      });
    });
    return Array.from(tagSet).map((t) => ({ value: t, label: t }));
  }, [cases]);

  const hasCases = cases.length > 0;

  return (
    <div style={containerStyle}>
      {/* Toolbar */}
      <div style={toolbarStyle}>
        <Input
          placeholder={intl.formatMessage({ id: "case.searchPlaceholder" })}
          prefix={<SearchOutlined style={{ color: "#bfbfbf" }} />}
          allowClear
          style={{ flex: 1, minWidth: 200, maxWidth: 360 }}
          onPressEnter={(e) => handleSearch((e.target as HTMLInputElement).value)}
          onChange={(e) => {
            if (!e.target.value) handleSearch("");
          }}
        />
        <Select
          placeholder={intl.formatMessage({ id: "case.filterType" })}
          allowClear
          style={{ width: 120 }}
          options={TYPE_OPTIONS}
          value={filters.type || undefined}
          onChange={handleTypeFilter}
        />
        <Select
          placeholder={intl.formatMessage({ id: "case.filterTag" })}
          allowClear
          style={{ width: 160 }}
          options={tagOptions}
          value={filters.tag || undefined}
          onChange={handleTagFilter}
        />
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={handleCreate}
          style={{ marginLeft: "auto", background: "#6C5CE7", borderColor: "#6C5CE7" }}
        >
          <FormattedMessage id="case.create" />
        </Button>
      </div>

      {/* Case Cards */}
      <div style={cardListStyle}>
        {!hasCases && !loading && (
          <div style={emptyStateStyle}>
            <ExperimentIcon />
            <h3 style={{ marginTop: 16, fontWeight: 400, color: "#595959" }}>
              <FormattedMessage id="case.noData" />
            </h3>
            <p style={{ color: "#8c8c8c", marginTop: 8 }}>
              点击"新建用例"创建第一个测试用例
            </p>
          </div>
        )}

        {hasCases &&
          cases.map((c, idx) => (
            <CaseCard
              key={c.id}
              caseData={c}
              index={idx}
              onRun={handleRun}
              onEdit={handleEdit}
              onDelete={handleDelete}
              onClick={handleCardClick}
            />
          ))}

        {loading && (
          <div style={{ textAlign: "center", padding: 40, color: "#8c8c8c" }}>
            {intl.formatMessage({ id: "common.loading" })}
          </div>
        )}
      </div>

      {/* Pagination */}
      {cases.length > 0 && (
        <div style={paginationStyle}>
          <Space>
            <Button
              disabled={currentPage <= 1}
              onClick={() => handlePageChange(currentPage - 1)}
              size="small"
            >
              {"<"}
            </Button>
            {currentPage > 1 && (
              <Button size="small" type="text" onClick={() => handlePageChange(currentPage - 1)}>
                {currentPage - 1}
              </Button>
            )}
            <Button size="small" type="primary" style={{ background: "#6C5CE7" }}>
              {currentPage}
            </Button>
            {hasMore && (
              <Button size="small" type="text" onClick={() => handlePageChange(currentPage + 1)}>
                {currentPage + 1}
              </Button>
            )}
            <Button
              disabled={!hasMore}
              onClick={() => handlePageChange(currentPage + 1)}
              size="small"
            >
              {">"}
            </Button>
          </Space>
        </div>
      )}
    </div>
  );
}

// ─── Case Card Sub-Component ─────────────────────────────

interface CaseCardProps {
  caseData: CaseResponse;
  index: number;
  onRun: (e: React.MouseEvent, id: number) => void;
  onEdit: (e: React.MouseEvent, id: number) => void;
  onDelete: (id: number) => void;
  onClick: (id: number) => void;
}

function CaseCard({ caseData, index, onRun, onEdit, onDelete, onClick }: CaseCardProps) {
  const typeConfig = TYPE_CONFIG[caseData.type] || TYPE_CONFIG.api;
  const stepSummary = countSteps(caseData.yaml_content);
  const tagList = caseData.tags?.split(",").map((t) => t.trim()).filter(Boolean) || [];
  const intl = useIntl();

  return (
    <div
      style={cardWrapperStyle(index)}
      onClick={() => onClick(caseData.id)}
      onMouseEnter={(e) => {
        const el = e.currentTarget as HTMLDivElement;
        Object.assign(el.style, hoverCardStyle);
      }}
      onMouseLeave={(e) => {
        const el = e.currentTarget as HTMLDivElement;
        el.style.transform = "";
        el.style.boxShadow = "";
        el.style.borderColor = "#f0f0f0";
      }}
    >
      {/* Left color bar */}
      <div style={cardLeftBarStyle(typeConfig.color)} />

      <div style={cardBodyStyle}>
        {/* Header: icon + name + type */}
        <div style={cardHeaderStyle}>
          <Space size={8}>
            <span style={{ color: typeConfig.color, fontSize: 16 }}>
              {typeConfig.icon}
            </span>
            <span style={{ fontWeight: 600, fontSize: 15, color: "#1A1A2E" }}>
              {caseData.name}
            </span>
            <Tag
              color={typeConfig.color}
              style={{ margin: 0, fontSize: 11, lineHeight: "18px" }}
            >
              {typeConfig.label}
            </Tag>
          </Space>

          {/* Timestamp */}
          <Space size={4} style={{ color: "#8c8c8c", fontSize: 12 }}>
            <ClockCircleOutlined />
            <span>{formatRelativeTime(caseData.updated_at)}</span>
          </Space>
        </div>

        {/* Subtitle: description or step count */}
        <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
          {caseData.description && (
            <span style={{ color: "#595959", fontSize: 13, lineHeight: "20px" }}>
              {caseData.description}
            </span>
          )}
          {stepSummary && (
            <span style={{ color: "#8c8c8c", fontSize: 12 }}>
              {stepSummary}
            </span>
          )}
        </div>

        {/* Footer: tags + version + actions */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginTop: 4,
          }}
        >
          <Space size={4}>
            {tagList.length > 0 && (
              <>
                <TagsOutlined style={{ color: "#bfbfbf", fontSize: 12 }} />
                {tagList.map((tag) => (
                  <Tag key={tag} style={{ margin: 0, fontSize: 11, borderRadius: 4 }}>
                    {tag}
                  </Tag>
                ))}
              </>
            )}
            <span style={{ color: "#bfbfbf", fontSize: 11 }}>
              v{caseData.version}
            </span>
          </Space>

          {/* Actions */}
          <div
            style={cardActionsStyle}
            onClick={(e) => e.stopPropagation()}
          >
            <Tooltip title={intl.formatMessage({ id: "case.run" })}>
              <Button
                type="text"
                size="small"
                icon={<PlayCircleOutlined />}
                onClick={(e) => onRun(e, caseData.id)}
                style={{ color: "#52C41A" }}
              />
            </Tooltip>
            <Tooltip title={intl.formatMessage({ id: "common.edit" })}>
              <Button
                type="text"
                size="small"
                icon={<EditOutlined />}
                onClick={(e) => onEdit(e, caseData.id)}
                style={{ color: "#6C5CE7" }}
              />
            </Tooltip>
            <Popconfirm
              title={intl.formatMessage({ id: "case.deleteConfirm" })}
              onConfirm={() => onDelete(caseData.id)}
              okText={intl.formatMessage({ id: "common.delete" })}
              cancelText={intl.formatMessage({ id: "common.cancel" })}
              okButtonProps={{ danger: true }}
            >
              <Tooltip title={intl.formatMessage({ id: "common.delete" })}>
                <Button
                  type="text"
                  size="small"
                  danger
                  icon={<DeleteOutlined />}
                />
              </Tooltip>
            </Popconfirm>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Empty State Icon ────────────────────────────────────

function ExperimentIcon() {
  return (
    <svg
      width="64"
      height="64"
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ opacity: 0.3 }}
    >
      <rect x="22" y="6" width="6" height="16" rx="2" fill="#6C5CE7" />
      <rect x="36" y="6" width="6" height="16" rx="2" fill="#6C5CE7" />
      <path
        d="M20 22h24l6 14H14l6-14z"
        fill="#6C5CE7"
        opacity="0.3"
      />
      <rect x="14" y="36" width="36" height="4" rx="2" fill="#6C5CE7" opacity="0.5" />
      <rect x="18" y="42" width="28" height="4" rx="2" fill="#6C5CE7" opacity="0.3" />
      <rect x="22" y="48" width="20" height="4" rx="2" fill="#6C5CE7" opacity="0.15" />
    </svg>
  );
}
