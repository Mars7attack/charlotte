type MarkdownDocumentProps = {
  content: string;
};

function normalizeInline(text: string) {
  return text.replaceAll("**", "").replaceAll("`", "");
}

export function MarkdownDocument({ content }: MarkdownDocumentProps) {
  const lines = content.split("\n");
  const blocks: Array<
    | { type: "h1" | "h2" | "h3"; text: string }
    | { type: "list"; items: string[] }
    | { type: "paragraph"; text: string }
  > = [];

  let paragraph: string[] = [];
  let listItems: string[] = [];

  const flushParagraph = () => {
    if (paragraph.length > 0) {
      blocks.push({ type: "paragraph", text: normalizeInline(paragraph.join(" ").trim()) });
      paragraph = [];
    }
  };

  const flushList = () => {
    if (listItems.length > 0) {
      blocks.push({ type: "list", items: listItems.map((item) => normalizeInline(item)) });
      listItems = [];
    }
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }
    if (line.startsWith("### ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "h3", text: normalizeInline(line.slice(4)) });
      continue;
    }
    if (line.startsWith("## ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "h2", text: normalizeInline(line.slice(3)) });
      continue;
    }
    if (line.startsWith("# ")) {
      flushParagraph();
      flushList();
      blocks.push({ type: "h1", text: normalizeInline(line.slice(2)) });
      continue;
    }
    if (line.startsWith("- ")) {
      flushParagraph();
      listItems.push(line.slice(2));
      continue;
    }
    paragraph.push(line);
  }
  flushParagraph();
  flushList();

  return (
    <div className="space-y-4 text-sm leading-7 text-slate-200">
      {blocks.map((block, index) => {
        if (block.type === "h1") {
          return (
            <h1 key={`h1-${index}`} className="text-2xl font-semibold text-white">
              {block.text}
            </h1>
          );
        }
        if (block.type === "h2") {
          return (
            <h2 key={`h2-${index}`} className="pt-2 text-lg font-semibold text-white">
              {block.text}
            </h2>
          );
        }
        if (block.type === "h3") {
          return (
            <h3 key={`h3-${index}`} className="text-base font-semibold text-slate-100">
              {block.text}
            </h3>
          );
        }
        if (block.type === "list") {
          return (
            <ul key={`list-${index}`} className="space-y-2 pl-5 text-slate-200">
              {block.items.map((item, itemIndex) => (
                <li key={`item-${itemIndex}`} className="list-disc">
                  {item}
                </li>
              ))}
            </ul>
          );
        }
        return (
          <p key={`p-${index}`} className="text-slate-200">
            {block.text}
          </p>
        );
      })}
    </div>
  );
}
