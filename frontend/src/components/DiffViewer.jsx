import { useMemo } from "react";
import { html as diff2htmlHtml } from "diff2html";
import "diff2html/bundles/css/diff2html.min.css";

export default function DiffViewer({ diff }) {
  const rendered = useMemo(() => {
    if (!diff) return "";
    return diff2htmlHtml(diff, {
      drawFileList: false,
      matching: "lines",
      outputFormat: "line-by-line",
      highlight: true,
    });
  }, [diff]);

  if (!diff) {
    return (
      <div className="text-gray-500 text-sm py-4 text-center">
        No diff available
      </div>
    );
  }

  return (
    <div
      className="diff-viewer overflow-x-auto text-sm [&_.d2h-wrapper]:bg-transparent [&_.d2h-file-header]:bg-gray-800 [&_.d2h-file-header]:border-gray-700 [&_.d2h-code-linenumber]:bg-gray-900 [&_.d2h-code-linenumber]:border-gray-800 [&_.d2h-code-line]:bg-gray-950 [&_.d2h-code-side-line]:bg-gray-950 [&_.d2h-del]:bg-red-950/40 [&_.d2h-ins]:bg-green-950/40 [&_.d2h-info]:bg-gray-900 [&_.d2h-file-diff]:border-gray-800 [&_*]:border-gray-800"
      dangerouslySetInnerHTML={{ __html: rendered }}
    />
  );
}
