import { useCallback, useRef, useState, useEffect } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { yaml } from "@codemirror/lang-yaml";
import { EditorView } from "@codemirror/view";
import { keymap } from "@codemirror/view";
import { autocompletion, CompletionContext } from "@codemirror/autocomplete";
import type { Extension } from "@codemirror/state";

// ─── Styles ──────────────────────────────────────────────

const editorContainerStyle: React.CSSProperties = {
  position: "relative",
  width: "100%",
  height: "100%",
  overflow: "hidden",
};

const saveOverlayStyle: React.CSSProperties = {
  position: "absolute",
  top: 0,
  left: 0,
  right: 0,
  bottom: 0,
  pointerEvents: "none",
  zIndex: 10,
  overflow: "hidden",
};

// ─── One-Dark Theme ──────────────────────────────────────

const oneDarkTheme = EditorView.theme(
  {
    "&": {
      backgroundColor: "#282c34",
      color: "#abb2bf",
      height: "100%",
    },
    ".cm-content": {
      caretColor: "#528bff",
      fontFamily: "'JetBrains Mono', 'Fira Code', 'Cascadia Code', Consolas, monospace",
      fontSize: "14px",
      lineHeight: "1.6",
      padding: "16px 0",
    },
    ".cm-gutters": {
      backgroundColor: "#21252b",
      color: "#5c6370",
      border: "none",
      width: "48px",
    },
    ".cm-activeLineGutter": {
      backgroundColor: "#2c313c",
    },
    ".cm-activeLine": {
      backgroundColor: "#2c313c40",
    },
    ".cm-cursor": {
      borderLeftColor: "#528bff",
    },
    ".cm-selectionBackground": {
      backgroundColor: "#3e4451",
    },
    "&.cm-focused .cm-selectionBackground": {
      backgroundColor: "#3e4451",
    },
    ".cm-matchingBracket": {
      backgroundColor: "#3e4451",
      outline: "1px solid #5c6370",
    },
  },
  { dark: true }
);

// ─── Variable Autocomplete ───────────────────────────────

function variableAutoComplete(context: CompletionContext) {
  const word = context.matchBefore(/\$\{[\w.]*$/);
  if (!word) return null;

  const commonVars = [
    { label: "${BASE_URL}", detail: "基础 URL", info: "环境变量: API 基础地址" },
    { label: "${TOKEN}", detail: "认证令牌", info: "环境变量: JWT Token" },
    { label: "${USERNAME}", detail: "用户名", info: "测试数据变量" },
    { label: "${PASSWORD}", detail: "密码", info: "测试数据变量" },
    { label: "${RESPONSE}", detail: "上一步响应", info: "提取的响应数据" },
    { label: "${STATUS}", detail: "HTTP 状态码", info: "提取的响应状态" },
    { label: "${SELECTOR}", detail: "CSS 选择器", info: "UI 元素选择器" },
  ];

  return {
    from: word.from,
    options: commonVars,
    filter: true,
  };
}

// ─── Props ───────────────────────────────────────────────

interface YamlEditorProps {
  value: string;
  onChange: (value: string) => void;
  onSave?: () => void;
  saving?: boolean;
  readOnly?: boolean;
}

// ─── Component ───────────────────────────────────────────

export default function YamlEditor({
  value,
  onChange,
  onSave,
  saving = false,
  readOnly = false,
}: YamlEditorProps) {
  const [scanning, setScanning] = useState(false);
  const scanRef = useRef<HTMLDivElement>(null);
  const saveTimerRef = useRef<ReturnType<typeof setTimeout>>();

  // Ctrl+S keyboard shortcut
  const saveKeymap = onSave
    ? keymap.of([
        {
          key: "Mod-s",
          run: () => {
            onSave();
            return true;
          },
          preventDefault: true,
        },
      ])
    : [];

  // YAML language support
  const extensions: Extension[] = [
    yaml(),
    oneDarkTheme,
    saveKeymap,
    autocompletion({
      override: [variableAutoComplete],
    }),
  ];

  if (readOnly) {
    extensions.push(EditorView.editable.of(false));
  }

  const handleChange = useCallback(
    (val: string) => {
      onChange(val);
    },
    [onChange]
  );

  // Save scan animation: blue light sweeps from left to right
  useEffect(() => {
    if (saving) {
      setScanning(true);
      saveTimerRef.current = setTimeout(() => {
        setScanning(false);
      }, 800);
    }
    return () => {
      if (saveTimerRef.current) {
        clearTimeout(saveTimerRef.current);
      }
    };
  }, [saving]);

  return (
    <div style={editorContainerStyle}>
      {/* Save scan overlay */}
      {scanning && (
        <div style={saveOverlayStyle} ref={scanRef}>
          <div
            style={{
              position: "absolute",
              top: 0,
              left: "-100%",
              width: "100%",
              height: "100%",
              background:
                "linear-gradient(90deg, transparent 0%, rgba(108,92,231,0.15) 50%, transparent 100%)",
              animation: "saveScan 0.6s ease-out forwards",
              zIndex: 10,
            }}
          />
        </div>
      )}

      <CodeMirror
        value={value}
        onChange={handleChange}
        extensions={extensions}
        height="100%"
        style={{ height: "100%" }}
        basicSetup={{
          lineNumbers: true,
          highlightActiveLineGutter: true,
          highlightActiveLine: true,
          foldGutter: true,
          bracketMatching: true,
          closeBrackets: true,
          autocompletion: false, // handled manually
          indentOnInput: true,
          tabSize: 2,
        }}
      />

      {/* Scan animation keyframes */}
      <style>{`
        @keyframes saveScan {
          0% { left: -100%; }
          50% { left: 0%; }
          100% { left: 100%; }
        }
      `}</style>
    </div>
  );
}
